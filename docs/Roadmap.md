# Roadmap

Where the lab stands and what comes next, in order. Each item names its number in [Gaps and open items](Gaps-and-open-items.md#open), which keeps the details; [Setup](Setup.md) is the step-by-step path for the build. Update this page in the same pull request as any change that adds, closes or moves an item.

> **Status (20 December 2026):** designed, and validated only in CI and by reading. Nothing has run on the hardware yet. **Goal: the cluster built on the hardware (Proxmox nodes, k3s, Flux) before 31 December 2026.**

### Where things stand

| | |
|---|---|
| **Done in the repo** | Eight audit passes and the work after them (pull requests #20 to #29, and the k3s VMs built from the Debian 13 cloud image, items 70 to 73): every gap that could be fixed without hardware. No VM templates to make by hand. PAMv2 is on v0.4.0. The GitHub settings are on, branch protection included |
| **Decided** | NIC names: `nic0` on every node (item 1). Pi-hole at `192.168.1.211` (item 4). No UPS (item 5). `.lab.local` kept (item 67). The age key and the secrets are made on the Mac mini (items 2, 3) |
| **Waiting on you** | The Telegram bot, not created yet (6). The Pi-hole's NAS `.env` and the router's DHCP DNS (4). The age key and the five secrets files, on the Mac mini (2, 3). Dependabot's log for the OpenTofu provider (58) |
| **Next step** | The router and switch, with VLAN 10 untagged on the nodes' ports ([Manual setup: B](Manual-setup.md#b-router-and-switch)). Then set up the Mac mini ([Setup part 2](Setup.md#2-mac-mini)), the Pi-hole (part 3) and the Proxmox nodes (part 4): install with interface-name pinning on, set the BIOS to power on after a power cut |
| **Can't be checked yet** | Everything in phase 3: it needs the running cluster |

```mermaid
flowchart LR
  p1["1. Before the build<br/>decisions, accounts, secrets"]:::cHand --> p2["2. Build<br/>Setup parts 1–11"]:::cK8s
  p2 --> p3["3. First-deploy checks<br/>what CI can't see"]:::cMon
  p3 --> p4["4. First weeks<br/>measure, harden"]:::cMon
  p4 --> p5["5. Not built yet<br/>backups, heartbeat, state"]:::cExt
  p3 --> p6["6. Labs<br/>Setup part 12, PAM lab"]:::cLab
  classDef cHand fill:#FFFFFF,stroke:#57606A,color:#1F2328,stroke-dasharray:4 3
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cMon fill:#FFE0D6,stroke:#E6522C,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
```

## 1. Before the build (needs you)

Decisions and accounts that no code can make. Setup [part 1](Setup.md#1-before-you-start) lists them as a checklist; [Manual setup](Manual-setup.md) has every manual step of the build, with how to do each.

| What | Item | Notes |
|---|---|---|
| NIC names | 1 | **Decided: `nic0` on every node**, the names Proxmox VE 9 pins. Turn on pinning in the installer and check `ip -br link` on each node, pve03 too; override in `ansible/host_vars/<node>.yml` only if needed |
| Age key, and its public key in `.sops.yaml` | 2 | **On the Mac mini only, for now** (its Brewfile installs `sops` and `age`). Keep a copy of the private key outside the lab |
| The secrets files, encrypted, on the Mac mini | 3 | Five files; the Keycloak client secrets go in two places each ([Secrets](Secrets.md)) |
| Pi-hole address and the NAS `.env` | 4 | **Address chosen: `192.168.1.211`**, already in `pve_dns_servers`, `uplink.dns` and the tfvars example. Still to do: check it is outside the DHCP range, the NAS `.env`, the router's DHCP DNS |
| UPS | 5 | **Decided: none.** Set each node's BIOS to power on when power returns, and the NAS to restart after a power failure ([Architecture: Power cuts](Architecture.md#power-cuts)) |
| Telegram bot: token and chat ID (not created yet) | 6 | [Applications: Alerts](Applications.md#alerts) |
| GitHub settings: private vulnerability reporting, secret scanning with push protection, branch protection requiring `validate` | 9 | **Done.** Administrators can bypass it, for `flux bootstrap` |
| Dependabot: check whether it reads OpenTofu lock files | 58 | Security updates are on. No provider PR yet for bpg/proxmox 0.126.0: read Dependabot's log |
| PAMv2 version | 59 | **Done: v0.4.0**, pinned by digest. v0.4.2 is out; [Versions](Versions.md) |
| `.lab.local` | 67 | **Decided: kept.** [DNS (Pi-hole)](DNS-Pi-hole.md#limits) has the macOS and Linux client settings |

## 2. Build (Setup parts 1 to 11)

Follow [Setup](Setup.md) in order: the Mac mini, the Pi-hole, the Proxmox nodes (`make access`), the secrets, the k3s VMs and k3s, Flux, the host certificates, Keycloak sign-in, monitoring and alerts, and remote access. [Bootstrap and deploy](Bootstrap-and-deploy.md) is the same platform path with more detail.

Done in code for this phase, so no manual workaround is needed any more:
- The nodes' DNS (`pve_dns_servers`), the exporter's user and token (`make access`), and a warning when the OpenTofu token file is missing on a second machine.
- The bootstrap TLS settings in the templates (`pve_insecure = true`, `verify_ssl: false` until part 8).
- Releases that retry their install until the secrets exist, the Keycloak admin Secret's name, and the realm's built-in scopes.
- `site.yml` runs the Proxmox play one node at a time and checks each node still answers after the network change.
- No VM templates: `tofu apply` downloads the pinned Debian 13 cloud image to each node and installs the guest agent through cloud-init vendor data; `make access` gives `local` the `import` and `snippets` content types (items 70 to 72).

## 3. First-deploy checks (needs the cluster)

What CI can't see. Check each one on the first run; the item says what to look for and what to change.

| Check | Item |
|---|---|
| The first `tofu apply`: the image download to each node, the vendor-data upload over SSH, and the guest agent answering within the provider's wait (the VMs need the internet on first boot) | 70 |
| Flux reconciles every layer (`flux get kustomizations`, `flux get helmreleases -A`) | 10 |
| The Proxmox exporter's scrape works | 11 |
| Alert labels on the live cluster, especially `gotk_resource_info`, the etcd scrape and cert-manager's `namespace` | 13 |
| `tofu apply` needs no privilege beyond `TofuProvisioner` (a 403 says which) | 14 |
| Keycloak: the realm import, the operator's ServiceMonitor, Grafana and Proxmox sign-in, from a phone and the Mac mini too | 15, 67 |
| Uptime Kuma starts with every capability dropped | 62 |
| Alertmanager accepts `chat_id_file` and a test alert reaches Telegram | 63 |
| The Pi-hole's admin UI before its certificate exists | 64 |
| `keepalived -t` and the `script_security` warning; `imjournal` loaded twice; trixie's `vlan` package | 65 |
| Chart values keys nobody has run; `amtool` in the Alertmanager image | 69 |
| Changes marked *likely* in the gaps page: the keepalived `/readyz` check, `--auth-key=file:` for Tailscale, cert-manager's `honorLabels`, the labgw forwarding drop-in | see [Gaps](Gaps-and-open-items.md) |

## 4. First weeks (needs the cluster running)

| What | Item |
|---|---|
| Compare the pods' memory requests (Prometheus 1 GiB, Loki 512 MiB, the others smaller) with real use, and set limits | [Medium items](Gaps-and-open-items.md#medium-items-december-2026-after-the-eighth-pass) |
| PAMv2's database TLS: `verify-full` needs a chart change in PAMv2 | 12 |
| One-way routing from VLAN 30 (the Mac mini and labgw share it) | 48 |
| Second brain: the NAS backup and an offsite copy, the background service, Obsidian, the deny rules for `99-Private/` | 7, 8 |
| Pin shellcheck and the Compose plugin in CI; a link check for `docs/` | 57 |

## 5. Not built yet

In rough order of value once the cluster runs.

| What | Item | Why it matters |
|---|---|---|
| A heartbeat from outside the cluster (`Watchdog` to a dead man's switch, or a check from the NAS or the Mac mini) | 22 | If the cluster, the VM with Prometheus's volume or the internet link is down, Telegram just stays quiet. It would also catch the Mac mini after a power cut |
| Backups: Proxmox Backup Server, a CloudNativePG backup target, the Pi-hole data | 17 | Nothing in the cluster is backed up today |
| Remote OpenTofu state (both stacks) | 18 | Needed before a second person or machine applies |
| Monitoring survives a node failure | 25 | One replica on node-local storage; item 22 comes first |
| Metrics from the Mac mini and the NAS | 21 | |
| Pins nobody watches: charts, images, the Keycloak operator, k3s, CI tools, the DevOps lab | 23 | Checked by hand today ([Versions](Versions.md)) |
| DevOps lab: forge backups, alert rules, logs off the nodes | 24 | |

## 6. Labs (Setup part 12)

After the platform runs: the router's static route and VLANs 120 and 130 (item 16), then the DevOps lab, the cyber range and the CISSP projects ([Labs](Labs.md)). The PAM lab is built in code but waits for the WALLIX media, the Windows ISO and the trial licence (item 19), and for the WALLIX sizing article on the support portal (item 61). Its first run checks how the k3s-3 swap behaves (item 60).

## Keeping this page current

- A pull request that fixes, adds or moves an open item updates this page and [Gaps and open items](Gaps-and-open-items.md) together, and any page that mentions the item.
- When a phase is done, say so in the status line above, with the date.
- Items keep their numbers; a fixed item stays in the gaps page, marked fixed, so links keep working.
