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
| Ingress VIP | 10.10.20.30 | MetalLB pool (Traefik), on VLAN 20 | `gitops/infrastructure/configs/metallb-pool.yaml` |
| API VIP holder | keepalived, VRRP id 20, interface `k3s_nic: eth0`, priority 100/90/80, health check `https://127.0.0.1:6443/readyz` with k3s's admin client certificate | keepalived on the k3s servers | `ansible/roles/keepalived/`, `ansible/group_vars/k3s_servers/main.yml` |
| Mac mini | 10.10.30.50 (DHCP reservation, not set in code) | Second brain host, lab control node. Ollama binds `127.0.0.1`, not this address | `dns/docker-compose.yml` (`macmini` record) |
| Lab gateway | 10.10.30.10 | `labgw`, uplink on VLAN 30 | `ansible/inventory.yml`, `config/labs.yml` |
| Log collector | 10.10.20.31 | Alloy syslog (MetalLB pool `collector`) | `gitops/infrastructure/configs/metallb-pool.yaml`, `config/labs.yml` |
| Pi-hole | `PIHOLE_IP` = `192.168.1.211` (its own LAN address via macvlan) | DNS server | NAS project `.env`, `dns/docker-compose.yml` |
| Pi-hole upstreams | `PIHOLE_UPSTREAMS`, default Quad9 (`9.9.9.9;149.112.112.112`) | resolvers the Pi-hole forwards to | NAS project `.env`, `dns/docker-compose.yml` |
| Gateway, VLAN 10 | 10.10.10.1 | Management gateway | `ansible/group_vars/proxmox/main.yml` |
| Gateway, VLAN 20 | 10.10.20.1 | Kubernetes gateway | `tofu/main.tf` |

## Networks (VLANs)

| VLAN | Subnet | Use | Used by |
|---|---|---|---|
| 10 | 10.10.10.0/24 | Proxmox management | Ansible `proxmox_base`, PAMv2 egress |
| 20 | 10.10.20.0/24 | Kubernetes nodes, API VIP, ingress VIP | `tofu/main.tf` (k3s NIC on VLAN 20), MetalLB, Pi-hole records, PAMv2 egress |
| 30 | 10.10.30.0/24 | Services: Mac mini, lab gateway uplink | Pi-hole records, `config/labs.yml` (`uplink`) |
| 40 | 10.10.40.0/24 | PAM lab (WALLIX, AD DC) | `tofu/main.tf` (the `pam_lab` resource, off until `pam_lab_enabled`), PAMv2 egress |
| 120 | 10.20.20.0/24 | DevOps lab (SDN vnet `devops`) | `config/labs.yml` |
| 130 | 10.20.30.0/24 | Cyber range (SDN vnet `cyber`, isolated) | `config/labs.yml` |

Bridge: `vmbr0`, VLAN-aware, VLAN IDs 2–4094 (`ansible/roles/proxmox_base/templates/interfaces.j2`).

## Virtual machines (OpenTofu)

| Setting | Value | Set in |
|---|---|---|
| Provider | `bpg/proxmox` `~> 0.110` (platform) and `~> 0.124` (labs), both locked to `0.125.2` | `tofu/versions.tf`, `tofu/labs/versions.tf`, the two `.terraform.lock.hcl` |
| k3s VM image | Debian 13 genericcloud, build `20261017-2634`, sha512 checked, downloaded to `local` on each node as `k3s-debian-13-genericcloud-…qcow2`; cloud-init vendor data (`local:snippets/k3s-vendor-data.yaml`) installs the guest agent | `tofu/variables.tf` (`k3s_image`, `image_datastore`), `tofu/main.tf` |
| Datastore | `local-lvm` (or `local-zfs`) | `tofu/variables.tf` |
| k3s VMs | VMIDs 201–203, 2 vCPU, 6144 MB RAM, 150 GB disk, imported from the image on the same node | `tofu/variables.tf`, `tofu/main.tf` |
| k3s VM DNS | `dns_servers` (set it to the Pi-hole); empty uses the Proxmox host's DNS | `tofu/terraform.tfvars` |
| k3s VM login | user `debian`, SSH key from `ssh_public_key` | `tofu/main.tf` |
| PAM lab VMs | VMIDs 300–304, 10.10.40.41–45, VLAN 40 (off until `pam_lab_enabled`) | `tofu/variables.tf` |
| Proxmox API | `pve_endpoint` `https://10.10.10.11:8006/`, `pve_insecure`: default `false`; the template sets `true` until the nodes serve lab-CA certificates (Setup part 8) | `tofu/terraform.tfvars` (git-ignored), `tofu/variables.tf` |
| Proxmox token | `tofu@pve!tofu` (`--privsep 1`; role `TofuProvisioner` on `/` for the user and the token), created by Ansible | `ansible/roles/proxmox_access/defaults/main.yml`, `tofu/terraform.tfvars` |

