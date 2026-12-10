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
| DNS | Pi-hole v6 on a Synology NAS (Docker): ad blocking, `lab.local` records (`dns/`) |
| Ingress and TLS | Traefik (k3s) on a MetalLB VIP, lab CA via cert-manager for `*.lab.local` |
| Identity | Keycloak 26.6 (vendored operator, Postgres via CloudNativePG), `lab` realm with OIDC clients |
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
docs/         Documentation: index in the README, settings reference, all guides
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

## Documentation index

Start with [`docs/Home.md`](docs/Home.md). Every configured value is in [`docs/Settings.md`](docs/Settings.md).

| Topic | Read |
|---|---|
| Overview | [Home](docs/Home.md) · [Architecture](docs/Architecture.md) |
| All settings | [Settings](docs/Settings.md) |
| Setup order | [Bootstrap and deploy](docs/Bootstrap-and-deploy.md) |
| Proxmox, VMs, k3s | [Infrastructure (OpenTofu and Ansible)](docs/Infrastructure-tofu-ansible.md) |
| Flux, ingress, TLS | [Kubernetes and GitOps](docs/Kubernetes-and-GitOps.md) |
| Monitoring, Keycloak, PAM v2 | [Applications](docs/Applications.md) |
| DNS | [DNS (Pi-hole)](docs/DNS-Pi-hole.md) |
| Mac mini and Obsidian | [Mac mini and second brain](docs/Mac-mini-and-second-brain.md) |
| Secrets | [Secrets](docs/Secrets.md) |
| CI | [CI pipeline](docs/CI-pipeline.md) |
| Versions | [Versions](docs/Versions.md) |
| Open items | [Gaps and open items](docs/Gaps-and-open-items.md) |
| Wallix (deferred) | [Deferred: Wallix](docs/Deferred-Wallix.md) |
| Subscriptions and TV | [Not managed as code](docs/Not-managed-as-code.md) · [TV notes](docs/tv-youtube-ads.md) · [Subscriptions](docs/subscriptions.md) |
| Other folders | [`ansible/`](ansible) · [`tofu/`](tofu) · [`gitops/`](gitops) · [`mac-mini/`](mac-mini/README.md) · [`vault/`](vault/README.md) · [`dns/`](dns/README.md) · [`gitops/apps/pam-v2/`](gitops/apps/pam-v2/README.md) |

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
2. Create an API token: `pveum user add tofu@pve && pveum user token add tofu@pve tofu --privsep 1`, then put it in `tofu/terraform.tfvars` (git-ignored).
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

Hardware and accounts (only you can do these):
- Disk size on the S12 and S13 Pro (RAM and CPU are confirmed: N100 and N150, 16 GB each).
- Which node is the Mac mini's LAN neighbour: its address `10.10.30.50` needs a DHCP reservation.
- The NAS's address for Pi-hole (`PIHOLE_IP`), and the Pi-hole admin password in the NAS `.env`.
- UPS: losing two Proxmox nodes loses quorum.

Secrets to create before the first reconcile (none are in Git):
- `k3s_server_token` (Ansible, SOPS), `lan_nic` per Proxmox host (`ansible/host_vars`).
- Encrypted app secrets (`monitoring/secrets.sops.yaml`, `apps/pam-v2/secrets.sops.yaml`), from the `secrets.example.yaml` templates. Flux decrypts them with the `sops-age` secret.
- The age key for SOPS, and its public key in `.sops.yaml`.

Not built yet:
- Backups: Proxmox Backup Server, CloudNativePG backup target, and the Pi-hole config.
- Terraform state is local; a remote backend is needed before sharing the repo.
- Proxmox HA is not configured, so VMs don't move when a node fails.
- Keycloak has no ingress yet: its service is HTTPS, so it needs a Traefik ServersTransport.
- Alert rules and receivers for Alertmanager.
- In-cluster testing: Flux isn't bootstrapped, and CI only validates manifests statically.

Pinned versions to confirm before deploying (found in research):
- k3s `v1.36.6+k3s1`, Keycloak operator `26.6.4`, MetalLB `0.16.x`, kube-prometheus-stack `87.x`, CloudNativePG chart `0.29.x`, Flux 2.9 or newer.
- Loki chart `6.x` has not been checked.
- Pi-hole image `latest` needs a tag.
