# Bootstrap and deploy

Run these in order. Each step depends on the one before it.

## 0. Tools (on the admin laptop)

OpenTofu, Ansible, the Flux CLI, SOPS, age, kubectl and Helm. Install them yourself; the repo doesn't install anything.

## 1. Proxmox nodes

1. Install Proxmox VE 9.x on pve01, pve02 and pve03. Give each a static address on VLAN 10 (.11, .12, .13).
2. Find the NIC name on each node with `ip link`. Create `ansible/host_vars/<node>.yml` with `lan_nic: <name>`. The `proxmox_base` role refuses to run while `lan_nic` is `CHANGE_ME`.
3. Create a cloud-init Debian 12 template with VMID 9000 on each node. OpenTofu clones it.
4. Create a dedicated user and a token for OpenTofu with limited privileges: `pveum user add tofu@pve` and `pveum user token add tofu@pve tofu --privsep 1`. Give the user only the roles the bpg provider needs (see its docs). Don't use `--privsep 0`, which gives the token full root rights.
5. Give each Proxmox node a certificate from the lab CA, so OpenTofu and the exporter can verify TLS. Until then, `pve_insecure` must be `true` in `tofu/terraform.tfvars` and the exporter's `verify_ssl` must be `false`. Steps: issue a certificate for `pveNN.lab.local` and its IP from `lab-ca` (a cert-manager `Certificate` in any namespace), copy the cert, key and CA to the node, then set them with `pvenode cert set <cert.pem> <key.pem> --force --restart`. Install the CA on the admin laptop so OpenTofu trusts it.
5. Form the cluster on pve01 (`pvecm create`), then join pve02 and pve03 (`pvecm add`).

## 2. Secrets setup

1. Generate an age key: `age-keygen -o ~/.config/sops/age/keys.txt`. Put the public key in `.sops.yaml` in place of `REPLACE_WITH_AGE_PUBLIC_KEY`.
2. Create `tofu/terraform.tfvars` (git-ignored) from the example, with the API token and your SSH public key.
3. Generate the k3s token (`openssl rand -hex 32`) and the keepalived password (8+ characters). Put both in `ansible/group_vars/k3s_servers.yml` and encrypt that file with SOPS. The roles refuse to run with the placeholders.
4. Create the cluster decryption secret from the age key (see [Secrets](Secrets.md)).

## 3. VMs

```bash
cd tofu
tofu init
tofu plan
tofu apply
```

`tofu/variables.tf` creates `k3s-1`, `k3s-2` and `k3s-3` (VMIDs 201–203). The Wallix VMs are commented out.

## 4. Hosts and k3s

```bash
cd ansible
ansible-playbook site.yml
```

`proxmox_base` configures the Proxmox hosts. For each k3s server, `keepalived` takes the API VIP `10.10.20.20`, then `k3s_server` installs k3s, one host at a time, with embedded etcd.

Get the kubeconfig from k3s-1 (`/etc/rancher/k3s/k3s.yaml`), point it at the API VIP `10.10.20.20`, and check `kubectl get nodes`.

## 5. GitOps

```bash
flux bootstrap github \
  --owner=morandeirachema \
  --repository=ProxmoxCluster \
  --branch=main \
  --path=gitops/clusters/lab \
  --personal
```

Flux then applies `gitops/clusters/lab`, which includes the infrastructure, monitoring and app folders.

On the first reconcile, some resources fail until their CRDs exist (MetalLB pools, cert-manager issuers, Keycloak realm import). Flux retries them. Check with `flux get kustomizations` and `flux get helmreleases -A`.

## 6. App secrets

Follow [Secrets](Secrets.md) → "Adding an app secret". You need encrypted files for `monitoring` (Grafana admin, Grafana OAuth, PVE exporter) and `apps/pam-v2` (PAM keys and database URL). Nothing applies until those files are encrypted and listed in their `kustomization.yaml`.

## 7. DNS

Deploy the Pi-hole compose file on the NAS (see [DNS (Pi-hole)](DNS-Pi-hole.md)). Point the router's DHCP DNS at the NAS.

## 8. Mac mini

```bash
./mac-mini/bootstrap.sh
```

The script asks before each download. See [Mac mini and second brain](Mac-mini-and-second-brain.md).