## Hosts configuration (Ansible)

| Setting | Value | Set in |
|---|---|---|
| Proxmox login | `root` | `ansible/inventory.yml` |
| k3s login | `debian`, become | `ansible/inventory.yml` |
| NIC name | `nic0` on every node (names pinned by Proxmox VE 9); override per host | `ansible/group_vars/proxmox/main.yml`, `ansible/host_vars/<node>.yml` |
| Gateway | 10.10.10.1 | `ansible/group_vars/proxmox/main.yml` |
| k3s version | `v1.36.7+k3s1`, binary SHA-256 pinned, checked on download; no install script | `ansible/roles/k3s_server/defaults/main.yml` |
| k3s token | `CHANGE_ME` (min 32 chars) | default in `ansible/roles/k3s_server/defaults/main.yml`; real value in `ansible/group_vars/k3s_servers/secrets.sops.yaml` |
| keepalived password | `CHANGE_ME` (exactly 8 chars) | default in `ansible/roles/keepalived/defaults/main.yml`; real value in the same SOPS file |
| SOPS for Ansible | `community.sops` vars plugin, collection `2.5.2` | `ansible/ansible.cfg`, `ansible/requirements.yml` |
| VRRP firewall | VRRP (protocol 112) only from the other k3s servers; `vrrp-firewall.service` reapplies it at boot | `ansible/roles/keepalived/` |
| k3s unit (servers) | systemd unit from `ansible/roles/k3s_server/templates/k3s.service.j2`: `--cluster-init` (on `k3s_server_init_host`, the first server), `--token-file`, `--tls-san 10.10.20.20` and `--tls-san k3s.lab.local`, `--disable servicelb`, `--flannel-iface {{ k3s_nic }}`, `--secrets-encryption`, `--etcd-expose-metrics` (etcd metrics on `<node IP>:2381`, scraped by Prometheus), `--write-kubeconfig-mode 0600` | `ansible/roles/k3s_server/tasks/main.yml` |
| Packages on Proxmox | `vlan`, `ifupdown2`, `chrony`, `prometheus-node-exporter` | `ansible/roles/proxmox_base/tasks/main.yml` |
| Proxmox repo | no-subscription; PVE and Ceph enterprise repos removed | `ansible/roles/proxmox_base/tasks/main.yml` |

## Kubernetes: namespaces

| Namespace | What runs there |
|---|---|
| `flux-system` | Flux controllers, HelmRepositories, GitRepository, Prometheus Operator CRDs release |
| `cert-manager` | cert-manager, lab CA (`lab-ca-secret`) |
| `cnpg-system` | CloudNativePG operator |
| `metallb-system` | MetalLB |
| `keycloak` | Keycloak operator, `keycloak` instance, `keycloak-db` |
| `monitoring` | Prometheus, Grafana, Alertmanager, Loki, Alloy, Uptime Kuma, PVE exporter, alert rules (`lab-alerts`) |
| `pamv2` | PAMv2 (chart release), `pamv2-pg` |

