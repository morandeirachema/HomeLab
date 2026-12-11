# Settings reference

Every configuration value the repo sets, in one place. Values come from the files named in each table. If a value here and a file disagree, the file wins: fix this page in the same commit.

`CHANGE_ME` / `REPLACE_*` marks a value you must set before anything runs.

## Hosts

| Name | Address | Role | Set in |
|---|---|---|---|
| pve01 | 10.10.10.11 | Proxmox node, Beelink S12 Pro (N100, 16 GB) | `ansible/inventory.yml` |
| pve02 | 10.10.10.12 | Proxmox node, Beelink S12 Pro (N100, 16 GB) | `ansible/inventory.yml` |
| pve03 | 10.10.10.13 | Proxmox node, Beelink S13 Pro (N150, 16 GB) | `ansible/inventory.yml` |
| k3s-1 | 10.10.20.21 | k3s server VM on pve01 | `ansible/inventory.yml`, `tofu/variables.tf` |
| k3s-2 | 10.10.20.22 | k3s server VM on pve02 | same |
| k3s-3 | 10.10.20.23 | k3s server VM on pve03 | same |
| Kubernetes API VIP | 10.10.20.20 | `k3s_vip` (TLS SAN) | `ansible/inventory.yml` |
| Ingress VIP | 10.10.30.30 | MetalLB pool (Traefik) | `gitops/infrastructure/configs/metallb-pool.yaml` |
| API VIP holder | keepalived, VRRP id 20, interface `k3s_nic: eth0`, priority 100/90/80 | keepalived on the k3s servers | `ansible/roles/keepalived/`, `ansible/group_vars/k3s_servers.yml` |
| Mac mini | 10.10.30.50 | Ollama bind address | `mac-mini/launchd/com.lab.ollama.plist` |
| NAS (Pi-hole) | `PIHOLE_IP` (not set) | DNS server | `dns/docker-compose.yml` |
| Gateway, VLAN 10 | 10.10.10.1 | Management gateway | `ansible/group_vars/proxmox/main.yml` |
| Gateway, VLAN 20 | 10.10.20.1 | Kubernetes gateway | `tofu/main.tf` |

## Networks (VLANs)

| VLAN | Subnet | Use | Used by |
|---|---|---|---|
| 10 | 10.10.10.0/24 | Proxmox management | Ansible `proxmox_base`, PAMv2 egress |
| 20 | 10.10.20.0/24 | Kubernetes nodes | `tofu/main.tf` (k3s NIC on VLAN 20), PAMv2 egress |
| 30 | 10.10.30.0/24 | Services: ingress VIP, Mac mini, NAS | MetalLB, Pi-hole records |
| 40 | 10.10.40.0/24 | Security lab (Wallix, deferred) | `tofu/main.tf` (commented), PAMv2 egress |

Bridge: `vmbr0`, VLAN-aware, VLAN IDs 2–4094 (`ansible/roles/proxmox_base/templates/interfaces.j2`).

## Virtual machines (OpenTofu)

| Setting | Value | Set in |
|---|---|---|
| Provider | `bpg/proxmox` `~> 0.110` | `tofu/versions.tf` |
| Template VMID | 9000 (Debian 12 cloud-init, must exist) | `tofu/variables.tf` |
| Datastore | `local-lvm` (or `local-zfs`) | `tofu/variables.tf` |
| k3s VMs | VMIDs 201–203, 2 vCPU, 4096 MB RAM, 40 GB disk, full clone | `tofu/variables.tf`, `tofu/main.tf` |
| k3s VM login | user `debian`, SSH key from `ssh_public_key` | `tofu/main.tf` |
| Wallix VMs | VMIDs 301–302, VLAN 40 (commented out, deferred) | `tofu/variables.tf` |
| Proxmox API | `pve_endpoint` `https://10.10.10.11:8006/`, `pve_insecure = false` (needs the lab CA on the nodes) | `tofu/terraform.tfvars` (git-ignored), `tofu/variables.tf` |
| Proxmox token | `tofu@pve!tofu` (dedicated user, `--privsep 1`) | `tofu/terraform.tfvars` |

## Hosts configuration (Ansible)

