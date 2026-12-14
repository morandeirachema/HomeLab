# Gaps and open items

Status after the December 2026 audits. **Fixed** means the repo now handles it. **Open** means it needs your input, a live cluster, or work that isn't built yet. The open items keep their numbers, because other pages refer to them. The second brain has its own list: [brain gaps](../brain/_brain/docs/gaps.md).

## Fixed in the repo

### Deploy blockers found by the audit

| Gap | What changed |
|---|---|
| The API VIP never came up: keepalived checked `/healthz`, which answers 401 because k3s turns anonymous auth off | The health check uses k3s's unauthenticated `/ping` |
| Loki couldn't install: chart 18.7.6 rejected the values (`monolithic:` isn't a values key, the scalable targets defaulted to 3 replicas, no schema) | Values use `singleBinary`, zero scalable replicas and a TSDB v13 schema. Caches, gateway and canary are off (the chunks cache alone requested about 9.8 GiB) |
| One template VMID 9000 "on each node" is impossible (VMIDs are cluster-wide; joining nodes must be empty; local disks can't be cloned across nodes) | One template per node (9001–9003, `template_vmids`), created after the cluster forms, with a plan-time check |
| The ingress VIP 10.10.30.30 was on VLAN 30, where the k3s VMs have no NIC, so MetalLB couldn't answer for it | The VIP is 10.10.20.30 on VLAN 20; DNS records and docs follow |
| The `monitoring` layer would stall: its ServiceMonitor needed CRDs that only a HelmRelease in the same layer installs | `prometheus-operator-crds` installs the CRDs in `infra-controllers`; kube-prometheus-stack has `crds.enabled: false` |
| Ansible couldn't read SOPS files, and `.sops.yaml` had no rule for the file the docs said to encrypt | `ansible.cfg` enables the `community.sops` vars plugin (`requirements.yml`); secrets go in `group_vars/k3s_servers/secrets.sops.yaml` |

### Other fixes

| Gap | What changed |
|---|---|
| The PVE exporter and PAMv2 ServiceMonitors had no `release` label, so Prometheus ignored them | Prometheus selects every ServiceMonitor, PodMonitor, Probe and rule |
| The Keycloak operator created an NGINX-style Ingress by default | Off; a Traefik IngressRoute re-encrypts to Keycloak and checks its certificate against the lab CA |
| Pi-hole served the admin UI over HTTP on port 80 (`80o`), and DSM already uses 80/443 on the NAS | `80r,443s` (port 80 redirects); Pi-hole gets its own LAN address on a macvlan network |
| No logs reached Loki, and Grafana had no Loki datasource | Alloy ships pod logs; Grafana provisions a Loki datasource |
| Grafana didn't trust the lab CA for Keycloak sign-in | The lab CA (`ca.crt` from `grafana-tls`) is mounted and set as `tls_client_ca`; `dns_servers` lets the VMs use the Pi-hole |
| Flux wouldn't manage itself: the bootstrap path had a `kustomization.yaml` without `flux-system/` | That file is removed, so Flux generates one that includes `flux-system/` |
| `--flannel-iface eth0` was hard-coded | Uses `k3s_nic` |
| The VRRP firewall rules were lost on reboot | A script and `vrrp-firewall.service` reapply them at boot |
| `keepalived.conf` (holds the VRRP password) was world-readable | Mode 0600 |
| `/etc/network/interfaces` dropped `source /etc/network/interfaces.d/*` (Proxmox SDN) | Kept |
| The PVE 9 Ceph enterprise repo made `apt update` fail without a subscription | The PVE and Ceph enterprise repos are removed (deb822 and legacy files) |
| 4 GB VMs were too small for the stack | 6 GB per k3s VM (16 GB nodes) |
| DNS names pointed at the ingress with nothing behind them | Uptime Kuma has an Ingress; the Prometheus, Alertmanager, Loki and PAM names are removed (no login, or no ingress yet) |
| Chart ranges (`0.16.x`, `0.29.x`, `87.x`) | Exact pins: MetalLB 0.16.2, CloudNativePG 0.29.2, kube-prometheus-stack 87.19.0 |
| CI skipped 33 of 61 resources and never rendered the Helm charts | CI checks CRDs against the community schema catalog, renders every HelmRelease with its values, and adds Ansible syntax, compose, actionlint and gitleaks checks |
| Docs: two "step 5"s, "8+ characters" (it's exactly 8), encrypted group vars claimed to exist | Corrected |

### Upgrades (December 2026, second pass)

| Item | Change |
|---|---|
| kube-prometheus-stack 87.19.0 and `prometheus-operator-crds` 30.0.1 | 96.2.1 and 33.0.2, both operator v0.95.2. The UPGRADE.md notes for 88–96 touch no value this repo sets; Alertmanager and Prometheus now use distroless images |
| Loki chart 18.7.6 | 22.0.1 (Loki 3.7.11). The breaking changes in 19–22 cover the gateway (off here), MinIO (unused) and unknown top-level keys (none) |
| CloudNativePG chart 0.29.2 | 0.30.0 (operator 1.31.0). Each cluster rolls once on upgrade. New databases revoke `CONNECT` from `PUBLIC`; Keycloak connects as the database owner, so it isn't affected |
| Alloy chart 1.16.0 | 1.16.1 (Alloy v1.22.1) |
| k3s v1.36.6+k3s1 | v1.36.7+k3s1, SHA-256 from the release's `sha256sum-amd64.txt`. v1.37 is a minor upgrade and isn't done |
| `setup-opentofu@v1` ran on Node 20 | v2.0.2 runs on Node 24 (Dependabot PR) |
| CI tools: OpenTofu 1.8.5, kubeconform v0.6.7, helm v3.19.0 | OpenTofu 1.13.11, kubeconform v0.8.0, helm v3.22.2 (SHA-256 pinned) |

### Alerting, HA and more gaps (December 2026, second pass)

| Item | Change |
|---|---|
| No alert rules beyond the chart defaults | PrometheusRule `lab-alerts`: Proxmox quorum, nodes, k3s VMs, storage; cert-manager expiry and readiness; Flux reconciliation. Unit-tested with promtool in CI |
| The default k3s setup made the controller manager, scheduler and kube-proxy alerts fire forever (k3s binds their metrics to 127.0.0.1) | Those scrapes and their rules are off; etcd is scraped through k3s `--etcd-expose-metrics` |
| cert-manager had no metrics scrape | ServiceMonitor on (depends on `prometheus-operator-crds`) |
| Flux state wasn't visible to Prometheus | kube-state-metrics custom resource state builds `gotk_resource_info` |
| Alerts reached nobody (the chart routes everything to `null`) | Alertmanager sends to Telegram; token and chat ID from a SOPS secret through `bot_token_file` and `chat_id_file` |
| Loki's 7-day retention was never applied: Loki 3 ignores `retention_period` unless the compactor's retention is on, so logs would fill the 30 GB volume | `compactor.retention_enabled: true` with `delete_request_store: filesystem`; the rendered config passes `loki -verify-config` (3.7.11) |
| A k3s version change downloaded the new binary but never restarted k3s, so upgrades didn't take effect | The download notifies the restart; handlers run before the API wait, and each server must be Ready before the next (`serial: 1`) |
| The Proxmox hosts ran node-exporter, but nothing scraped it | Prometheus scrapes `10.10.10.11-13:9100` as job `node-exporter`, so the default node alerts cover the hosts |
| `infra-configs` didn't wait for health, so apps could request certificates before the `lab-ca` issuer was ready | `wait: true` on `infra-configs` |
| The bootstrap guide created the `sops-age` secret before the cluster existed | Moved to step 5, before `flux bootstrap`, with the `flux-system` namespace created first |
| The bootstrap guide's app-secret list missed Keycloak's first admin | Listed, with the Telegram bot secret |
| The realm comment promised a PAM v2 client | Corrected; noted that realm imports don't update an existing realm |
| Proxmox HA not configured | Decided against: node-local storage can't fail over, and k3s already spreads its servers one per node. See [Architecture](Architecture.md) |

### Code review fixes and Keycloak (December 2026, third pass)

| Item | Change |
|---|---|
| The VRRP firewall unit formed a boot ordering cycle with Debian's `cloud-init-network.service`; systemd breaks a cycle by dropping a unit, which could leave VRRP open or the VM offline | Early-boot unit like `netfilter-persistent` (`DefaultDependencies=no`, after local filesystems and module loading) |
| A run that failed between the k3s download and the restart left the old version running for good (the next run saw the new binary and changed nothing) | `force_handlers: true` on the k3s play, and a restart whenever the node reports another version than `k3s_server_version` |
| 40 GB VM disks couldn't hold the volumes local-path puts on one VM (Prometheus and Loki alone ask for 60 GB) | 150 GB per VM on the 500 GB nodes; disk plan in [Architecture](Architecture.md#disk-plan-per-node) |
| The PVE exporter checked TLS (`verify_ssl: true`) with no lab CA in its pod, so every scrape would fail once the nodes had lab-CA certificates | The lab CA (`ca.crt` only) is mounted and `REQUESTS_CA_BUNDLE` points at it; with `verify_ssl: false` requests ignores it |
| Losing pve01 (the host the exporter asks) gave only a warning after 10 minutes | `ProxmoxExporterDown` is critical after 5 minutes; `ProxmoxHostDown` (node-exporter on each host) names the host after 3 |
| Proxmox and Pi-hole certificates were copied by hand, lasted 90 days, and nothing watched the copies | One-year certificates from cert-manager (`host-certificates.yaml`), installed on Proxmox by Ansible; the blackbox exporter alerts 21 days before a served certificate expires |
| The bootstrap guide made the OpenTofu token with `--privsep 1` but gave it no ACL, so it could do nothing (and said `--privsep 0` means root) | Ansible `proxmox_access` creates the user, a limited role, and the token, with the role on both the user and the token |
| Grafana's OAuth redirect would be `http://grafana.lab.local:3000/...` (no `root_url`), which Keycloak rejects | `server.root_url: https://grafana.lab.local/` |
| Keycloak client secrets had to be copied out of the admin console; the Proxmox client allowed only `https://10.10.10.11:8006`; no groups or roles | Secrets from SOPS through realm-import placeholders; redirects for all three nodes by name; groups `lab-admins` and `lab-viewers` map to Grafana and Proxmox roles. Guide and exercises: [Keycloak lab](Keycloak-lab.md) |
| Keycloak asked for about 1.7 GiB per pod by default on 6 GB VMs | 1 GiB request, 1.5 GiB limit |
| The k3s VMs had no automatic security updates | `debian_autoupdates` (unattended-upgrades, from the Lab repo) |

### Lab repo merged (December 2026)

The separate Lab repository is folded in. What came over, and what changed on the way:

| Item | Change |
|---|---|
| Labs OpenTofu stack | `tofu/labs/` with its own state, from `config/labs.yml`. Lab segments moved off the platform's VLANs: `devops` VLAN 120 (`10.20.20.0/24`), `cyber` VLAN 130 (`10.20.30.0/24`); a plan-time check refuses tags 10–40. Lab's observability VM and NAS storage were left out |
| Lab gateway | `labgw` on pve01 with its uplink on VLAN 30 (`10.10.30.10`), management from `10.10.0.0/16` |
| Logs | Lab's rsyslog forwarding now targets Alloy in k3s (`loki.source.syslog`, MetalLB `10.10.20.31`, pool with autoAssign off so Traefik keeps .30). The config passes `alloy validate` (v1.22.1) |
| DevOps lab | Practice k3s (role renamed `devops_k3s`, same k3s pin as the platform), Forgejo and its runner, and the CI-deployed monitoring stack in `labs/devops/` |
| Cyber range, CISSP labs | Guides adapted to this cluster; CISSP projects reworked around Keycloak, SOPS, Flux and the alert tests |
| Remote access | Tailscale role (subnet routes: platform VLANs and routed lab nets), `make lab`, and the console UI (`tui/`, 21 tests) |
| Mac mini | Control-node tools in its Brewfile and `macos.sh` (Mac mini part of Lab's script) |
| Scripts | `lab-ctl.sh` and `stack-push.sh` read flow-style inventory entries (Lab's awk assumed block style) |
| CI | Labs stack validate and offline plan, ansible-lint and syntax check on every playbook, shellcheck on scripts, kubeconform on the DevOps stack, console UI tests |

### Repositories merged, renamed and made public (December 2026, fourth pass)

| Item | Change |
|---|---|
| The repository was `ProxmoxCluster` and private | Renamed `HomeLab` and made public. Every commit's author email was rewritten to the GitHub noreply address first, and the whole history was scanned for secrets (none: placeholders and test values only) |
| The Lab and ObsidianIA repositories existed beside this one | Both merged here and deleted on GitHub |
| The second brain was a separate repository that pushed every note to GitHub | Its engine, rules, playbooks, docs and tests are in `brain/`. The notes moved to `~/Notes` on the Mac mini, a git repository with no remote; `make brain-vault` links the engine in. The engine refuses to run from this checkout, and machine settings go in `~/Notes/brain.config.json` |
| `vault/` was an empty Obsidian skeleton with a different layout; the docs sent Obsidian AI plugins to Ollama | Removed; the docs point to `brain/` |
| The Mac mini pulled `qwen3.5:9b` and `nomic-embed-text`, not the models the brain uses; `bootstrap.sh` would start a second Ollama beside Homebrew's on the same port | `models.txt` lists `qwen3.5:9b-q4_K_M` and `qwen3-embedding:0.6b`; `bootstrap.sh` stops Homebrew's service first |
| With the engine linked in, every backup held links that a restore refuses, so every restore drill failed | Backups leave out links that point outside the notes folder; `make brain-vault` puts them back. Found by running a real backup and drill on `~/Notes`; covered by a test |
| Dependabot watched one OpenTofu stack of two, and no Python dependencies; the labs lock file carried the old `~> 0.110` constraint | Both stacks (one grouped PR), `tui/` (uv); the constraint matches `tofu/labs/versions.tf`. Dependabot alerts are on |
| CI had no checks for the brain | The `brain` workflow: tests on Python 3.12, 3.x and Apple's `python3`, shellcheck, and a smoke test of `link-vault.sh` |
| Docs audit: the README created the OpenTofu token by hand (`pveum`, a token with no ACL) while the bootstrap guide used Ansible; the CI docs described one workflow and half of Dependabot; the settings page gave the Mac mini's address as Ollama's bind address, had the SOPS rules the wrong way round and missed VLANs 120 and 130; diagrams showed no labs, no host syslog and no second brain; links and comments pointed at the deleted Lab repository | Corrected; diagrams redrawn where they were incomplete, and one added for where the second brain's parts live |

### Docs audit and more gaps (December 2026, fifth pass)

Every Markdown file was read against the code it describes.

| Item | Change |
|---|---|
| The alerts table still had `ProxmoxExporterDown` as a warning after 10 minutes, and missed `ProxmoxHostDown`, `TLSCertificateExpiringSoon` and `EndpointProbeFailing`; the blackbox exporter wasn't listed as a component | [Applications](Applications.md) matches `alert-rules.yaml` and lists the exporter |
| Nothing said who creates the Proxmox exporter's user and token (`monitoring@pve!exporter`); no role does | Documented as a manual step ([Bootstrap and deploy](Bootstrap-and-deploy.md), step 1.8) and listed as open item 20 |
| The infrastructure page described `site.yml` as two roles, and said `proxmox_base` adds a backup server | It lists the three plays, `proxmox_access`, `debian_autoupdates`, the lab roles and playbooks; the backup-server line is gone (the role only carries a comment) |
| The GitOps layout left out `host-certificates.yaml`, the `collector` MetalLB pool, Alloy's syslog Service and the blackbox exporter | Added |
| The PAM v2 folder README created its secret with `kubectl` and said to move to SOPS "once the age key is set up" | It uses `secrets.sops.yaml` like every other app, and says the database password only exists after the database's first start |
| The DevOps lab page gave the practice k3s as `v1.36.5+k3s1` (it is the platform's `v1.36.7+k3s1`), wrote `devdevk3s1`, said two VMs (three) and pointed the console UI at `k3s1:6443` | Corrected |
| The bootstrap guide's step 1 jumped from "step 3" to "step 8 below"; it reserved no address for the log collector (.31) and never ran `macos.sh` | Renumbered; .31, the lab gateway (.10) and the Mac mini (.50) are listed; `macos.sh` is in step 9 |
| The lab gateway forwards DNS to the router (`uplink.dns: 10.10.30.1`), so lab guests can't resolve `lab.local` names; no page said so | Documented in [Labs](Labs.md) and added to open item 4 |
| The settings page listed four of the Brewfile's packages and half of `.gitignore` | Complete, with the credentials Ansible writes under `~/.config/proxmox-cluster/` and the labs' versions |
| The CISSP projects told you to commit risk registers and access reviews of this lab to this repository, which is now public | They go in the notes folder (`~/Notes`), which is never pushed |
| Three pages covered subscriptions and the TV (`Not-managed-as-code.md`, `subscriptions.md`, `tv-youtube-ads.md`) | One page: [Not managed as code](Not-managed-as-code.md) |
| Comments pointed at things that don't exist: `make tools`, `ansible/roles/k3s/`, `k3s_version`; the Keycloak kustomization had no commented `secrets.sops.yaml` line like the other two | Corrected (comments only; no behaviour changed) |
| "No Proxmox HA" was two sentences, and one argument was weak (two etcd members on one node is no worse than a missing member) | [Architecture](Architecture.md#proxmox-ha-why-it-is-off) has the full reasoning: storage, fencing with one NIC and one switch, capacity, stale etcd replicas; what a node failure does today; and when to revisit |
| The two headline diagrams were plain Mermaid | Drawn as SVG with the services' logos (`docs/img/`); the other diagrams share one colour scheme |

### Checked against upstream (no change needed)

- Loki repo URL `https://grafana-community.github.io/helm-charts` serves chart 22.0.1.
- `dns.hosts` is a real Pi-hole FTL setting, so `FTLCONF_dns_hosts` follows the `FTLCONF_<section>_<key>` rule.
- Image tags exist: `pihole/pihole:2026.11.0`, `louislam/uptime-kuma:2.5.13`, `prometheus-pve-exporter:3.12.0`, and the PAMv2 digest.
- The k3s SHA-256 matches the release's `sha256sum-amd64.txt`. The action SHAs match their tags.

## Open

Needs you:
1. **Hardware facts:** the NIC name on each node (`host_vars/<node>.yml`).
2. **Age key:** generate it, put the public key in `.sops.yaml`, create the `sops-age` secret in `flux-system`. Keep a copy of the private key outside the lab: without it no encrypted file can be read again.
3. **Secrets:** create and encrypt `ansible/group_vars/k3s_servers/secrets.sops.yaml`, `ansible/group_vars/proxmox/secrets.sops.yaml`, `monitoring/secrets.sops.yaml`, `apps/pam-v2/secrets.sops.yaml` and `apps/keycloak/secrets.sops.yaml`, then list the gitops ones in their kustomizations. The Keycloak client secrets go in the Keycloak file and again in `grafana-oauth` and the Proxmox file.
4. **Pi-hole:** choose `PIHOLE_IP`, fill in the NAS `.env`, then set `dns_servers` in `tofu/terraform.tfvars` and `uplink.dns` in `config/labs.yml` (until then the lab gateway forwards to the router, and lab guests can't resolve `lab.local`).
5. **UPS:** losing two Proxmox nodes loses quorum.
6. **Telegram bot:** create the bot and put its token and chat ID in the monitoring secrets. See [Applications: Alerts](Applications.md#alerts).
7. **Second brain backup:** the NAS share isn't set up (`backup.destination` is empty), and the notes are in no git remote, so they exist only on the Mac mini's disk. Follow the brain's [backup guide](../brain/_brain/docs/backup.md), steps 0 to 4, then an offsite copy (step 6).
8. **Second brain service and Obsidian:** `./brain service install` in `~/Notes` (nothing sorts the inbox or makes backups until then), install Obsidian, and write the Claude Code deny rules for `99-Private/` ([setup checklist](../brain/_brain/docs/setup.md#checklist)).
9. **GitHub settings for a public repository:** enable private vulnerability reporting (the route `SECURITY.md` names), secret scanning with push protection, and branch protection on `main` that requires the `validate` checks.

Needs a live cluster:
10. **Flux not bootstrapped.** Nothing has reconciled yet; the order is now designed to work, but it's untested.
11. **PVE exporter:** the config path, port 9221 and the ServiceMonitor `params` match the exporter's defaults; confirm the scrape works.
12. **PAMv2 database:** `sslmode=require`; upstream recommends `verify-full`, which needs the CNPG CA mounted (a chart change in PAMv2).
13. **Alerts:** the rules pass unit tests, but confirm the metric labels on the live cluster (Prometheus → Alerts), especially `gotk_resource_info` and the etcd scrape.
14. **OpenTofu role privileges:** `TofuProvisioner` is a trimmed version of the bpg provider's list. Confirm `tofu apply` needs nothing more (a missing privilege shows as a 403).
15. **Keycloak:** the realm import with placeholders, the operator's ServiceMonitor, and the Grafana and Proxmox sign-ins need a first run (see [Keycloak lab](Keycloak-lab.md)).
16. **Labs:** add the router's static route (`10.20.20.0/24` via `10.10.30.10`), trunk VLANs 120 and 130, and give the `local` storage the `import` content type ([Labs](Labs.md)). None of the lab playbooks has run on this cluster yet.

Not built:
17. **Backups of the cluster:** Proxmox Backup Server, CloudNativePG backup target, and the Pi-hole data. (The second brain has its own backup, item 7.)
18. **OpenTofu state is local** and git-ignored: it holds secrets, and this repository is public. A remote backend is needed before a second person or machine applies (both stacks: `tofu/` and `tofu/labs/`).
19. **Wallix** is deferred. See [Deferred: Wallix](Deferred-Wallix.md).

Found in the fifth pass:

20. **Proxmox exporter identity** (needs you, then code): the user `monitoring@pve` and its token `exporter` with PVEAuditor on `/` are created by hand ([Bootstrap and deploy](Bootstrap-and-deploy.md), step 1.8). `proxmox_access` could create them the way it creates the OpenTofu token.
21. **No metrics from the Mac mini or the NAS** (not built): Prometheus scrapes the cluster and the Proxmox hosts only. The second brain's own health is `./brain status`, on the Mac.
22. **No heartbeat from outside the cluster** (not built): `Watchdog` is routed to nothing, and Prometheus, Alertmanager and Uptime Kuma all run in k3s. If the cluster, the VM that holds Prometheus's volume, or the internet link is down, Telegram just stays quiet. Send `Watchdog` to a dead man's switch outside the lab, or run one check from the NAS or the Mac mini.
23. **Pins nobody watches** (not built): Dependabot covers the Actions, the OpenTofu provider, the console UI and the Pi-hole image. Helm charts, container images in `gitops/`, the Keycloak operator, k3s, the CI tools, the Ansible collection and the DevOps lab's pins (Forgejo, runner, image digests, kubectl) are checked by hand ([Versions](Versions.md)).
24. **DevOps lab** (not built): no backup of the forge's repositories, no alert rules in its Prometheus, and its pods' logs stay on the nodes ([DevOps lab](DevOps-lab.md#not-yet)).
25. **A node failure can take monitoring with it** (accepted for now): Prometheus, Loki, Grafana and Uptime Kuma have one replica on node-local storage. Proxmox HA is not the fix ([Architecture](Architecture.md#proxmox-ha-why-it-is-off)); item 22 is the first step.