## Kubernetes: chart and image versions

| Component | Version setting | Set in |
|---|---|---|
| cert-manager | chart `v1.21.3` (ServiceMonitor on; depends on `prometheus-operator-crds`) | `gitops/infrastructure/controllers/cert-manager.yaml` |
| CloudNativePG | chart `0.30.0` (operator 1.31.0) | `gitops/infrastructure/controllers/cnpg.yaml` |
| MetalLB | chart `0.16.2` | `gitops/infrastructure/controllers/metallb.yaml` |
| Keycloak operator | `26.6.4` (vendored manifests) | `gitops/infrastructure/controllers/keycloak-operator/` |
| Prometheus Operator CRDs | chart `prometheus-operator-crds` `33.0.2` (operator v0.95.2) | `gitops/infrastructure/controllers/prometheus-operator-crds.yaml` |
| kube-prometheus-stack | chart `96.2.1` (`crds.enabled: false`; controller manager, scheduler and kube-proxy scraping off for k3s; etcd scraped at `10.10.20.21-23:2381`; Flux state metrics through kube-state-metrics) | `gitops/monitoring/kube-prometheus-stack.yaml` |
| Loki | chart `22.0.1` (Loki 3.7.11) from `grafana-community` (Monolithic mode, `singleBinary` 1 replica, caches off) | `gitops/monitoring/loki.yaml` |
| Alloy | chart `1.16.1` from `grafana` (Alloy v1.22.1), 1 replica | `gitops/monitoring/alloy.yaml` |
| PVE exporter | image `ghcr.io/prometheus-pve/prometheus-pve-exporter:3.12.0`, Deployment | `gitops/monitoring/pve-exporter.yaml` |
| Uptime Kuma | `louislam/uptime-kuma:2.5.13` | `gitops/monitoring/uptime-kuma.yaml` |
| PAMv2 | Git tag `v0.4.0`, image digest `sha256:224911e6…6589c3` | `gitops/apps/pam-v2/source.yaml`, `release.yaml` |
| Keycloak | `k8s.keycloak.org/v2alpha1`, 2 instances | `gitops/apps/keycloak/keycloak.yaml` |
| Postgres (Keycloak) | CNPG `keycloak-db`, 2 instances, 10 GB | `gitops/apps/keycloak/postgres.yaml` |
| Postgres (PAMv2) | CNPG `pamv2-pg`, 2 instances, 10 GB | `gitops/apps/pam-v2/postgres.yaml` |

## Kubernetes: storage and ingress

| Setting | Value | Set in |
|---|---|---|
| Storage class | `local-path` (k3s built-in; kept enabled) | used by every PVC |
| Ingress class | `traefik` (Ingress for Grafana and Uptime Kuma; IngressRoute for Keycloak) | `kube-prometheus-stack.yaml`, `uptime-kuma.yaml`, `gitops/apps/keycloak/ingressroute.yaml` |
| Ingress IP | 10.10.20.30/32 (MetalLB pool `services`, VLAN 20) | `gitops/infrastructure/configs/metallb-pool.yaml` |
| Lab CA | ClusterIssuer `lab-ca`, cert `lab-ca-secret` | `gitops/infrastructure/configs/issuers.yaml` |
| Keycloak TLS | secret `keycloak-tls`, DNS `keycloak.lab.local`; Traefik re-encrypts to port 8443 and checks it against the lab CA (ServersTransport `keycloak`) | `gitops/apps/keycloak/certificate.yaml`, `ingressroute.yaml` |
| Grafana TLS | secret `grafana-tls`, DNS `grafana.lab.local`; its `ca.crt` is mounted so Grafana trusts Keycloak | `gitops/monitoring/kube-prometheus-stack.yaml` |
| Uptime Kuma TLS | secret `uptime-kuma-tls`, DNS `uptime.lab.local` | `gitops/monitoring/uptime-kuma.yaml` |

## Monitoring retention and sizes