| Setting | Value | Set in |
|---|---|---|
| Proxmox login | `root` | `ansible/inventory.yml` |
| k3s login | `debian`, become | `ansible/inventory.yml` |
| NIC name | `CHANGE_ME` per host | `ansible/host_vars/<node>.yml` |
| Gateway | 10.10.10.1 | `ansible/group_vars/proxmox/main.yml` |
| k3s version | `v1.36.6+k3s1`, binary SHA-256 pinned, checked on download; no install script | `ansible/roles/k3s_server/defaults/main.yml` |
| k3s token | `CHANGE_ME` (min 32 chars; SOPS) | `ansible/roles/k3s_server/defaults/main.yml` |
| k3s unit (servers) | systemd unit from `ansible/roles/k3s_server/templates/k3s.service.j2`: `--cluster-init` (first), `--token-file`, `--tls-san 10.10.20.20`, `--disable servicelb`, `--flannel-iface eth0`, `--secrets-encryption`, `--write-kubeconfig-mode 0600` | `ansible/roles/k3s_server/tasks/main.yml` |
| Packages on Proxmox | `vlan`, `ifupdown2`, `chrony`, `prometheus-node-exporter` | `ansible/roles/proxmox_base/tasks/main.yml` |
| Proxmox repo | no-subscription | `ansible/roles/proxmox_base/tasks/main.yml` |

## Kubernetes: namespaces

| Namespace | What runs there |
|---|---|
| `flux-system` | Flux controllers, HelmRepositories, GitRepository |
| `cert-manager` | cert-manager, lab CA (`lab-ca-secret`) |
| `cnpg-system` | CloudNativePG operator |
| `metallb-system` | MetalLB |
| `keycloak` | Keycloak operator, `keycloak` instance, `keycloak-db` |
| `monitoring` | Prometheus, Grafana, Alertmanager, Loki, Uptime Kuma, PVE exporter |
| `pamv2` | PAMv2 (chart release), `pamv2-pg` |

## Kubernetes: chart and image versions

| Component | Version setting | Set in |
|---|---|---|
| cert-manager | chart `v1.21.3` | `gitops/infrastructure/controllers/cert-manager.yaml` |
| CloudNativePG | chart `0.29.x` | `gitops/infrastructure/controllers/cnpg.yaml` |
| MetalLB | chart `0.16.x` | `gitops/infrastructure/controllers/metallb.yaml` |
| Keycloak operator | `26.6.4` (vendored manifests) | `gitops/infrastructure/controllers/keycloak-operator/` |
| kube-prometheus-stack | chart `87.x` | `gitops/monitoring/kube-prometheus-stack.yaml` |
| Loki | chart `18.7.6` from `grafana-community` (Monolithic mode) | `gitops/monitoring/loki.yaml` |
| PVE exporter | image `ghcr.io/prometheus-pve/prometheus-pve-exporter:3.12.0`, Deployment | `gitops/monitoring/pve-exporter.yaml` |
| Uptime Kuma | `louislam/uptime-kuma:1` (major tag only) | `gitops/monitoring/uptime-kuma.yaml` |
| Uptime Kuma | `louislam/uptime-kuma:1` | `gitops/monitoring/uptime-kuma.yaml` |
| PAMv2 | Git tag `v0.1.1`, image digest `sha256:dbed3b77…fd3d2f` | `gitops/apps/pam-v2/source.yaml`, `release.yaml` |
| Keycloak | `k8s.keycloak.org/v2alpha1`, 2 instances | `gitops/apps/keycloak/keycloak.yaml` |
| Postgres (Keycloak) | CNPG `keycloak-db`, 2 instances, 10 GB | `gitops/apps/keycloak/postgres.yaml` |
| Postgres (PAMv2) | CNPG `pamv2-pg`, 2 instances, 10 GB | `gitops/apps/pam-v2/postgres.yaml` |

## Kubernetes: storage and ingress

| Setting | Value | Set in |
|---|---|---|
| Storage class | `local-path` (k3s built-in; kept enabled) | used by every PVC |
| Ingress class | `traefik` | `gitops/monitoring/kube-prometheus-stack.yaml` |
| Ingress IP | 10.10.30.30/32 (MetalLB pool `services`) | `gitops/infrastructure/configs/metallb-pool.yaml` |
| Lab CA | ClusterIssuer `lab-ca`, cert `lab-ca-secret` | `gitops/infrastructure/configs/issuers.yaml` |
| Keycloak TLS | secret `keycloak-tls`, DNS `keycloak.lab.local` | `gitops/apps/keycloak/certificate.yaml` |
| Grafana TLS | secret `grafana-tls`, DNS `grafana.lab.local` | `gitops/monitoring/kube-prometheus-stack.yaml` |

## Monitoring retention and sizes

| Component | Retention | Storage | Set in |
|---|---|---|---|
| Prometheus | 15 days, max 20 GB | 30 GB PVC (local-path) | `kube-prometheus-stack.yaml` |
| Grafana | — | 5 GB PVC | `kube-prometheus-stack.yaml` |
| Loki | 168 h (7 days) | 30 GB PVC, filesystem | `loki.yaml` |
| Uptime Kuma | — | 2 GB PVC | `uptime-kuma.yaml` |
| Proxmox exporter user | `monitoring@pve`, token name `exporter` (inside the `pve-exporter-credentials` secret) | — | `secrets.example.yaml` (template) |

