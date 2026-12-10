# Bootstrap and deploy

Run these in order. Each step depends on the one before it.

## 0. Tools (on the admin laptop)

OpenTofu, Ansible, the Flux CLI, SOPS, age, kubectl and Helm. Install them yourself; the repo doesn't install anything.

## 1. Proxmox nodes

1. Install Proxmox VE 9.x on pve01, pve02 and pve03. Give each a static address on VLAN 10 (.11, .12, .13).
2. Find the NIC name on each node with `ip link`. Create `ansible/host_vars/<node>.yml` with `lan_nic: <name>`. The `proxmox_base` role refuses to run while `lan_nic` is `CHANGE_ME`.
3. Create a cloud-init Debian 12 template with VMID 9000 on each node. OpenTofu clones it.
4. Create an API token for OpenTofu: `pveum user token add root@pam tofu --privsep 0`.
5. Form the cluster on pve01 (`pvecm create`), then join pve02 and pve03 (`pvecm add`).

## 2. Secrets setup

1. Generate an age key: `age-keygen -o ~/.config/sops/age/keys.txt`. Put the public key in `.sops.yaml` in place of `REPLACE_WITH_AGE_PUBLIC_KEY`.
2. Create `tofu/terraform.tfvars` (git-ignored) from the example, with the API token and your SSH public key.
3. Generate the k3s token (`openssl rand -hex 32`) and store it in a SOPS-encrypted file. The k3s role refuses to run with the placeholder.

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

`proxmox_base` configures the Proxmox hosts. `k3s_server` installs k3s on the three VMs, one at a time, with embedded etcd.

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

## 6. Create the app secrets

These aren't in Git. Create them in the cluster (or as SOPS files):

- `pam-secrets` in namespace `pamv2`, with `PAM_MASTER_KEY`, `PAM_API_KEY` and `PAM_DATABASE_URL`. See `gitops/apps/pam-v2/README.md`.
- `grafana-oauth` in namespace `monitoring`, with key `client-secret`: the Keycloak `grafana` client secret.
- `pve-exporter-credentials` in namespace `monitoring`, with key `token`: the Proxmox API token for the exporter.
- `grafana-admin` in namespace `monitoring`: the Grafana admin password.

## 7. DNS

Deploy the Pi-hole compose file on the NAS (see [DNS (Pi-hole)](DNS-Pi-hole.md)). Point the router's DHCP DNS at the NAS.

## 8. Mac mini

```bash
./mac-mini/bootstrap.sh
```

The script asks before each download. See [Mac mini and second brain](Mac-mini-and-second-brain.md).