| Component | Retention | Storage | Set in |
|---|---|---|---|
| Prometheus | 15 days, max 20 GB | 30 GB PVC (local-path) | `kube-prometheus-stack.yaml` |
| Grafana | — | 5 GB PVC | `kube-prometheus-stack.yaml` |
| Loki | 168 h (7 days) | 30 GB PVC, filesystem | `loki.yaml` |
| Uptime Kuma | — | 2 GB PVC | `uptime-kuma.yaml` |
| Scraping | every ServiceMonitor, PodMonitor, Probe and rule in the cluster (`*SelectorNilUsesHelmValues: false`) | — | `kube-prometheus-stack.yaml` |
| Proxmox exporter user | `monitoring@pve`, token name `exporter`, role PVEAuditor (created by Ansible `proxmox_access`; the secret goes in the `pve-exporter-credentials` secret); trusts the lab CA through `REQUESTS_CA_BUNDLE` | — | `secrets.example.yaml` (template), `pve-exporter.yaml` |
| Blackbox exporter | chart `prometheus-blackbox-exporter` 12.1.1 (v0.30.0); module `https_lab_ca`; probes pve01–03:8006, Pi-hole, Keycloak, Grafana every minute | — | `gitops/monitoring/blackbox-exporter.yaml` |
| Host certificates | `pve01–03`, `pihole` in `cert-manager`; 1 year, reissued 30 days before expiry, RSA 2048 | — | `gitops/infrastructure/configs/host-certificates.yaml` |

## Identity (Keycloak)

| Setting | Value | Set in |
|---|---|---|
| Hostname | `keycloak.lab.local` | `keycloak.yaml` |
| Resources | 2 instances, 200m CPU and 1 GiB requested, 1.5 GiB limit each; `metrics-enabled` | `keycloak.yaml` |
| Realm | `lab` (brute-force protection on, SSL external, passwords of 12+ characters) | `realm-lab.yaml` |
| Groups | `lab-admins`, `lab-viewers`; `groups` claim without path in ID token, access token and userinfo | `realm-lab.yaml` |
| Client `grafana` | redirect `https://grafana.lab.local/login/generic_oauth`, PKCE S256, secret from `keycloak-client-secrets` | `realm-lab.yaml` |
| Client `proxmox` | redirects `https://pve01–03.lab.local:8006`, secret from `keycloak-client-secrets` | `realm-lab.yaml` |
| Grafana OIDC | auth/token/userinfo under `keycloak.lab.local/realms/lab`; `root_url` `https://grafana.lab.local/`; `lab-admins` → Admin, `lab-viewers` → Viewer, strict | `kube-prometheus-stack.yaml` |
| Proxmox realm | `keycloak` (OpenID, username from `preferred_username`, users and groups auto-created, groups overwritten at sign-in); `lab-admins-keycloak` → Administrator, `lab-viewers-keycloak` → PVEAuditor | `ansible/roles/proxmox_access/defaults/main.yml` |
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
| Image | `pihole/pihole:2026.11.0` | `dns/docker-compose.yml` |
| Network | macvlan: own LAN address `PIHOLE_IP` (DSM keeps 80/443 on the NAS) | `dns/docker-compose.yml`, NAS `.env` |
| Web | `FTLCONF_webserver_port: 80r,443s` (80 redirects to HTTPS) | `dns/docker-compose.yml` |
| Listening | `FTLCONF_dns_listeningMode: ALL` | `dns/docker-compose.yml` |
| Timezone | `Europe/Madrid` | `dns/docker-compose.yml` |
| Web password | `PIHOLE_PASSWORD` (NAS `.env`) | not in repo |
| Records | `keycloak`, `grafana`, `uptime` → 10.10.20.30; `pve01–03` → 10.10.10.11–13; `k3s` → 10.10.20.20; `macmini` → 10.10.30.50 | `dns/docker-compose.yml` |

## Mac mini

