# ProxmoxCluster

[![validate](https://github.com/morandeirachema/ProxmoxCluster/actions/workflows/validate.yml/badge.svg)](https://github.com/morandeirachema/ProxmoxCluster/actions/workflows/validate.yml)

A home lab described entirely as code: a 3-node Proxmox VE cluster, a high-availability k3s control plane, GitOps-managed services, and a local AI and note-taking setup on a Mac mini.

> **Status:** designed and validated in CI. Not yet applied to hardware.

## What's in the lab

| Area | Components |
|---|---|
| Hypervisor | Proxmox VE cluster on 3 mini PCs (2× Beelink S12 Pro, 1× Beelink S13 Pro) |
| Kubernetes | k3s, 3 servers with embedded etcd, virtual IP for the API |
| GitOps | Flux, reconciling `gitops/` |
| Monitoring | kube-prometheus-stack (Prometheus, Grafana, Alertmanager), Loki, Uptime Kuma, Proxmox exporter |
| DNS | Pi-hole on a Synology NAS: ad blocking, `lab.local` records (`dns/`) |
| Identity | Keycloak (operator, Postgres via CloudNativePG), `lab` realm with OIDC clients |
| Apps | PAM v2 (placeholder for the real image) |
| Second brain | Obsidian vault (PARA layout), Ollama running Qwen 3.5 9B, Claude and Antigravity |
| Deferred | Wallix Bastion and Wallix AM trial (one-month trial, not on this cluster yet) |

## Layout

```
ansible/      Host configuration: Proxmox base, k3s HA control plane
tofu/         OpenTofu: k3s VMs on the Proxmox cluster
gitops/       Flux manifests: infrastructure, monitoring, apps
mac-mini/     Mac mini bootstrap: Brewfile, Ollama launch agent, models
vault/        Obsidian vault skeleton (PARA, templates)
dns/          Pi-hole (on Synology NAS): lab.local records and DNS notes
docs/         Subscriptions and manual setup notes
.github/      CI validation pipeline
```

## Architecture

```
  pve01 (S12 Pro)   pve02 (S12 Pro)   pve03 (S13 Pro)
  ├─ k3s-1 VM       ├─ k3s-2 VM       ├─ k3s-3 VM
  └──────────── Proxmox cluster (quorum of 3) ────────────┘
                          │
             k3s HA control plane (VIP 10.10.20.20)
                          │
            Flux ─► monitoring · Keycloak · PAM v2
```

| VLAN | Subnet | Purpose |
|---|---|---|
| 10 | 10.10.10.0/24 | Proxmox management |
| 20 | 10.10.20.0/24 | Kubernetes nodes |
| 30 | 10.10.30.0/24 | Services (ingress, Mac mini) |
| 40 | 10.10.40.0/24 | Security/PAM lab (reserved for Wallix) |

## Layers

| Layer | Tool | Path |
|---|---|---|
| Hosts | Ansible | `ansible/` |
| VMs | OpenTofu (bpg/proxmox) | `tofu/` |
| Cluster apps | Flux | `gitops/` |
| Secrets | SOPS + age | `*.sops.yaml` |

Secrets are never committed in plain text. `.gitignore` excludes `terraform.tfvars`, state files and decrypted secrets.

## Deploy

Prerequisites: OpenTofu, Ansible, Flux CLI, SOPS and age, and the Proxmox API token. See [the bootstrap notes](#bootstrap).

```bash
cd tofu && tofu init && tofu apply          # VMs
cd ansible && ansible-playbook site.yml     # hosts and k3s
flux bootstrap github --path=gitops/clusters/lab   # GitOps
```

Mac mini:

```bash
./mac-mini/bootstrap.sh   # asks before every download
```

### Bootstrap

1. Install Proxmox VE on each node and give each a static IP on VLAN 10.
2. Create an API token: `pveum user token add root@pam tofu --privsep 0`, then put it in `tofu/terraform.tfvars` (git-ignored).
3. Generate an age key and put its public key in `.sops.yaml`.
4. Put the k3s token and other secrets in SOPS-encrypted files.

## CI

Every push and pull request runs `.github/workflows/validate.yml`:

- `tofu fmt` and `tofu validate`
- `ansible-lint` and `yamllint`
- `kubectl kustomize` and `kubeconform` on the manifests
- `shellcheck` on the Mac mini bootstrap script

Testing against a live cluster is not in CI yet.

## Not managed as code

- Subscriptions (Claude, Antigravity, Obsidian Sync). See [`docs/subscriptions.md`](docs/subscriptions.md).
- Wallix application configuration.
- The LG C5 TV. See [`docs/tv-youtube-ads.md`](docs/tv-youtube-ads.md).

## Open items

- Disk size on the S12 and S13 Pro (RAM and CPU are confirmed: N100 and N150, 16 GB each).
- Where the Wallix trial will run.
- The PAM v2 product and its image.
- In-cluster testing: a self-hosted runner or Flux against a live cluster.
