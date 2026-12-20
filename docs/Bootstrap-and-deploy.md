# Bootstrap and deploy

Run these in order. Each step depends on the one before it. For the whole setup in one checklist, with the router, the labs, the second brain's backups and the workarounds for known gaps: [Setup](Setup.md).

```mermaid
flowchart TB
  s0["0 · Tools on the laptop"] --> s1["1 · Proxmox nodes<br/>install, cluster,<br/>ansible --limit proxmox (API token),<br/>exporter token"]
  s1 --> s2["2 · Secrets setup<br/>age key, tfvars, k3s secrets"]
  s2 --> s3["3 · VMs<br/>tofu apply"]
  s3 --> s4["4 · Hosts and k3s<br/>ansible-playbook site.yml"]
  s4 --> s5["5 · GitOps<br/>sops-age, flux bootstrap"]
  s5 --> s6["6 · App secrets<br/>SOPS files in gitops/"]
  s7["7 · DNS<br/>Pi-hole on the NAS"] -. "can come first" .-> s3
  s6 --> s8["8 · Host certificates<br/>Proxmox and Pi-hole"]
  s8 --> kc["Keycloak sign-in<br/>(Keycloak lab guide)"]
  s6 --> s10["10 · Labs<br/>make access · labs-apply · gateway · logs"]
  s9["9 · Mac mini and second brain<br/>independent: bootstrap.sh, make brain-vault"]

  classDef cHand fill:#FFFFFF,stroke:#57606A,color:#1F2328,stroke-dasharray:4 3
  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cSec fill:#FFF3BF,stroke:#BF8700,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  classDef cApp fill:#E3DCF7,stroke:#6E56CF,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  class s0 cHand
  class s1,s3 cPve
  class s2,s6,s8 cSec
  class s4,s5 cK8s
  class s7,s9 cExt
  class kc cApp
  class s10 cLab
```

## 0. Tools (on the admin laptop or the Mac mini)

OpenTofu, Ansible, the Flux CLI, SOPS, age, kubectl and Helm. On the Mac mini, `mac-mini/Brewfile` installs them all (step 9, which can come first). On another machine, install them yourself.

## 1. Proxmox nodes

