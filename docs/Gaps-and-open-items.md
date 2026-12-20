# Gaps and open items

Status after the December 2026 audits. **Fixed** means the repo now handles it. **Open** means it needs your input, a live cluster, or work that isn't built yet. The open items keep their numbers, because other pages refer to them. The second brain has its own list: [brain gaps](../brain/_brain/docs/gaps.md). What to do next, in order, is in the [Roadmap](Roadmap.md).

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

### Code audit (December 2026, sixth pass)

The code was read against itself and its docs, area by area: platform, GitOps, labs, Mac mini and second brain, CI. Every check CI runs that needs no download was run again by hand: `tofu fmt`, shellcheck, yamllint, ansible-lint, the syntax checks, `kubectl kustomize`, and the brain's tests. A link check covered every Markdown file. All passed, so the bugs below are ones that lint and syntax checks can't see. What it found and didn't fix is open items 26 to 59; item 26 was fixed next (below).

| Gap | What changed |
|---|---|
| `make devops` could not finish. When Lab's `k3s` role became `devops_k3s`, three names were missed: the agent config still read `k3s_node_token`, and the forge read group `k3s_server` and fact `k3s_ci_kubeconfig`. None exists, so the agent play failed, Forgejo never installed, and the deploy kubeconfig never reached the forge. The render and API checks under [DevOps lab: Tested so far](DevOps-lab.md#tested-so-far) were run before the rename | The names are `devops_k3s_node_token`, `devops_k3s_server` and `devops_k3s_ci_kubeconfig`. Rendered against the real inventory, the agent config carries the server's address and token, and the forge's condition finds the kubeconfig. The old template fails the same check |
| The Brewfile tapped `homebrew/bundle`. That tap is deprecated, so Homebrew refuses it, `brew bundle` exits 1, and `bootstrap.sh` stopped before the Ollama agent, the models and the notes folder | Removed: `brew bundle` is part of Homebrew |
| `mac-mini/bootstrap.sh` was committed without the executable bit, so `./mac-mini/bootstrap.sh`, as every page writes it, failed with "permission denied" | Mode 755 |
| The VRRP firewall script listed the peers in an order that changed from run to run (`difference` goes through a set), so Ansible rewrote the script and restarted `vrrp-firewall` on runs that changed nothing | The peers are sorted; the script now renders the same under every hash seed |

### The second brain's private folder (December 2026, after the sixth pass)

Open item 26. Each fix has a test that fails on the old engine.

| Gap | What changed |
|---|---|
| With encryption on, backups still copied older unencrypted archives to the NAS, and the guide's first copy (step 2.4) came before the encryption decision (step 3) | No unencrypted archive is copied while `encrypt` is on, and the next backup makes an encrypted one. `doctor` and `status` count the unencrypted ones left for you to delete. Step 2.4 sends you to step 3 first |
| `./brain doctor`, which cloud agents run, listed `99-Private/` paths and the link targets inside private notes | Problems there are counted, not named. `doctor --private` names them, and hard rule 2 forbids agents that flag |
| A notes folder with its own `.gitignore` could commit `99-Private/` and the index | Sync never commits a file in `99-Private/` or `.brain/`, whatever the `.gitignore` says, and never prints a private name. `make brain-vault` adds missing rules and says how to untrack files git already holds |
| `./brain sync` never said what it held back in a notes folder without a remote | It prints that right after the commit |

### Capacity check (December 2026, after the sixth pass)