| Setting | Value | Set in |
|---|---|---|
| Ollama bind | `127.0.0.1:11434` (localhost only) | `mac-mini/launchd/com.lab.ollama.plist` |
| Keep-alive | `10m` | same |
| Binary | `/opt/homebrew/bin/ollama` (Apple silicon path) | same |
| Chat model | `qwen3.5:9b-q4_K_M` | `mac-mini/models.txt`, `brain/_brain/config.json` |
| Embedding model | `qwen3-embedding:0.6b` | same |
| Second brain packages | formulae `ollama`, `llama.cpp`; casks `obsidian`, `claude`, `antigravity-ide`, `lm-studio` | `mac-mini/Brewfile` |
| Control-node packages | `git`, `age`, `sops`, `opentofu`, `ansible`, `kubectl`, `helm`, `flux`, `k9s`, `jq`, `shellcheck`, `uv`, `gnupg`, `sevenzip`; cask `tailscale-app` | `mac-mini/Brewfile` |
| Other packages | casks `utm`, `orbstack`, `monitorcontrol`; formulae `openbao`, `step` | `mac-mini/Brewfile` |
| System settings | firewall with stealth mode, security responses and XProtect installed automatically (macOS updates wait for you), no sleep, restart after power loss, key-only SSH, Touch ID for sudo | `mac-mini/macos.sh` |

## Second brain