## Identity (Keycloak)

| Setting | Value | Set in |
|---|---|---|
| Hostname | `keycloak.lab.local` | `keycloak.yaml` |
| Realm | `lab` (brute-force protection on, SSL external) | `realm-lab.yaml` |
| Client `grafana` | redirect `https://grafana.lab.local/login/generic_oauth` | `realm-lab.yaml` |
| Client `proxmox` | redirect `https://10.10.10.11:8006/*` | `realm-lab.yaml` |
| Grafana OIDC | auth/token/userinfo under `keycloak.lab.local/realms/lab` | `kube-prometheus-stack.yaml` |
| Grafana client secret | secret `grafana-oauth`, key `client-secret` | `kube-prometheus-stack.yaml` (env var) |

## PAMv2

| Setting | Value | Set in |
|---|---|---|
| Namespace | `pamv2` | `gitops/apps/pam-v2/` |
| Config | `PAM_LOG_FORMAT=json`, `PAM_LOG_LEVEL=info`, `PAM_REQUIRE_RECORDING=true`, host key and recordings under `/data` | `release.yaml` |
| Persistence | 5 GB, local-path | `release.yaml` |
| NetworkPolicy | on; egress to 10.10.10.0/24, 10.10.20.0/24, 10.10.40.0/24 | `release.yaml` |
| Metrics | ServiceMonitor on | `release.yaml` |
| Secret | `pam-secrets`, SOPS-encrypted in `gitops/apps/pam-v2/secrets.sops.yaml` | you (from the template) |

## DNS (Pi-hole v6)

| Setting | Value | Set in |
|---|---|---|
| Image | `pihole/pihole:latest` (pin a tag) | `dns/docker-compose.yml` |
| Ports | 53 TCP/UDP, 80 | `dns/docker-compose.yml` |
| Listening | `FTLCONF_dns_listeningMode: ALL` | `dns/docker-compose.yml` |
| Timezone | `Europe/Madrid` | `dns/docker-compose.yml` |
| Web password | `PIHOLE_PASSWORD` (NAS `.env`) | not in repo |
| Records | `keycloak`, `grafana`, `prometheus`, `alertmanager`, `loki`, `uptime`, `pam` → 10.10.30.30; `pve01–03` → 10.10.10.11–13; `k3s` → 10.10.20.20; `macmini` → 10.10.30.50 | `dns/docker-compose.yml` |

## Mac mini

| Setting | Value | Set in |
|---|---|---|
| Ollama bind | `127.0.0.1:11434` (localhost only) | `mac-mini/launchd/com.lab.ollama.plist` |
| Keep-alive | `10m` | same |
| Binary | `/opt/homebrew/bin/ollama` (Apple silicon path) | same |
| Chat model | `qwen3.5:9b` | `mac-mini/models.txt` |
| Embedding model | `nomic-embed-text` | `mac-mini/models.txt` |
| Casks | `obsidian`, `claude`, `antigravity-ide` | `mac-mini/Brewfile` |
| Formulae | `git`, `age`, `sops`, `ollama` | `mac-mini/Brewfile` |

## Obsidian vault

| Setting | Value | Set in |
|---|---|---|
| New notes | folder `00-inbox` | `vault/.obsidian/app.json` |
| Attachments | `03-resources/attachments` | same |
| Links | wikilinks, updated on rename | same |
| Templates | `templates/note.md`, `templates/daily.md` | `vault/templates/` |

## Secrets and encryption

| Item | Value | Set in |
|---|---|---|
| SOPS rule 1 | `*.sops.yaml` → age recipient `REPLACE_WITH_AGE_PUBLIC_KEY` | `.sops.yaml` |
| SOPS rule 2 | `gitops/**/secret*.yaml` → same recipient | `.sops.yaml` |
| age key location | `~/.config/sops/age/keys.txt` (laptop, not in repo) | — |
| Git-ignored | `tofu/terraform.tfvars`, `tofu/.terraform/`, `tofu/*.tfstate*`, `*.decrypted.yaml`, `age-key*.txt`, `vault/.obsidian/workspace*.json`, `vault/.obsidian/cache` | `.gitignore` |

## CI

| Setting | Value | Set in |
|---|---|---|
| Workflow | `validate` (push to main, pull requests) | `.github/workflows/validate.yml` |
| OpenTofu in CI | `1.8.5` | same |
| Python in CI | `3.13` (needed by ansible-core 2.22); ansible-core `2.22.1`, ansible-lint `26.11.1`, yamllint `1.38.0` | same |
| kubeconform in CI | `v0.6.7` | same |
| Skipped by kubeconform | kind `Kustomization` | same |
