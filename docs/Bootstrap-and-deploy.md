# Bootstrap and deploy

Run these in order. Each step depends on the one before it.

## 0. Tools (on the admin laptop)

OpenTofu, Ansible, the Flux CLI, SOPS, age, kubectl and Helm. Install them yourself; the repo doesn't install anything.

## 1. Proxmox nodes

1. Install Proxmox VE 9.x on pve01, pve02 and pve03. Give each a static address on VLAN 10 (.11, .12, .13).
2. Find the NIC name on each node with `ip link`. Create `ansible/host_vars/<node>.yml` with `lan_nic: <name>`. The `proxmox_base` role refuses to run while `lan_nic` is `CHANGE_ME`.
3. Create a dedicated user and a token for OpenTofu with limited privileges: `pveum user add tofu@pve` and `pveum user token add tofu@pve tofu --privsep 1`. Give the user only the roles the bpg provider needs (see its docs). Don't use `--privsep 0`, which gives the token full root rights.
4. Give each Proxmox node a certificate from the lab CA, so OpenTofu and the exporter can verify TLS. Until then, `pve_insecure` must be `true` in `tofu/terraform.tfvars` and the exporter's `verify_ssl` must be `false`. Steps: issue a certificate for `pveNN.lab.local` and its IP from `lab-ca` (a cert-manager `Certificate` in any namespace), copy the cert, key and CA to the node, then set them with `pvenode cert set <cert.pem> <key.pem> --force --restart`. Install the CA on the admin laptop so OpenTofu trusts it.
5. Reserve the addresses on VLAN 20 outside the DHCP range: .20 (API VIP), .21–.23 (k3s VMs) and .30 (ingress VIP).
6. Form the cluster on pve01 (`pvecm create`), then join pve02 and pve03 (`pvecm add`). A node must have no VMs or templates when it joins.
7. Create one cloud-init Debian 12 template per node, after the cluster exists: VMID 9001 on pve01, 9002 on pve02, 9003 on pve03. VMIDs are unique across the cluster, and a template on local storage can only be cloned on its own node. Install `qemu-guest-agent` in the template: OpenTofu reads the VM addresses through it.

## 2. Secrets setup

1. Generate an age key: `age-keygen -o ~/.config/sops/age/keys.txt`. Put the public key in `.sops.yaml` in place of `REPLACE_WITH_AGE_PUBLIC_KEY`.
2. Create `tofu/terraform.tfvars` (git-ignored) from the example, with the API token, your SSH public key, and the Pi-hole address in `dns_servers` once it is set.
3. Generate the k3s token (`openssl rand -hex 32`) and the keepalived password (exactly 8 characters). Copy `ansible/group_vars/k3s_servers/secrets.sops.yaml.example` to `secrets.sops.yaml` in the same folder, put both values in it, and encrypt it with `sops --encrypt --in-place`. Install the vars plugin with `cd ansible && ansible-galaxy collection install -r requirements.yml`. The roles refuse to run with the placeholders.
4. The cluster decryption secret (`sops-age`) needs the cluster, so it's created in step 5.

## 3. VMs

```bash
cd tofu
tofu init
tofu plan
tofu apply
```

`tofu/variables.tf` creates `k3s-1`, `k3s-2` and `k3s-3` (VMIDs 201–203, 6 GB each), each cloned from the template on its own node. The Wallix VMs are commented out.

## 4. Hosts and k3s

```bash
cd ansible   # ansible.cfg here enables the SOPS vars plugin
ansible-playbook site.yml
```

`proxmox_base` configures the Proxmox hosts. For each k3s server, `keepalived` takes the API VIP `10.10.20.20`, then `k3s_server` installs k3s, one host at a time, with embedded etcd. Each server must be Ready before the next one starts.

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
  --repository=ProxmoxCluster \
  --branch=main \
  --path=gitops/clusters/lab \
  --personal
```

Flux then applies `gitops/clusters/lab` (the `flux-system/` folder bootstrap adds there, and `flux-kustomizations.yaml`), which includes the infrastructure, monitoring and app folders.

Each layer waits for the one before it. CRDs (cert-manager, CloudNativePG, MetalLB, Keycloak, Prometheus Operator) are all installed by `infra-controllers`, which waits until they are ready, so the later layers don't hit unknown kinds. Check with `flux get kustomizations` and `flux get helmreleases -A`.

## 6. App secrets

Follow [Secrets](Secrets.md) → "Adding an app secret". You need encrypted files for `monitoring` (Grafana admin, Grafana OAuth, PVE exporter, Telegram bot for Alertmanager), `apps/keycloak` (first admin) and `apps/pam-v2` (PAM keys and database URL). Nothing applies until those files are encrypted and listed in their `kustomization.yaml`.

## 7. DNS

Deploy the Pi-hole compose file on the NAS (see [DNS (Pi-hole)](DNS-Pi-hole.md)). It gets its own address, `PIHOLE_IP`. Point the router's DHCP DNS at `PIHOLE_IP`, and set `dns_servers` in `tofu/terraform.tfvars` so the k3s VMs use it too (CoreDNS forwards to the VMs' DNS, and Grafana needs to resolve `keycloak.lab.local`). You can do this step first, before the VMs.

## 8. Mac mini

```bash
./mac-mini/bootstrap.sh
```

The script asks before each download. See [Mac mini and second brain](Mac-mini-and-second-brain.md).