1. Install Proxmox VE 9.x on pve01, pve02 and pve03. Give each a static address on VLAN 10 (.11, .12, .13). Put your SSH key on root of each (`ssh-copy-id root@10.10.10.11`, and .12, .13): Ansible and OpenTofu log in as root with it, through your ssh-agent. `pve_dns_servers: [192.168.1.211]` in `ansible/group_vars/proxmox/main.yml` points the nodes at the Pi-hole, so run [step 7](#7-dns) first (their Keycloak realm needs `keycloak.lab.local`).
2. Check the cabled port is `nic0` on each node (`ip -br link`). Proxmox VE 9 pins interface names to `nic0`, `nic1`, … when the installer's pinning option is on, or after `pve-network-interface-pinning generate` and a reboot. `lan_nic: nic0` is set for every node in `group_vars/proxmox/main.yml`; override it in `ansible/host_vars/<node>.yml` only for a node whose cabled port has another name. The `proxmox_base` role refuses a name the node doesn't have.
3. The nodes start with Proxmox's self-signed certificates. Until they get lab-CA certificates (see "Host certificates" at the end, once the cluster runs), `pve_insecure` must be `true` in `tofu/terraform.tfvars` and the exporter's `verify_ssl` must be `false`.
4. Reserve the addresses on VLAN 20 outside the DHCP range: .20 (API VIP), .21–.23 (k3s VMs), .30 (ingress VIP) and .31 (log collector). On VLAN 30, reserve .10 (lab gateway) and .50 (Mac mini). On VLAN 40, reserve .41–.45 (the PAM lab).
5. Form the cluster on pve01 (`pvecm create`), then join pve02 and pve03 (`pvecm add`). A node must have no VMs or templates when it joins.
6. No VM templates to make: OpenTofu downloads the pinned Debian 13 cloud image to each node in step 3, and cloud-init installs `qemu-guest-agent` (OpenTofu reads the VM addresses through it).
7. Configure the hosts and the API access: `cd ansible && ansible-galaxy collection install -r requirements.yml && ansible-playbook site.yml --limit proxmox`. `proxmox_base` sets up each node. `proxmox_access` adds the `import` and `snippets` content types to the `local` storage (the image and the vendor data go there), creates the OpenTofu user `tofu@pve`, the role `TofuProvisioner` (the privileges in `ansible/roles/proxmox_access/defaults/main.yml`), and the token `tofu@pve!tofu` with `--privsep 1`. The user and the token both get the role on `/`, because a privsep token can only do what both its own ACL and its user's allow. Proxmox shows the token secret only once: Ansible writes `tofu@pve!tofu=<secret>` to `~/.config/proxmox-cluster/tofu-api-token` (mode 0600) for `pve_api_token`. The Keycloak realm is skipped until its client secret exists (see [Keycloak lab](Keycloak-lab.md)). `make access` runs the same playbook.
8. The Proxmox exporter's read-only user `monitoring@pve` and its token `exporter` (PVEAuditor on `/` for both) come from the same playbook run. Proxmox shows the secret once: Ansible writes it to `~/.config/proxmox-cluster/pve-exporter-token`. It goes in `pve-exporter-credentials` (`token_value`) in the monitoring secrets, step 6; then delete the file.

## 2. Secrets setup

1. Generate an age key: `age-keygen -o ~/.config/sops/age/keys.txt`. Put the public key in `.sops.yaml` in place of `REPLACE_WITH_AGE_PUBLIC_KEY`.
2. Create `tofu/terraform.tfvars` (git-ignored) from the example, with the API token from step 1.7, your SSH public key, and the Pi-hole address in `dns_servers` once it is set.
3. Generate the k3s token (`openssl rand -hex 32`) and the keepalived password (exactly 8 characters). Copy `ansible/group_vars/k3s_servers/secrets.sops.yaml.example` to `secrets.sops.yaml` in the same folder, put both values in it, and encrypt it with `sops --encrypt --in-place`. Install the vars plugin with `cd ansible && ansible-galaxy collection install -r requirements.yml`. The roles refuse to run with the placeholders.
4. The cluster decryption secret (`sops-age`) needs the cluster, so it's created in step 5.

## 3. VMs

```bash
cd tofu
tofu init
tofu plan
tofu apply
```

`tofu/variables.tf` creates `k3s-1`, `k3s-2` and `k3s-3` (VMIDs 201–203, 6 GB each), each built from the Debian 13 cloud image that the same apply downloads to its node. The VMs need the internet on their first boot: cloud-init installs the guest agent, and the apply waits for it. The PAM lab's VMs are off (`pam_lab_enabled = false`): [PAM lab](PAM-lab.md).

## 4. Hosts and k3s

Accept the VMs' host keys first (`ansible.cfg` keeps host-key checking on):

```bash
for ip in 10.10.20.21 10.10.20.22 10.10.20.23; do ssh debian@$ip true; done
cd ansible   # ansible.cfg here enables the SOPS vars plugin
ansible-playbook site.yml
```

`proxmox_base` configures the Proxmox hosts and `proxmox_access` the cluster-wide access (both already applied in step 1). Then, one k3s server at a time: `debian_autoupdates` turns on unattended security updates, `keepalived` takes the API VIP `10.10.20.20`, and `k3s_server` installs k3s with embedded etcd. Each server must be Ready before the next one starts.

To upgrade k3s later, change `k3s_server_version` and `k3s_server_binary_sha256` in `ansible/roles/k3s_server/defaults/main.yml` and rerun the playbook: each server restarts on the new binary and the play waits for it to be Ready before the next, so etcd keeps quorum.

Get the kubeconfig from k3s-1 (`/etc/rancher/k3s/k3s.yaml`), point it at the API VIP `10.10.20.20`, and check `kubectl get nodes`.

## 5. GitOps

Create the decryption secret first, in the namespace bootstrap will use, so the `monitoring` and `apps` layers can decrypt from their first reconcile:

```bash
kubectl create namespace flux-system
kubectl -n flux-system create secret generic sops-age \
  --from-file=age.agekey=$HOME/.config/sops/age/keys.txt
```

Then bootstrap:

```bash
flux bootstrap github \
  --owner=morandeirachema \
  --repository=HomeLab \
  --branch=main \
  --path=gitops/clusters/lab \
  --personal
```

Flux then applies `gitops/clusters/lab` (the `flux-system/` folder bootstrap adds there, and `flux-kustomizations.yaml`), which includes the infrastructure, monitoring and app folders.

Each layer waits for the one before it. CRDs (cert-manager, CloudNativePG, MetalLB, Keycloak, Prometheus Operator) are all installed by `infra-controllers`, which waits until they are ready, so the later layers don't hit unknown kinds. Check with `flux get kustomizations` and `flux get helmreleases -A`.

## 6. App secrets

Follow [Secrets](Secrets.md) → "Adding an app secret". You need encrypted files for `monitoring` (Grafana admin, Grafana OAuth, the PVE exporter's token from step 1.8, Telegram bot for Alertmanager), `apps/keycloak` (first admin and the OIDC client secrets) and `apps/pam-v2` (PAM keys and database URL). Generate each client secret once (`openssl rand -hex 32`) and use the same value in both places: `grafana` also goes in `grafana-oauth`, and `proxmox` in `ansible/group_vars/proxmox/secrets.sops.yaml`. Until those files are encrypted and listed in their `kustomization.yaml`, the HelmReleases still apply, but Grafana (`grafana-admin`, `grafana-oauth`) and PAMv2 (`pam-secrets`) can't become ready, and the blackbox exporter waits for kube-prometheus-stack. Both releases retry their install until it succeeds (`install.remediation.retries: -1`), so they recover once the secrets are pushed; `flux reconcile helmrelease -n monitoring kube-prometheus-stack` (and `-n pamv2 pamv2`) retries now.

## 7. DNS

Deploy the Pi-hole compose file on the NAS (see [DNS (Pi-hole)](DNS-Pi-hole.md)). It gets its own address, `PIHOLE_IP`. Point the router's DHCP DNS at `PIHOLE_IP`, and set `dns_servers` in `tofu/terraform.tfvars` so the k3s VMs use it too (CoreDNS forwards to the VMs' DNS, and Grafana needs to resolve `keycloak.lab.local`). Put the same address in `uplink.dns` in `config/labs.yml`, as a one-item list (`dns: [<PIHOLE_IP>]`), so the lab gateway forwards the labs' queries to it. You can do this step first, before the VMs.

## 8. Host certificates

The Proxmox nodes and the Pi-hole serve certificates from the lab CA. cert-manager issues them (`gitops/infrastructure/configs/host-certificates.yaml`: one year, reissued 30 days before expiry), but the hosts get copies, so a renewal only reaches a host when you install it. The blackbox exporter checks the served certificates and `TLSCertificateExpiringSoon` fires 21 days before one expires, so you have time to install the renewed copy. Install them the first time, then once a year:

```bash
mkdir -p ansible/lab-tls   # git-ignored
kubectl -n cert-manager get secret lab-ca-secret -o jsonpath='{.data.ca\.crt}' | base64 -d > ansible/lab-tls/ca.crt
for n in pve01 pve02 pve03; do
  kubectl -n cert-manager get secret $n-tls -o jsonpath='{.data.tls\.crt}' | base64 -d > ansible/lab-tls/$n.crt
  kubectl -n cert-manager get secret $n-tls -o jsonpath='{.data.tls\.key}' | base64 -d > ansible/lab-tls/$n.key
done
chmod 600 ansible/lab-tls/*.key
cd ansible && ansible-playbook site.yml --limit proxmox
```

`proxmox_base` trusts the lab CA on each node (Proxmox's Keycloak sign-in needs it) and installs the node's certificate with `pvenode cert set ... --restart`. Then set `pve_insecure = false` in `tofu/terraform.tfvars` and `verify_ssl: true` in the exporter config. Install `ca.crt` on the admin laptop and your browsers.

For the Pi-hole, write the key and then the certificate into one PEM file and copy it to `dns/tls/pihole.pem` on the NAS, then restart the container:

```bash
kubectl -n cert-manager get secret pihole-tls -o jsonpath='{.data.tls\.key}' | base64 -d > pihole.pem
kubectl -n cert-manager get secret pihole-tls -o jsonpath='{.data.tls\.crt}' | base64 -d >> pihole.pem
```

## 9. Mac mini

```bash
./mac-mini/bootstrap.sh
./mac-mini/macos.sh --dry-run   # always-on server settings; then without --dry-run
```

`bootstrap.sh` asks before each download. It installs the tools, keeps Ollama running on localhost, pulls the second brain's two models and runs `make brain-vault`, which creates the notes folder `~/Notes` and links the brain's engine into it from `brain/`. The notes never go into this repository. Then finish the brain's own setup (the background service, the agents' permissions, the NAS backup): [setup](../brain/_brain/docs/setup.md). See [Mac mini and second brain](Mac-mini-and-second-brain.md).

## 10. Labs

The practice labs are built on demand, after the platform runs (they send their logs to Alloy in k3s):

```bash
make access                     # already done in step 1.7 if you ran site.yml --limit proxmox
make labs-init labs-apply       # SDN zone and vnets, pools, the lab gateway, the lab VMs (stopped)
make gateway logs               # the gateway's DHCP, DNS and firewall; journals to Loki
```

The router needs a static route (`10.20.20.0/24` via `10.10.30.10`) and VLANs 120 and 130 trunked to the nodes. The full order, the memory plan and each lab's steps: [Labs](Labs.md).