| Setting | Value | Set in |
|---|---|---|
| Notes folder | `~/Notes`, a git repository with no remote | `NOTES` in the `Makefile` (`make brain-vault`) |
| Engine settings | models, loop interval, digest hour, backup schedule | `brain/_brain/config.json` (shipped, public) |
| This Mac's settings | NAS share, encryption: overrides the shipped file | `~/Notes/brain.config.json` (never in this repo) |
| Obsidian settings, templates | copied once into the notes folder, then its own | `brain/seed/` |
| All engine keys | | [engine reference](../brain/_brain/docs/engine.md#configuration-_brainconfigjson) |

## Labs (`config/labs.yml`, `tofu/labs/`)

| Item | Value | Set in |
|---|---|---|
| SDN zone | `labs`, type `vlan` on `vmbr0` | `config/labs.yml` |
| Vnet `devops` | VLAN 120, `10.20.20.0/24`, DHCP .100–.199, internet allowed, gateway `10.20.20.1` | `config/labs.yml` |
| Vnet `cyber` | VLAN 130, `10.20.30.0/24`, DHCP .100–.199, isolated (DHCP only) | `config/labs.yml` |
| Lab gateway | LXC `labgw`, VMID 110 on pve01, 1 core, 256 MB, 2 GB; uplink `10.10.30.10/24` on VLAN 30; upstream DNS `192.168.1.211`, the Pi-hole (`uplink.dns`); domain `labs.home.arpa`; management from `10.10.0.0/16` | `config/labs.yml`, `ansible/inventory.yml` |
| Pools | `infra`, `devops`, `cyber`, `cissp` | `config/labs.yml` |
| DevOps VMs | `devk3s1` 2001 (pve02, .11), `devk3s2` 2002 (pve03, .12), `forge` 2003 (pve03, .20); 2 cores, 2 GB; 20/20/40 GB | `config/labs.yml`, `ansible/inventory.yml` |
| DevOps lab versions | practice k3s `v1.36.7+k3s1`; Forgejo `15.0.10`, runner `13.2.0`; stack: Prometheus 3.13.6, Grafana 13.3.2 (by digest), kubectl `v1.36.5` in its workflow | `ansible/roles/devops_k3s/defaults/main.yml`, `ansible/roles/forgejo/defaults/main.yml`, `labs/devops/monitoring-stack/` |
| Lab images | Debian 13 cloud image `20261017-2634` and container template `13.6-1`, sha512 checked | `tofu/labs/variables.tf` |
| Lab VMID ranges | DevOps 2000–2999, cyber 3000–3999, CISSP 4000–4999 | `config/labs.yml` |
| Log collector | Alloy syslog `10.10.20.31:1514` (TCP, RFC 5424), MetalLB pool `collector` (autoAssign off) | `config/labs.yml`, `gitops/monitoring/alloy-syslog.yaml`, `gitops/infrastructure/configs/metallb-pool.yaml` |
| Lab TLS to Proxmox | `proxmox_insecure` is unset by default (labs stack), so the provider reads `PROXMOX_VE_INSECURE`, which defaults to `true` (`make lab`, `make tui`), until the nodes serve lab-CA certificates; the platform stack's `pve_insecure` defaults to `false` | `tofu/labs/variables.tf`, `Makefile` |
| Tailscale | off (`tailscale_enabled: false`); subnet router advertises 10.10.10.0/24, 10.10.20.0/24, 10.10.30.0/24 and 10.20.20.0/24 | `ansible/roles/tailscale/defaults/main.yml` |
| API token for labs | `PROXMOX_VE_API_TOKEN` from `~/.config/proxmox-cluster/tofu-api-token` (the Makefile exports it) | `Makefile` |

## Secrets and encryption

| Item | Value | Set in |
|---|---|---|
| SOPS rule 1 (first match wins) | `gitops/**/*.sops.yaml` → age recipient `REPLACE_WITH_AGE_PUBLIC_KEY`, encrypting only `data` and `stringData` | `.sops.yaml` |
| SOPS rule 2 | every other `*.sops.yaml` (the Ansible group vars) → same recipient, every value encrypted | `.sops.yaml` |
| age key location | `~/.config/sops/age/keys.txt` (laptop, not in repo) | — |
| Git-ignored | both stacks' `terraform.tfvars`, `.terraform/` and `*.tfstate*`; `*.decrypted.yaml`; age keys (`age-key*.txt`, `*.agekey`, `keys.txt`); `.env*`; kubeconfigs; `*.pem`, `*.key`, `dns/tls/`, `ansible/lab-tls/`; `artifacts/` (lab disk images); `brain/.brain/` | `.gitignore` |
| Credentials Ansible writes on this machine | `~/.config/proxmox-cluster/`: `tofu-api-token`, `pve-exporter-token` (delete it once it is in SOPS), `forgejo-admin-password`, `devops-kubeconfig`, `devops-grafana-admin-password` (all 0600) | roles `proxmox_access`, `forgejo`, `devops_k3s` |

## CI

| Setting | Value | Set in |
|---|---|---|
| Workflows | `validate` (push to main, pull requests); `brain` (the same events, only when `brain/` changes) | `.github/workflows/validate.yml`, `brain.yml` |
| Brain tests in CI | Python `3.12` and `3.x` on Ubuntu, `/usr/bin/python3` on macOS | `.github/workflows/brain.yml` |
| uv in CI | `0.13.10` (console UI tests) | `.github/workflows/validate.yml` |
| Dependabot | weekly: GitHub Actions, `bpg/proxmox` in `tofu/` and `tofu/labs/` (one grouped PR), uv in `tui/`, the Pi-hole image in `dns/` | `.github/dependabot.yml` |
| OpenTofu in CI | `1.13.11` (`opentofu/setup-opentofu` v2.0.2) | same |
| Python in CI | `3.13` (needed by ansible-core 2.22); ansible-core `2.22.1`, ansible-lint `26.11.1`, yamllint `1.38.0` | same |
| kubeconform in CI | `v0.8.0`, CRD schemas from the datreeio CRDs-catalog | same |
| helm in CI | `v3.22.2` (renders every HelmRelease, with PyYAML `6.0.3`) | same |
| actionlint, gitleaks in CI | `1.7.12`, `8.30.1` | same |
| promtool in CI | Prometheus `3.17.0` (checks and unit-tests the alert rules) | same |
| Tool downloads | each checked against a SHA-256 in the workflow `env:` | same |
| Skipped by kubeconform | kinds `Kustomization` (kustomize config) and `CustomResourceDefinition` | same |
