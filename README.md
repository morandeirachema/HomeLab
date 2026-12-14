# HomeLab

[![validate](https://github.com/morandeirachema/HomeLab/actions/workflows/validate.yml/badge.svg)](https://github.com/morandeirachema/HomeLab/actions/workflows/validate.yml)
[![brain](https://github.com/morandeirachema/HomeLab/actions/workflows/brain.yml/badge.svg)](https://github.com/morandeirachema/HomeLab/actions/workflows/brain.yml)

A home lab described entirely as code: a 3-node Proxmox VE cluster, a high-availability k3s control plane, GitOps-managed services, practice labs, and a second brain (local AI and notes) on a Mac mini.

> **Status:** the cluster is designed and validated in CI, not yet applied to hardware. The second brain runs on the Mac mini; its notes are not in this repository.

## What's in the lab

| Area | Components |
|---|---|
| Hypervisor | Proxmox VE cluster on 3 mini PCs (2× Beelink S12 Pro, 1× Beelink S13 Pro) |
| Kubernetes | k3s, 3 servers with embedded etcd, virtual IP for the API |
| GitOps | Flux, reconciling `gitops/` |
| Monitoring | kube-prometheus-stack (Prometheus, Grafana, Alertmanager to Telegram), Loki with Alloy, Uptime Kuma, Proxmox and blackbox exporters |
| DNS | Pi-hole v6 on a Synology NAS (Docker, own LAN address): ad blocking, `lab.local` records (`dns/`) |
| Ingress and TLS | Traefik (k3s) on a MetalLB VIP, lab CA via cert-manager for `*.lab.local` |
| Identity | Keycloak 26.6 (vendored operator, Postgres via CloudNativePG), `lab` realm: Grafana and Proxmox sign-in by group ([Keycloak lab](docs/Keycloak-lab.md)) |
| Apps | PAM v2 (placeholder for the real image) |
| Second brain | Obsidian vault worked by a local engine (Qwen 3.5 9B on Ollama) plus Claude and Antigravity; engine and rules in `brain/`, notes only on the Mac mini ([brain](brain/README.md)) |
| Labs | DevOps lab (practice k3s, Forgejo CI), cyber range (Kali, isolated), optional CISSP projects; a lab gateway, `make lab` and a console UI (`make tui`) ([Labs](docs/Labs.md)) |
| Remote access | Tailscale subnet router on the nodes, no open ports ([Remote access](docs/Remote-access.md)) |
| Deferred | Wallix Bastion and Wallix AM trial (one-month trial, not on this cluster yet) |

## Layout

```
ansible/      Host configuration: Proxmox base and access, k3s HA control plane; lab playbooks
tofu/         OpenTofu: k3s VMs (tofu/) and the labs stack (tofu/labs/, from config/labs.yml)
gitops/       Flux manifests: infrastructure, monitoring, apps
config/       labs.yml: the labs' segments, gateway, pools and VMs
labs/         Lab content deployed by the labs themselves (the DevOps lab's monitoring stack)
scripts/      lab-ctl (start, stop, snapshot labs), OVA and Kali image import
tui/          Console UI for the cluster and the labs (make tui)
Makefile      Entry point for the labs and their tools (make help)
mac-mini/     Mac mini bootstrap: Brewfile, Ollama launch agent, models
brain/        Second brain engine, rules and docs; make brain-vault links it into ~/Notes (notes never in git here)
dns/          Pi-hole (on Synology NAS): lab.local records and DNS notes
docs/         Documentation: index in the README, settings reference, all guides
.github/      CI: validate (platform and labs), brain (the second brain's engine)
```

## Architecture

```mermaid
flowchart TB
  laptop["Admin laptop<br/>OpenTofu · Ansible · kubectl · SOPS"]
  gh[("GitHub<br/>this repo")]

  subgraph pve["Proxmox VE 9 cluster · quorum of 3 · VLAN 10"]
    direction LR
    p1["pve01 · N100<br/>16 GB · 500 GB<br/><b>k3s-1 VM</b>"]
    p2["pve02 · N100<br/>16 GB · 500 GB<br/><b>k3s-2 VM</b>"]
    p3["pve03 · N150<br/>16 GB · 500 GB<br/><b>k3s-3 VM</b>"]
  end

  subgraph k8s["k3s on the three VMs · embedded etcd · VLAN 20"]
    direction TB
    api["API VIP 10.10.20.20<br/>keepalived"]
    flux["Flux"]
    infra["cert-manager · MetalLB<br/>CloudNativePG · Keycloak operator"]
    mon["Prometheus · Alertmanager · Grafana<br/>Loki · Alloy · Uptime Kuma"]
    apps["Keycloak · PAM v2"]
    traefik["Traefik<br/>ingress VIP 10.10.20.30"]
  end

  subgraph labs["Labs · on demand · VLANs 120, 130"]
    labgw["labgw<br/>DHCP · DNS · firewall"]
    lab["DevOps: practice k3s · Forgejo<br/>Cyber range: Kali · targets"]
  end

  nas["Synology NAS<br/>Pi-hole: DNS, *.lab.local"]
  mac["Mac mini · 10.10.30.50<br/>lab control node · Ollama (Qwen)<br/>second brain: notes in ~/Notes"]
  tg(["Telegram"])

  laptop -- "git push" --> gh
  gh -. "brain/ engine" .-> mac
  laptop -- "tofu (API) · ansible (SSH)" --> p2
  p1 & p2 & p3 --> api
  gh -- "reconcile" --> flux
  flux --> infra & mon & apps
  nas -. "names to the ingress VIP" .-> traefik
  traefik --> apps & mon
  mon -- "alerts" --> tg
  laptop -- "make labs-apply · make lab" --> labgw
  labgw --- lab
  lab -. "syslog" .-> mon
```

The Mac mini runs the second brain: its engine comes from `brain/` in this repository, its notes stay in `~/Notes` on that Mac and are backed up to the NAS, never pushed to GitHub ([Mac mini and second brain](docs/Mac-mini-and-second-brain.md)).

How a change reaches the lab:

```mermaid
flowchart LR
  edit["Edit in Git"] --> pr["Pull request"]
  pr --> ci{"CI: validate<br/>tofu · ansible · manifests · helm render<br/>alert tests · labs plan · console UI<br/>brain (when brain/ changes)"}
  ci -- "green" --> main["Merge to main"]
  main --> flux["Flux applies gitops/<br/>(cluster services and apps)"]
  main --> run["You run tofu, ansible and make<br/>(VMs, hosts, labs)"]
  main --> pull["git pull on the Mac mini<br/>(the brain's engine, linked into ~/Notes)"]
```

| VLAN | Subnet | Purpose |
|---|---|---|
| 10 | 10.10.10.0/24 | Proxmox management |
| 20 | 10.10.20.0/24 | Kubernetes nodes, API VIP (.20), ingress VIP (.30), log collector (.31) |
| 30 | 10.10.30.0/24 | Services (Mac mini .50, lab gateway uplink .10) |
| 40 | 10.10.40.0/24 | Security/PAM lab (reserved for Wallix) |
| 120 | 10.20.20.0/24 | DevOps lab (SDN vnet behind the lab gateway) |
| 130 | 10.20.30.0/24 | Cyber range (SDN vnet, isolated) |

## Layers

| Layer | Tool | Path |
|---|---|---|
| Hosts | Ansible | `ansible/` |
| VMs | OpenTofu (bpg/proxmox) | `tofu/` |
| Cluster apps | Flux | `gitops/` |
| Labs | OpenTofu, Ansible, `make` | `config/labs.yml`, `tofu/labs/`, `ansible/playbooks/`, `scripts/`, `tui/` |
| Secrets | SOPS + age | `*.sops.yaml` |
| Mac mini | Brewfile, bootstrap script, launchd | `mac-mini/` |
| Second brain | Python engine, linked into the notes folder by `make brain-vault` | `brain/` (the notes: `~/Notes`, never here) |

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
| Monitoring, Keycloak, PAM v2 | [Applications](docs/Applications.md) · [Keycloak lab](docs/Keycloak-lab.md) |
| Labs | [Labs](docs/Labs.md) · [DevOps lab](docs/DevOps-lab.md) · [Cyber range](docs/Cyber-range.md) · [CISSP labs](docs/CISSP-labs.md) · [Remote access](docs/Remote-access.md) |
| DNS | [DNS (Pi-hole)](docs/DNS-Pi-hole.md) |
| Mac mini and second brain | [Mac mini and second brain](docs/Mac-mini-and-second-brain.md) · [brain/](brain/README.md) (engine, setup, how-to, backup) |
| Secrets | [Secrets](docs/Secrets.md) |
| CI | [CI pipeline](docs/CI-pipeline.md) |
| Versions | [Versions](docs/Versions.md) |
| Open items | [Gaps and open items](docs/Gaps-and-open-items.md) |
| Wallix (deferred) | [Deferred: Wallix](docs/Deferred-Wallix.md) |
| Subscriptions and TV | [Not managed as code](docs/Not-managed-as-code.md) · [TV notes](docs/tv-youtube-ads.md) · [Subscriptions](docs/subscriptions.md) |
| Other folders | [`ansible/`](ansible) · [`tofu/`](tofu) · [`gitops/`](gitops) · [`mac-mini/`](mac-mini/README.md) · [`brain/`](brain/README.md) · [`dns/`](dns/README.md) · [`gitops/apps/pam-v2/`](gitops/apps/pam-v2/README.md) |

## Deploy

Prerequisites: OpenTofu, Ansible, the Flux CLI, SOPS and age (the Mac mini's Brewfile installs them all). In short, with the details and the one-time steps in [the bootstrap notes](#bootstrap):

```bash
cd ansible && ansible-galaxy collection install -r requirements.yml
ansible-playbook site.yml --limit proxmox   # Proxmox hosts, and the OpenTofu user, role and API token
cd ../tofu && tofu init && tofu apply       # the k3s VMs
cd ../ansible && ansible-playbook site.yml  # keepalived and k3s on the VMs
flux bootstrap github --owner=morandeirachema --repository=HomeLab --branch=main \
  --path=gitops/clusters/lab --personal     # GitOps, after creating the sops-age secret
```

Labs (on demand, see [Labs](docs/Labs.md)):

```bash
make access                     # OpenTofu token (once)
make labs-init labs-apply       # SDN, lab gateway, lab VMs (stopped)
make gateway logs               # gateway policy; journals to Loki
make lab LAB=devops CMD=start && make devops
make tui                        # console UI
```

Mac mini:

```bash
./mac-mini/bootstrap.sh   # tools, Ollama, the brain's models, ~/Notes; asks before every download
./mac-mini/macos.sh       # always-on lab server settings
make brain-vault          # create or update the notes folder on its own
```

### Bootstrap

1. Install Proxmox VE on each node, give each a static IP on VLAN 10, form the cluster, and create one cloud-init template per node (VMIDs 9001–9003).
2. Run `ansible-playbook site.yml --limit proxmox`. The `proxmox_access` role creates the OpenTofu user `tofu@pve`, a limited role and the API token, and writes the token to `~/.config/proxmox-cluster/tofu-api-token`. Put it in `tofu/terraform.tfvars` (git-ignored). Don't create the token by hand: a `--privsep 1` token with no ACL can do nothing.
3. Generate an age key and put its public key in `.sops.yaml`.
4. Put the k3s token and keepalived password in `ansible/group_vars/k3s_servers/secrets.sops.yaml`, and the app secrets in the `secrets.sops.yaml` files next to each template, all SOPS-encrypted.

The full order (templates per node, DNS, secrets) is in [Bootstrap and deploy](docs/Bootstrap-and-deploy.md).

## CI

Two workflows ([CI pipeline](docs/CI-pipeline.md)):

`validate` (`.github/workflows/validate.yml`), on every push to `main` and every pull request:

- `tofu fmt`, `tofu validate` and `tofu test` (mocked Proxmox provider); for the labs stack, `validate` and an offline plan that runs every check on `config/labs.yml`
- `ansible-lint` (production profile), `yamllint`, and a syntax check of every playbook with the SOPS vars plugin installed
- `kubectl kustomize`, and `kubeconform` on the manifests, CRDs included (community schema catalog), and on the DevOps lab's stack
- every HelmRelease rendered with `helm template` and its values, then schema-checked
- the console UI's tests against a fake Proxmox API
- `shellcheck` on the Mac mini and lab scripts, `docker compose config` on the Pi-hole file, `actionlint`, `gitleaks`
- `promtool` checks and unit tests for the alert rules

`brain` (`.github/workflows/brain.yml`), when `brain/` changes: the engine's tests on Python 3.12, the newest 3.x and Apple's `python3`, which also keep its docs in step with the code; `shellcheck`; and a smoke test of the script that builds a notes folder.

Dependabot proposes updates for the Actions, the OpenTofu provider (both stacks), the console UI's dependencies and the Pi-hole image. Testing against a live cluster is not in CI yet.

## Not managed as code

- Subscriptions (Claude, Antigravity, Obsidian Sync). See [`docs/subscriptions.md`](docs/subscriptions.md).
- Wallix application configuration.
- The LG C5 TV. See [`docs/tv-youtube-ads.md`](docs/tv-youtube-ads.md).

## Open items

Hardware and accounts (only you can do these):
- The Mac mini's address `10.10.30.50` needs a DHCP reservation on VLAN 30.
- Pi-hole's own address (`PIHOLE_IP`) and the rest of the NAS `.env` (see `dns/README.md`); then `dns_servers` in `tofu/terraform.tfvars`.
- UPS: losing two Proxmox nodes loses quorum.
- Second brain: the NAS backup isn't set up, so the notes exist only on the Mac mini's disk; the background service isn't installed; Obsidian isn't installed ([setup checklist](brain/_brain/docs/setup.md#checklist)).
- GitHub: private vulnerability reporting (the route [SECURITY.md](SECURITY.md) names), secret scanning and branch protection for `main` are off.
- Labs: a static route for `10.20.20.0/24` via `10.10.30.10` on the router, and VLANs 120 and 130 trunked to the nodes ([Labs](docs/Labs.md)).

Secrets to create before the first reconcile (none are in Git):
- `k3s_server_token` and `keepalived_auth_pass` in `ansible/group_vars/k3s_servers/secrets.sops.yaml` (from the `.example`), and `lan_nic` per Proxmox host (`ansible/host_vars`).
- Encrypted app secrets (`monitoring/`, `apps/pam-v2/`, `apps/keycloak/` `secrets.sops.yaml`), from the `secrets.example.yaml` templates, including the Telegram bot token and chat ID for alerts. Flux decrypts them with the `sops-age` secret.
- The age key for SOPS, and its public key in `.sops.yaml`.

Not built yet:
- Backups: Proxmox Backup Server, CloudNativePG backup target, and the Pi-hole config.
- OpenTofu state is local and git-ignored (it holds secrets, and this repository is public). A remote backend is needed before a second person or machine applies.
- In-cluster testing: Flux isn't bootstrapped, and CI only validates manifests statically.

Decided: no Proxmox HA. VMs are on node-local storage and k3s already spreads its servers one per node (see [Architecture](docs/Architecture.md)). Alerts go to Telegram once the bot secret exists (see [Applications](docs/Applications.md#alerts)).

Versions: every chart and image is pinned exactly and checked against upstream (see [Versions](docs/Versions.md)).
