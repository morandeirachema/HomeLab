# ProxmoxCluster — Infrastructure as Code

Everything for the lab is code: no manual steps beyond the one-time bootstrap listed below.

## Layers

| Layer | Tool | Path | Manages |
|---|---|---|---|
| 1. Hosts | Ansible | `ansible/` | Proxmox node config, VLAN bridges, PBS client, k3s install |
| 2. VMs | OpenTofu (bpg/proxmox) | `tofu/` | k3s VMs, Wallix Bastion VM, Wallix AM VM |
| 3. Cluster apps | Flux (GitOps) | `gitops/` | Monitoring, Keycloak, PAM v2, databases, ingress |
| 4. Secrets | SOPS + age | `**/secrets*.yaml` | Encrypted secrets, decrypted by Flux and Ansible |

Git is the source of truth. Changes go through commits; Flux reconciles the cluster and Ansible/Tofu are run from the repo.

## Hardware

| Node | Model | Role |
|---|---|---|
| pve01 | Beelink S12 Pro (Intel N100, 16 GB) | Proxmox node, k3s server-1 VM |
| pve02 | Beelink S12 Pro (Intel N100, 16 GB) | Proxmox node, k3s server-2 VM |
| pve03 | Beelink S13 Pro (Intel N150, 16 GB) | Proxmox node, k3s server-3 VM (Wallix deferred) |

Disk size is still unconfirmed; `tofu/terraform.tfvars.example` assumes 500 GB NVMe each.

## Network plan

| VLAN | Subnet | Purpose |
|---|---|---|
| 10 | 10.10.10.0/24 | Proxmox management (pve01 .11, pve02 .12, pve03 .13) |
| 20 | 10.10.20.0/24 | Kubernetes nodes (k3s-1 .21, k3s-2 .22, k3s-3 .23), VIP .20 |
| 30 | 10.10.30.0/24 | Services exposed to LAN (ingress LB .30) |
| 40 | 10.10.40.0/24 | PAM/security lab: Wallix Bastion .41, Wallix AM .42. Isolated, explicit firewall rules only |

The switch or router must trunk VLANs 10/20/30/40 to all nodes. Management stays on VLAN 10.

## Bootstrap (one-time, manual)

1. Install Proxmox VE on each node; set static IPs on VLAN 10.
2. Create an API token for OpenTofu: `pveum user token add root@pam tofu --privsep 0`. Store it in `tofu/terraform.tfvars` (git-ignored).
3. Create an age key: `age-keygen -o ~/.config/sops/age/keys.txt`; put the public key in `.sops.yaml`.
4. Bootstrap Flux once: `flux bootstrap git --path=gitops/clusters/lab`.

After that, everything else runs from code:

```bash
cd tofu && tofu init && tofu apply          # VMs
cd ansible && ansible-playbook site.yml     # hosts + k3s
# Flux reconciles gitops/ automatically
```

## Second brain and Mac mini

| Part | Path | How it's managed |
|---|---|---|
| Mac mini: packages, Ollama agent, models | `mac-mini/` | Code (`mac-mini/bootstrap.sh`, Brewfile, launchd) |
| Obsidian vault (PARA, templates, settings) | `vault/` | Git repo, code |
| Claude, Antigravity, Obsidian Sync subscriptions | `docs/subscriptions.md` | Manual |

## Not IaC (documented only)

- **Subscriptions** — see `docs/subscriptions.md`.
- **Wallix Bastion / Wallix AM application config** — the trial appliances are configured through their own UI/API. Keep the export of their config in `gitops/` or `docs/` where the vendor allows it. Verify the vendor's supported automation (API/Terraform provider) before relying on it.
- **LG C5 ad blocking** — see `docs/tv-youtube-ads.md`. The TV itself is not configurable as code.

## Open questions

- Disk size on the S12/S13 Pro (RAM and CPU are now confirmed; affects VM sizing).
- Whether the home router can do VLAN trunking, or if a managed switch is needed.
- Wallix trial form factor and minimum resources (Bastion and AM are assumed to be VM appliances).
- **Wallix deferred.** Not on this cluster for now; the VM entries are commented out in `tofu/variables.tf`. Where Wallix will run is still open.
- **Wallix trial length: one month.** When it does start, get the images and licence ready first so the trial clock isn't spent on setup.
- Which "PAM v2" product is meant; `gitops/apps/pam-v2/` is a placeholder for its Helm chart or image.