Every VM, container, volume and pod request in the repo, checked against the hardware in [Architecture](Architecture.md#hardware). Vendor and retailer listings agree on the hardware: 4 cores and 4 threads per node, 16 GB in one SO-DIMM slot (the S12 Pro's maximum), a 500 GB SSD. Pod memory use is not measured until the cluster runs (open item 46).

| Gap | What changed |
|---|---|
| The disk plan's free space (about 230 GB) mixed units: Proxmox and OpenTofu size disks in GiB, and the 500 GB disk is about 466 GiB | The plan uses GiB: a thin pool of about 345 GiB, about 195 GiB free after the k3s VM |
| The worst case for one k3s VM counted one Postgres cluster and no PAMv2 volume (open item 47) | Four Postgres instances and PAMv2's 5 GiB: 112 GiB of volumes, about 132 GiB with the OS, of 150 GiB |
| The memory budget in [Labs](Labs.md#memory-budget) | Matches the code (`tofu/variables.tf`, `config/labs.yml`, `tofu/labs/gateway.tf`); no change |

### Audit, seventh pass (December 2026)

Five reviewers read the code by area, and each finding was checked against the code before it was fixed. Nothing could be run against hardware: items marked *likely* depend on upstream behaviour.

| Gap | What changed |
|---|---|
| A `tofu apply` in `tofu/` while the PAM lab ran would start k3s-3 next to it (the k3s VMs managed `started`) | The k3s VMs ignore `started`; `on_boot` still starts them at boot |
| `make lab LAB=pam`, a guest start in the console UI, or `make lab LAB=k3s` could skip the k3s-3 swap or stop every k3s server; `lab-ctl` took any tag | `lab-ctl` takes only the labs in `config/labs.yml` and `infra`; `pam` and `k3s-3` only through `make pam`. While the PAM lab runs, no other lab or guest starts (lab-ctl and the console UI). Tested |
| `make pam CMD=start` set off critical alerts for the whole session | It silences k3s-3's VM, node, etcd-member and target alerts for 24 hours through amtool in the Alertmanager pod; `stop` expires them |
| The domain controller booted last and stopped first | VMID 300: lab-ctl starts in VMID order |
| The Windows ISO could never be detached | `installed = true` in `pam_lab_media` drops the CD drive. Tested |
| Tailscale didn't route the PAM lab | `10.10.40.0/24` is in `tailscale_platform_routes` |
| Setup had no PAM step, didn't reserve .41–.45, and left `KUBECONFIG` on the DevOps lab | Added; `make pam` names `KUBECONFIG` when the platform nodes aren't found |
| PAM docs: a blocked drain said nothing was stopped; Kali "fits on any node"; pve01's vCPU count; the `import` content type; this list's console-UI question | Corrected |
| Forgejo tasks run as `git` would fail without the `acl` package (*likely*) | `pipelining = True` in `ansible.cfg` |
| labgw lost IP forwarding at every restart: an unprivileged container skips `sysctl.d` (*likely*) | A drop-in sets it each time nftables starts |
| A changed `k3s_server_token` would break each server at its next restart | The role refuses to change an existing token; [Secrets](Secrets.md#rotating-the-platform-secrets) gives the rotation |
| Tailscale's re-login omitted the advertised routes, so `tailscale up` refused (*likely*) | `--advertise-routes` passed to `tailscale up` |
| The Forgejo admin password was lost if its copy failed | The folder is created first; a warning says how to set a new password when the file is missing |
| Changing the VRRP password left two holders of the API address | Documented: [Secrets](Secrets.md#rotating-the-platform-secrets) |
| IPv6 forwarding dropped the subnet router's IPv6 route; a changed Keycloak client secret never reached Proxmox | `accept_ra = 2` on `vmbr0`; the realm's secret is set at each run |
| The blackbox probes ran every 5 minutes, the same as Prometheus's lookback, so their alerts could reset (*likely*) | Every minute, as the unit tests assume |
| The lab CA would renew itself with a new key, unnoticed | `rotationPolicy: Never`, and `LabCAExpiringSoon` (120 days) says when to reinstall it on clients. Tested |
| The DevOps CI deploy never pruned | `--prune` on its label, ConfigMaps, Services and Deployments only (never the volume) |
| A failing backup was never flagged while no destination was set | `backup_problems` alerts after two intervals without a completed run. Tested |
| yamllint skipped `.yml` under `gitops/` and `labs/`; `ProxmoxStorageUnavailable` had no test; the brain's CI missed `models.txt` and this file | All covered; a test ties `mac-mini/models.txt` to `config.json` |
| kustomize (the runner's kubectl) and yq came unpinned from the runner image | Pinned and SHA-256 checked (kustomize v5.8.3, yq v4.55.1). Compose prints its version |
| Docs: host keys before `site.yml` and `make devops`; README's PAM v2 placeholder; "vnet tags 10–40"; the old `wallix` resource in Infrastructure | Corrected |

### Audit, eighth pass (December 2026)

Three reviewers read the platform code, GitOps and CI, and the docs against the code; each finding was checked in the files before it was fixed. The offline checks all pass. No open item had been fixed in the meantime. What couldn't be settled offline is open items 67 to 69.

| Gap | What changed |
|---|---|
| CI's kubeconform `-strict` read every file under `gitops/`, so the first encrypted `secrets.sops.yaml` (its top-level `sops:` key) would fail the `manifests` job on every push | SOPS files are skipped there (their `secrets.example.yaml` twins are checked), and a new step fails any `*.sops.yaml` without a `sops:` block: open item 56 |
| The k3s secrets template's `keepalived_auth_pass: REPLACE1` is exactly 8 characters, so the keepalived check let a password printed in this public repository through | The template says `CHANGE_ME`, and the check refuses `REPLACE1` too |
| `make pam CMD=start` added its silences before the drain. Alertmanager keeps them in its pod only (one replica, no volume), so evicting it from k3s-3 dropped them | Silences come after the drain, once the Alertmanager pod is Ready; the script and [PAM lab](PAM-lab.md) say what a restart during the lab does |
| The silences stopped at the first one that failed, and the `instance` regex used an unquoted `\.` that amtool's UTF-8 matcher mode may not parse; `TargetDown` and `etcdMembersDown` were silenced cluster-wide without saying so | Each silence is tried; values are quoted and the regex uses `[.]`; the cluster-wide two are documented |
| `make lab LAB=pam CMD=snapshot`, which [PAM lab](PAM-lab.md) gives, was refused, and `make pam` has no snapshot command | lab-ctl refuses only `start` and `stop` for `pam` (and everything for `k3s-3`); a rollback starts nothing |
| The k3s token check's `no_log` also hid its `fail_msg`, so a changed token showed only "output hidden" | `no_log` removed from the assert (it prints the expression, not the values); the token read keeps it |
| `LabCAExpiringSoon` fires at 120 days, but the CA renews itself only at 30, so it repeated for about 90 days with nothing to do | The alert and [Applications](Applications.md#alerts) say to renew it by hand (`cmctl renew`, or a temporary `renewBefore`), which clears it |
| Setup wrote `uplink.dns` as one address; the dnsmasq template and `gateway.tf` take a list | `uplink.dns: [<PIHOLE_IP>]`, in Setup and Bootstrap |
| Setup's VLAN 40 row fell out of the address table (no indent); part 9 re-ran the Proxmox realm "now that its secret exists" though parts 6 and 8 had added it; the Pi-hole check used its address, which its certificate doesn't hold | Fixed; the check verifies the chain and opens the name |
| Bootstrap reserved no VLAN 40 addresses and ran `site.yml` without accepting the VMs' host keys | Both copied from Setup |
| Settings gave the PAM VMIDs as 301–305 (they are 300–304) and the blackbox probes as every 5 minutes (every minute since the seventh pass) | Corrected |
| Architecture: the PAM swap silenced before stopping the labs, labgw sat under "on demand", and every app's certificate came "through Ingress annotations" (Keycloak's is a `Certificate`) | Corrected; `tofu/main.tf`'s comment no longer says `make lab LAB=pam` works for everything |

### First-deploy items (December 2026, after the eighth pass)

Open items 28, 29, 30, 35 and 38, fixed before the hardware arrives. None could be run against a cluster.

| Gap | What changed |
|---|---|
| The Keycloak first-admin Secret had the operator's own default name, `keycloak-initial-admin`, so the operator might create it first as `basic-auth`, which Flux can't change (28) | Renamed `keycloak-bootstrap-admin` in the template, the `Keycloak` resource and the docs |
| A first install with the secrets missing left Grafana's and PAMv2's releases failed for good, and step 6 said nothing would apply (29) | `install.remediation.retries: -1` on kube-prometheus-stack and PAMv2, so they install once the secrets arrive; step 6 says what happens meanwhile |
| The PVE exporter ran with a read-only root filesystem and nowhere for gunicorn's temp files (30) | An in-memory `emptyDir` at `/tmp` |
| `proxmox_base` trusted `lan_nic` and reloaded networking on all three nodes at once (35) | It refuses a name the host doesn't have, runs one node at a time, and checks the node still answers after the reload |
| The templates shipped `pve_insecure = false` and `verify_ssl: true`, which fail until the nodes have lab-CA certificates (38) | They ship `true` and `false`, with a comment saying when to flip them (Setup part 8) |

### More open items (December 2026, after the eighth pass)

Open items 27, 31, 32, 41, 42 and 43. Items marked *likely* depend on upstream behaviour that couldn't be run offline.

| Gap | What changed |
|---|---|
| The realm import's `clientScopes` list held only `groups`, so Keycloak would create none of its built-in scopes and sign-ins would fail (27) | No `clientScopes` list: the `groups` mapper sits on each client, which keep the realm's default scopes |
| `FluxResourceSuspended` was `info`, which the chart's `InfoInhibitor` mutes (31) | `warning`, with a unit test that it fires after a day |
| cert-manager's metrics arrived with `namespace="cert-manager"` and the certificate's own as `exported_namespace`, so the alerts named the wrong namespace (32, *likely*) | `honorLabels: true` on cert-manager's ServiceMonitor; the rules and tests keep `namespace` |
| `k3s.lab.local`, the Pi-hole's name for the API address, wasn't in the API certificate (41) | `--tls-san {{ k3s_api_name }}` (`k3s.lab.local`, in the inventory) |
| `site.yml --check` failed at the second play: the `pveum … list` commands were skipped and `from_json` got nothing (42) | The lists run in check mode (`check_mode: false`, read-only); the token list waits for a user that exists |
| `--diff` printed the VRRP password and the DevOps join token; the Tailscale auth key was on the command line (43) | `diff: false` on both templates; the key goes through a root-only file on `/run` (`--auth-key=file:`, *likely*), removed afterwards |

### Quick items (December 2026, after the eighth pass)

Open items 36, 37, 39, 40, 49 and 50.

| Gap | What changed |
|---|---|
| The Proxmox nodes kept the installer's DNS, so their Keycloak realm couldn't resolve `keycloak.lab.local` (36) | `pve_dns_servers` in `group_vars/proxmox/main.yml`; `proxmox_base` sets each node's DNS through the Proxmox API when it differs |
| A machine without the OpenTofu token file had no way forward (37) | `make access` says, when the token exists and the file doesn't, how to copy it or re-create the token; [Secrets](Secrets.md#rotating-the-platform-secrets) has the steps |
| Bootstrap's step 1 never put your SSH key on root of the nodes (39) | It does (`ssh-copy-id`), as Setup already did |
| A cloud-init change after the first apply could reboot all three k3s servers together (40, *likely*) | `reboot_after_update = false` on the k3s VMs; the comment says to reboot them one at a time |
| `make unpack OVA=~/…` passed a literal `~` in zsh and printed only the usage text (49) | The script expands a leading `~/` and names a missing file |
| The labs stack's `proxmox_insecure` defaulted to `true`, which beat `PROXMOX_VE_INSECURE` (50) | It defaults to unset, so the provider reads the variable (the Makefile still exports `true` until part 8) |

### Medium items (December 2026, after the eighth pass)

Open items 34, 45, 46 and 55. Nothing here could be run against a cluster; the sizes are first guesses until memory use is measured.

| Gap | What changed |
|---|---|
| keepalived's `/ping` check passed before the API server was ready, so a restarted k3s-1 took the VIP back early (34, *likely*) | The check asks `/readyz` with k3s's admin client certificate |
| The syslog listener takes logs from the labs, and a flood could fill the disk etcd shares (45) | Loki caps the intake (1 MB/s, 512 KB/s per stream); `SECURITY.md` lists the listener as an accepted risk |
| Prometheus, Grafana, Alertmanager, Loki, Alloy and the four Postgres instances had no memory requests (46) | Requests, no limits: Prometheus 1 GiB, Loki 512 MiB, Grafana and each Postgres 256 MiB, Alloy 192 MiB, Alertmanager 64 MiB. Compare with real use after the first week |
| gitleaks scanned only the final files (55) | It also scans each new commit (the pull request's or the push's; the whole history when there's no base), on a full checkout |

### Code batch (December 2026, after the eighth pass)

Open items 20, 33, 44, 51, 52, 53, 54 and 66.

| Gap | What changed |
|---|---|
| The Proxmox exporter's user and token were made by hand (20) | `proxmox_access` creates `monitoring@pve` and its token `exporter` with PVEAuditor on `/` for both, and writes the secret once to `~/.config/proxmox-cluster/pve-exporter-token` for the monitoring secrets |
| A rebuilt k3s-1 would start a new one-member cluster (33) | The first server is `k3s_server_init_host`; [Kubernetes and GitOps](Kubernetes-and-GitOps.md#replacing-a-k3s-server) gives the replacement steps (`-e k3s_server_init_host=k3s-2 --limit k3s-1`) |
| `each_vm_clones_the_template_on_its_own_node` compared two values taken from the same variable (44) | It checks fixed expectations: k3s-1/pve01/9001, k3s-2/pve02/9002, k3s-3/pve03/9003 |
| Lab items (51): an OVA whose manifest left a disk out passed; vnet tag 1 was allowed; the console UI ran any `make` target on Enter; comments said lab-ctl finds guests by pool | The manifest must cover every file; tag 1 is refused; targets that change something ask for a second yes (tested); comments say tags |
| After a power cut the Mac mini runs nothing until someone logs in (52) | Documented in [Mac mini and second brain](Mac-mini-and-second-brain.md) |
| Mac mini items (53): `pam_reattach` missing from the Brewfile; pages promised automatic security updates; SC2337 in `bootstrap.sh` | `pam-reattach` in the Brewfile; the pages say what installs by itself; the `grep -q` pipe is gone |
| Pi-hole advice both said "only DNS server" and "keep a fallback"; upstreams were the image's defaults (54) | No fallback, and what to do when the NAS is down; `FTLCONF_dns_upstreams` from `PIHOLE_UPSTREAMS` (Quad9 by default) |
| A stopped Tailscale node asked for a new auth key (66) | `tailscale up` with no key brings it back |

### Phase 1 answers (December 2026, after the eighth pass)

Open items 4 (in part), 9, 58 (in part), 59 and 68.

| Item | What changed |
|---|---|
| The Pi-hole's address (4) | `PIHOLE_IP` is `192.168.1.211`: in `pve_dns_servers`, `uplink.dns` in `config/labs.yml`, and `dns_servers` in `terraform.tfvars.example`. The NAS `.env` and the router's DHCP DNS are still to do |
| GitHub settings (9, 58) | Private vulnerability reporting, secret scanning with push protection and Dependabot security updates were already on; branch protection on `main` now requires `tofu`, `ansible`, `manifests`, `helm`, `checks` and `tui`, with administrators allowed to bypass it for `flux bootstrap` |
| PAMv2 four releases behind (59) | Moved to v0.4.0: the Git tag and the image digest `sha256:224911e6…6589c3`, from the release notes and checked against ghcr.io. The chart differs from v0.1.1 only in its version. v0.4.1 and v0.4.2 are out and not taken |
| The PAMv2 chart's NetworkPolicy (68) | Read at v0.4.0, no change needed: it selects only the PAMv2 pod and admits any source on port 8080, where the ServiceMonitor scrapes `/metrics`; it doesn't select the CloudNativePG pods, so the operator reaches them |

### k3s VMs from the cloud image, and the manual steps (December 2026, after the eighth pass)

Open items 70 to 73, found and fixed together.

| Gap | Fix |
|---|---|
| The k3s VMs cloned hand-made templates (9001–9003) that no page said how to build, and Debian's genericcloud image has no `qemu-guest-agent`. With `agent { enabled = true }`, the first `tofu apply` would wait for an agent that wasn't there, then fail (70) | `tofu/main.tf` downloads the pinned Debian 13 cloud image to each node (`proxmox_download_file.k3s_image`, sha512 checked, under a `k3s-` name of its own so `tofu/labs` never manages the same file) and imports it as each VM's disk. A cloud-init vendor-data snippet per node installs and starts the guest agent. A newer `k3s_image` only affects VMs created afterwards (`ignore_changes` on `import_from`), so it never replaces a running server. `template_vmids` and its precondition are gone; the tests check each VM, image and snippet sits on its own node |
| The k3s VMs were the only Debian 12 machines: the nodes, the lab VMs, labgw and the Tailscale role are on Debian 13 (71) | Debian 13, the same build as the lab VMs (`k3s_image` in `tofu/variables.tf`, `debian_cloud_image` in `tofu/labs/variables.tf`: change both together) |
| The `import` content type on `local` was a manual `pvesm set` in Setup part 12, and the vendor data needs `snippets` too (72) | `proxmox_access` (`make access`, Setup part 4) adds `import` and `snippets` to `local`, keeping the types it has |
| No page said VLAN 10 must be untagged on the nodes' switch ports, though each node's address sits untagged on `vmbr0`; with it tagged, a node can't be reached after install. And the manual steps were spread over Setup, DNS, the brain's backup guide and others (73) | Architecture and Setup part 1 say so. [Manual setup](Manual-setup.md) lists everything the code can't do, in build order, with how to do each |

### Checked against upstream (no change needed)

- Loki repo URL `https://grafana-community.github.io/helm-charts` serves chart 22.0.1.
- `dns.hosts` is a real Pi-hole FTL setting, so `FTLCONF_dns_hosts` follows the `FTLCONF_<section>_<key>` rule.
- Image tags exist: `pihole/pihole:2026.11.0`, `louislam/uptime-kuma:2.5.13`, `prometheus-pve-exporter:3.12.0`, and the PAMv2 digest.
- The k3s SHA-256 matches the release's `sha256sum-amd64.txt`. The action SHAs match their tags.

## Open

Needs you:
1. **NIC names** (decided: the `nic0` convention, December 2026). Proxmox VE 9 pins interface names to `nic0`, `nic1`, …; `lan_nic: nic0` is set for every node. Still to do: turn on the installer's pinning (or run `pve-network-interface-pinning generate` and reboot) and check the cabled port is `nic0` on each node, pve03 too; override in `host_vars/<node>.yml` only if it isn't.
2. **Age key:** on the Mac mini (the control node, for now the only machine with the key), generate it, put the public key in `.sops.yaml`, create the `sops-age` secret in `flux-system`. Keep a copy of the private key outside the lab: without it no encrypted file can be read again.
3. **Secrets:** create and encrypt `ansible/group_vars/k3s_servers/secrets.sops.yaml`, `ansible/group_vars/proxmox/secrets.sops.yaml`, `monitoring/secrets.sops.yaml`, `apps/pam-v2/secrets.sops.yaml` and `apps/keycloak/secrets.sops.yaml`, then list the gitops ones in their kustomizations. The Keycloak client secrets go in the Keycloak file and again in `grafana-oauth` and the Proxmox file.
4. **Pi-hole:** `PIHOLE_IP` is `192.168.1.211` and is set in the repo. Check it is outside the router's DHCP range, fill in the NAS `.env`, start the Pi-hole before the Proxmox play (the nodes use it for DNS), and give it out as the router's DHCP DNS server.
5. **UPS** (decided: none, December 2026). A power cut stops everything at once; [Architecture: Power cuts](Architecture.md#power-cuts) has what comes back by itself and what to check. Still to do: the BIOS power-on setting on each node and the NAS's restart setting.
6. **Telegram bot:** create the bot and put its token and chat ID in the monitoring secrets. See [Applications: Alerts](Applications.md#alerts).
7. **Second brain backup:** the NAS share isn't set up (`backup.destination` is empty), and the notes are in no git remote, so they exist only on the Mac mini's disk. Follow the brain's [backup guide](../brain/_brain/docs/backup.md), steps 0 to 4, then an offsite copy (step 6).
8. **Second brain service and Obsidian:** `./brain service install` in `~/Notes` (nothing sorts the inbox or makes backups until then), install Obsidian, and write the Claude Code deny rules for `99-Private/` ([setup checklist](../brain/_brain/docs/setup.md#checklist)).
9. **GitHub settings for a public repository.** Done after the eighth pass (above).

Needs a live cluster:
10. **Flux not bootstrapped.** Nothing has reconciled yet; the order is now designed to work, but it's untested.
11. **PVE exporter:** the config path, port 9221 and the ServiceMonitor `params` match the exporter's defaults; confirm the scrape works.
12. **PAMv2 database:** `sslmode=require`; upstream recommends `verify-full`, which needs the CNPG CA mounted (a chart change in PAMv2).
13. **Alerts:** the rules pass unit tests, but confirm the metric labels on the live cluster (Prometheus → Alerts), especially `gotk_resource_info` and the etcd scrape.
14. **OpenTofu role privileges:** `TofuProvisioner` is a trimmed version of the bpg provider's list. Confirm `tofu apply` needs nothing more (a missing privilege shows as a 403).
15. **Keycloak:** the realm import with placeholders, the operator's ServiceMonitor, and the Grafana and Proxmox sign-ins need a first run (see [Keycloak lab](Keycloak-lab.md)).
16. **Labs:** add the router's static route (`10.20.20.0/24` via `10.10.30.10`), trunk VLANs 120 and 130, and (`make access` gives `local` the `import` content type; [Labs](Labs.md)). None of the lab playbooks has run on this cluster yet.

Not built:
17. **Backups of the cluster:** Proxmox Backup Server, CloudNativePG backup target, and the Pi-hole data. (The second brain has its own backup, item 7.)
18. **OpenTofu state is local** and git-ignored: it holds secrets, and this repository is public. A remote backend is needed before a second person or machine applies (both stacks: `tofu/` and `tofu/labs/`).
19. **PAM lab:** built in code but off until the WALLIX media, the Windows ISO and the trial licence are ready. See [PAM lab](PAM-lab.md).

Found in the fifth pass:

20. **Proxmox exporter identity.** Fixed after the eighth pass (above).
21. **No metrics from the Mac mini or the NAS** (not built): Prometheus scrapes the cluster and the Proxmox hosts only. The second brain's own health is `./brain status`, on the Mac.
22. **No heartbeat from outside the cluster** (not built): `Watchdog` is routed to nothing, and Prometheus, Alertmanager and Uptime Kuma all run in k3s. If the cluster, the VM that holds Prometheus's volume, or the internet link is down, Telegram just stays quiet. Send `Watchdog` to a dead man's switch outside the lab, or run one check from the NAS or the Mac mini.
23. **Pins nobody watches** (not built): Dependabot covers the Actions, the OpenTofu provider, the console UI and the Pi-hole image. Helm charts, container images in `gitops/`, the Keycloak operator, k3s, the CI tools, the Ansible collection and the DevOps lab's pins (Forgejo, runner, image digests, kubectl) are checked by hand ([Versions](Versions.md)).
24. **DevOps lab** (not built): no backup of the forge's repositories, no alert rules in its Prometheus, and its pods' logs stay on the nodes ([DevOps lab](DevOps-lab.md#not-yet)).
25. **A node failure can take monitoring with it** (accepted for now): Prometheus, Loki, Grafana and Uptime Kuma have one replica on node-local storage. Proxmox HA is not the fix ([Architecture](Architecture.md#proxmox-ha-why-it-is-off)); item 22 is the first step.

Found in the sixth pass. Items marked "likely" depend on upstream behaviour that couldn't be checked offline; each names the check.

Second brain, before the NAS backup is set up:

26. **Private notes could leave the private folder.** Fixed; see "The second brain's private folder" above and the [brain gaps](../brain/_brain/docs/gaps.md#found-and-fixed), rows 89 to 92. Before the NAS backup, run `make brain-vault` once on the Mac mini: it adds any missing `.gitignore` rule and says whether git already holds private files.

First reconcile:

27. **Keycloak realm scopes.** Fixed after the eighth pass (above).
28. **Keycloak first-admin secret name.** Fixed after the eighth pass (above).
29. **The first install stalls on missing secrets.** Fixed after the eighth pass (above).
30. **The PVE exporter has nowhere to write.** Fixed after the eighth pass (above).

Alerts:

31. **`FluxResourceSuspended` never reaches Telegram.** Fixed after the eighth pass (above).
32. **cert-manager alerts name the wrong namespace.** Fixed after the eighth pass (above).

Platform:

33. **Rebuilding k3s-1 starts a new cluster.** Fixed after the eighth pass (above).
34. **The keepalived check doesn't test the API.** Fixed after the eighth pass (above).
35. **`proxmox_base` trusts `lan_nic`.** Fixed after the eighth pass (above).
36. **The Proxmox nodes don't use the Pi-hole.** Fixed after the eighth pass (above).
37. **A lost OpenTofu token file is a dead end.** Fixed after the eighth pass (above).
38. **The templates ship the final TLS settings.** Fixed after the eighth pass (above).
39. **No step installs your SSH key for root on the nodes.** Fixed after the eighth pass (above).
40. **Changing cloud-init later may reboot every k3s VM at once.** Fixed after the eighth pass (above).
41. **`k3s.lab.local` isn't in the API certificate.** Fixed after the eighth pass (above).
42. **`site.yml --check` stops at the second play.** Fixed after the eighth pass (above).
43. **Secrets in `--diff` and in the process list.** Fixed after the eighth pass (above); the OIDC client key still shows in the node's process list while `pveum` runs, as pveum takes no key file.
44. **One OpenTofu test can't fail.** Fixed after the eighth pass (above).

Logs and capacity:

45. **The syslog listener takes logs from anyone the gateway lets through.** Fixed after the eighth pass (above).
46. **The big pods have no memory requests.** Fixed after the eighth pass (above).
47. **The disk plan undercounted the volumes.** Fixed; see "Capacity check" above.

Labs:

48. **One-way routing from VLAN 30** (likely). labgw's uplink and the Mac mini both sit on VLAN 30. The Mac's traffic to the DevOps lab goes through the router, but replies come straight back from labgw, and a router with a stateful firewall drops such connections. Add a route on the Mac, or move labgw's uplink to a VLAN with no clients.
49. **`make unpack OVA=~/…` fails in zsh.** Fixed after the eighth pass (above).
50. **The labs' TLS switch is probably ignored.** Fixed after the eighth pass (above).
51. **Smaller lab items.** Fixed after the eighth pass (above).

Mac mini:

52. **After a power cut nothing runs until someone logs in.** Fixed after the eighth pass (above).
53. **Smaller Mac mini items.** Fixed after the eighth pass (above).
54. **Conflicting Pi-hole advice.** Fixed after the eighth pass (above).

CI, GitHub and versions:

55. **gitleaks scans only the final files.** Fixed after the eighth pass (above).
56. **Nothing checks that `*.sops.yaml` files are encrypted.** Fixed in the eighth pass (above).
57. **Unpinned and missing checks** (CI). shellcheck and the Compose plugin still come from the runner image (kustomize and yq are pinned since the seventh pass), and a newer shellcheck may flag code the runner's doesn't (0.12's SC2337 in `bootstrap.sh` is fixed); shellcheck publishes no checksums, so pinning it means hashing a release yourself. Nothing checks the links in `docs/`; they all pass today.
58. **Dependabot** (needs you). Security updates are on. The OpenTofu provider has had no update PR, although 0.126.0 came out on 13 December. Check Dependabot's log on GitHub (Insights, Dependency graph, Dependabot): it may not read OpenTofu lock files.
59. **PAMv2 is four releases behind.** Fixed after the eighth pass (above): v0.4.0.

Capacity (found by the capacity check):

60. **The PAM lab runs in place of k3s-3** (trade-off, first run). Four 4 GB appliances fit only with k3s-3's 6 GB free, so `make pam CMD=start` drains and stops it. etcd keeps quorum on two servers but loses its spare, and pods whose local-path volume is on k3s-3 wait. On the first run, check whether a CloudNativePG primary's PodDisruptionBudget blocks the drain (the other labs are already stopped then, and k3s-3 stays cordoned), and which alerts still reach Telegram beyond the ones the script silences (Pending pods, for one).
61. **The Wallix sizes are from old guides** (needs you). The Bastion 12.0.2 [deployment guide](https://marketplace-wallix.s3.amazonaws.com/bastion_12.0.2_en_deployment_guide.pdf) gives no figures: it sends you to the sizing article on the WALLIX support portal (`support.wallix.com/s/article/Wallix-Bastion-sizing`), which needs a login. The 4 GB, 50 GB and 2 CPU used in the layout come from Bastion 10.0's quick start and Access Manager 5.2's release notes; the 4.0 Access Manager guide also asked for 3 network interfaces. Read the sizing article when you get portal access, and check it against [Labs](Labs.md#two-labs-one-at-a-time). What the 12.0.2 guide does settle: KVM is supported with a `qcow2` image (Proxmox is KVM, though not named), HA is database replication over SSH on port 2242 between IPv4 addresses (no extra network card; DRBD is gone), Master/Master takes exactly two Bastions on the same version, and a Bastion must not be a clone of the other: install each from the image.

First deploy checks (found by the seventh pass, not verifiable offline):

62. **Uptime Kuma with every capability dropped** (likely). `gitops/monitoring/uptime-kuma.yaml` runs it as root with `drop: [ALL]`. If the 2.5.13 image still starts through `extra/entrypoint.sh`, its `setpriv --clear-groups` needs `CAP_SETGID`, and the pod crash-loops. Check its logs on the first reconcile; add `SETGID` and `SETUID` if so.
63. **Alertmanager's `chat_id_file`** (check). Confirm the Alertmanager that operator v0.95.2 deploys accepts it in `telegram_configs`; if it rejects the config, nothing is sent. `kubectl -n monitoring logs alertmanager-kube-prometheus-stack-alertmanager-0` shows it.
64. **The Pi-hole's admin UI before part 8** (likely). Its compose file serves HTTPS from `/etc/pihole/tls/pihole.pem` on a read-only mount, which only Setup part 8 fills, so the UI may not answer until then. DNS is unaffected. If it matters, start with port `80` alone and switch later.
65. **Smaller first-run checks**: whether `keepalived -t` fails on the "script_security not enabled" warning (the template validation would then fail); whether Debian 13's `rsyslog.conf` already loads `imjournal` (`log_forward` would load it twice); whether trixie still ships the `vlan` package `proxmox_base` installs (a VLAN-aware bridge doesn't need it).
66. **A stopped Tailscale node asks for a new auth key.** Fixed after the eighth pass (above).

Found in the eighth pass (not verifiable offline, or a design choice):

67. **`.lab.local` is inside `.local`, which multicast DNS reserves** (decided: kept, December 2026). Renaming would mean reissuing every certificate and changing the Keycloak redirects. [DNS (Pi-hole)](DNS-Pi-hole.md#limits) says how to make macOS and Linux clients ask the Pi-hole. Check sign-in from a phone and the Mac mini on the first deploy.
68. **The PAMv2 chart's NetworkPolicy.** Checked after the eighth pass (above): no change needed.
69. **Values keys and tools nobody has run** (check). Whether kube-prometheus-stack 96.2.1 accepts `kubeEtcd.serviceMonitor.authorization: null`, and Loki 22.0.1 `deploymentMode: Monolithic` (CI's Helm render will say); and whether the distroless Alertmanager image ships `amtool`, which `make pam` runs inside it (if not, the script warns and silences nothing).

Found after the eighth pass:

70. **The k3s templates had no recipe and no guest agent.** Fixed (above): the VMs are built from the cloud image.
71. **The k3s VMs ran Debian 12.** Fixed (above): Debian 13. The first-run checks in item 65 now apply to the k3s VMs too.
72. **`local` lacked the `import` and `snippets` content types.** Fixed (above): `make access` adds them.
73. **The untagged VLAN 10, and the manual steps spread over many pages.** Fixed (above): [Manual setup](Manual-setup.md).
