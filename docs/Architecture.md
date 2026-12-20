# Architecture

## Hardware

| Node | Model | CPU | RAM | Role |
|---|---|---|---|---|
| pve01 | Beelink S12 Pro | Intel N100 | 16 GB | Proxmox node, k3s-1 |
| pve02 | Beelink S12 Pro | Intel N100 | 16 GB | Proxmox node, k3s-2 |
| pve03 | Beelink S13 Pro | Intel N150 | 16 GB | Proxmox node, k3s-3 |
| Mac mini | Mac mini | Apple M4 | 16 GB | Second brain (Ollama with Qwen, the brain's engine, the notes in `~/Notes`), lab control node, Claude and Antigravity apps |
| NAS | Synology | — | — | Pi-hole (Docker); backup share for the notes (not set up yet) |

Each node has a 500 GB disk, about 466 GiB. Proxmox and OpenTofu size disks in GiB, so the plan below uses GiB: the installer's root, swap and reserve take 120 GiB and leave a thin pool of about 345 GiB.

### Disk plan (per node)

| Use | Size | Notes |
|---|---|---|
| Proxmox root, swap and free space | about 120 GiB | Installer defaults for a 500 GB disk: root 96 GiB (its cap), swap 8 GiB, 16 GiB left unallocated |
| k3s VM disk | 150 GB | Thin-provisioned on `local-lvm`, the installer's default (ext4 and LVM-thin). ZFS isn't needed: [Proxmox HA](#proxmox-ha-why-it-is-off) |
| Debian 13 cloud image | under 1 GB | Downloaded to `local` (the root filesystem) by each stack: `tofu/` and `tofu/labs` keep separate copies |
| Free | about 195 GiB | Room for the lab guests (`labgw` 2 GB on pve01; DevOps VMs 20 GB on pve02, 20 + 40 GB on pve03; Kali 81 GB when imported) and snapshots, or the PAM lab's appliances ([Labs](Labs.md#two-labs-one-at-a-time)) |

Inside a k3s VM, local-path doesn't enforce PVC sizes and places each volume on the node where its pod first runs. The worst case is one VM holding every volume: Prometheus 30 GiB (capped at 20 GB of data by `retentionSize`), Loki 30 GiB, Postgres 4 × 10 GiB (two instances each for Keycloak and PAMv2), Grafana 5 GiB, PAMv2 5 GiB and Uptime Kuma 2 GiB, 112 GiB in all. With the OS, container images and etcd, that's about 132 GiB, under the 150 GiB disk but with little margin. Loki has no size cap (7 days by time only), but its intake is capped at 1 MB/s, so a log flood fills that margin slowly. Kubernetes' node disk alerts fire well before the disk fills.

## Layers

| Layer | Tool | Path |
|---|---|---|
| Hosts | Ansible | `ansible/` |
| VMs | OpenTofu (bpg/proxmox) | `tofu/` |
| Cluster services and apps | Flux (GitOps) | `gitops/` |
| Labs | OpenTofu (own state), Ansible playbooks, `make`, console UI | `config/labs.yml`, `tofu/labs/`, `ansible/playbooks/`, `scripts/`, `tui/`, `labs/` |
| Secrets | SOPS with age | `.sops.yaml`, encrypted files |
| Mac mini | Brewfile, bootstrap script, launchd | `mac-mini/` |
| Second brain | Engine, rules and docs in git; notes in `~/Notes` on the Mac mini, never in this repo | `brain/` |

## High-level view

The whole system on one page: who changes it, what runs where, and what leaves the lab. The [logical view](#logical-view) below draws the same parts with their addresses.

```mermaid
flowchart TB
  you(["You"])
  subgraph ctl["Control node: admin laptop or Mac mini"]
    tools["make · OpenTofu · Ansible<br/>console UI · kubectl"]
  end
  subgraph gh["GitHub (public repository)"]
    repo["HomeLab repo"]
    ci["CI: validate.yml, brain.yml"]
  end
  subgraph cluster["Proxmox VE cluster: pve01 · pve02 · pve03"]
    platform["Platform, always on<br/>k3s on 3 VMs, Flux, Traefik,<br/>Keycloak, monitoring, PAM v2"]
    labs["labgw, always on<br/>Labs, on demand:<br/>DevOps lab · cyber range"]
    pam["PAM lab, in turns<br/>2 Bastions · 2 Access Managers · AD DC"]
  end
  subgraph home["Home network"]
    nas["Synology NAS<br/>Pi-hole DNS · backup share"]
    mac["Mac mini<br/>second brain, Ollama"]
  end
  tg(["Telegram"])
  ts(["Tailscale"])

  you -- "edit, pull request" --> repo
  repo --> ci
  you --> tools
  tools -- "Proxmox API: VMs, SDN, pools" --> cluster
  tools -- "SSH: hosts, k3s, labs" --> cluster
  platform -- "Flux pulls gitops/" --> repo
  platform -- "alerts" --> tg
  cluster -- "*.lab.local" --> nas
  mac -- "note archives" --> nas
  ts -. "remote access (subnet router on one node)" .-> cluster
  pam -. "runs in place of k3s-3" .-> platform

  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  classDef cPam fill:#F3E1FF,stroke:#8250DF,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  class platform cK8s
  class labs cLab
  class pam cPam
  class tools,repo,ci,nas,mac,tg,ts,you cExt
```

Four rules hold the design together:

- **Git is the source of truth.** OpenTofu, Ansible and Flux read this repository; nothing on the hosts is configured by hand except what [Not managed as code](Not-managed-as-code.md) lists.
- **The platform is always on and survives one node.** One k3s server per node, etcd quorum on two, the API and ingress on floating addresses.
- **Labs take turns.** The DevOps lab and the cyber range run beside the platform; the PAM lab runs in place of k3s-3 ([Labs](Labs.md#two-labs-one-at-a-time)).
- **Secrets are encrypted in Git.** SOPS with age; Flux and Ansible decrypt them ([Secrets](Secrets.md)).

## Logical view

![Logical view: three Proxmox nodes each run one k3s VM; the k3s control plane (API VIP 10.10.20.20) holds the infrastructure, monitoring and apps groups, with Traefik on the MetalLB VIP 10.10.20.30 in front of Keycloak, kube-prometheus-stack and Uptime Kuma; Pi-hole on the NAS resolves *.lab.local to Traefik; the Proxmox nodes send syslog and node-exporter metrics to monitoring and the DevOps lab sends syslog to Alloy on 10.10.20.31; the Mac mini stands apart and sends archives of the notes to the NAS backup share](img/logical-view.svg)

<sub>Logos are trademarks of their owners; icons from [Simple Icons](https://simpleicons.org).</sub>

The Mac mini stands apart from the cluster: nothing in k3s depends on it and it depends on nothing in k3s. It runs the tools that build the lab (`make`, OpenTofu, Ansible, the console UI) and the second brain ([Mac mini and second brain](Mac-mini-and-second-brain.md)).

## Network

```mermaid
flowchart LR
  router["Router and switch<br/>trunk VLANs 10, 20, 30, 40, 120, 130 to the nodes<br/>static route 10.20.20.0/24 via labgw"]
  subgraph v10["VLAN 10 · 10.10.10.0/24 · Proxmox management"]
    pve["pve01 .11 · pve02 .12 · pve03 .13"]
  end
  subgraph v20["VLAN 20 · 10.10.20.0/24 · Kubernetes"]
    vms["k3s-1 .21 · k3s-2 .22 · k3s-3 .23"]
    api["API VIP .20<br/>keepalived"]
    ing["Ingress VIP .30 · log collector .31<br/>MetalLB L2"]
  end
  subgraph v30["VLAN 30 · 10.10.30.0/24 · services"]
    mac["Mac mini .50"]
    labgw["labgw uplink .10"]
  end
  subgraph v40["VLAN 40 · 10.10.40.0/24 · security lab"]
    wallix["PAM lab: 2 Bastions, 2 Access Managers, AD DC .41–.45"]
  end
  subgraph labs["VLANs 120 and 130 · labs (SDN)"]
    lab["devops 10.20.20.0/24<br/>cyber 10.20.30.0/24 (isolated)"]
  end
  nas["NAS LAN<br/>Pi-hole at 192.168.1.211"]
  router --- v10 & v20 & v30 & v40
  router --- nas
  labgw --- labs

  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  class pve cPve
  class vms,api,ing cK8s
  class labgw,lab cLab
  class router,mac,wallix,nas cExt
```

| VLAN | Subnet | Use | Notes |
|---|---|---|---|
| 10 | 10.10.10.0/24 | Proxmox management | pve01 .11, pve02 .12, pve03 .13; gateway .1 |
| 20 | 10.10.20.0/24 | Kubernetes nodes | k3s-1 .21, k3s-2 .22, k3s-3 .23; API VIP .20; ingress VIP .30 and log collector .31 (MetalLB) |
| 30 | 10.10.30.0/24 | Services | Mac mini .50; lab gateway uplink .10 |
| 40 | 10.10.40.0/24 | Security lab | The PAM lab ([PAM lab](PAM-lab.md)) |
| 120 | 10.20.20.0/24 | DevOps lab | SDN vnet `devops`, behind `labgw` ([Labs](Labs.md)) |
| 130 | 10.20.30.0/24 | Cyber range | SDN vnet `cyber`, isolated |

The switch or router must trunk VLANs 10, 20, 30, 40, 120 and 130 to the nodes, with VLAN 10 untagged (native) because each node's address sits untagged on `vmbr0`, and the rest tagged (120 and 130 with no IP interface on the router), and route 10.20.20.0/24 via the lab gateway (10.10.30.10). Keep the MetalLB address outside the DHCP range. It sits on VLAN 20 because MetalLB's Layer 2 mode only answers on a network the nodes are on. Pi-hole has its own LAN address on the NAS network (`PIHOLE_IP`, `192.168.1.211`).

## Low-level views

### Guests per node

What each node runs, by group. Memory is per guest; each node has 16 GB, about 1.5 GB of it for Proxmox. The two lab groups never run together ([memory budget](Labs.md#memory-budget)).

```mermaid
flowchart TB
  subgraph n1["pve01 · Beelink S12 Pro · N100 · 16 GB"]
    k1["k3s-1 · VMID 201<br/>2 vCPU · 6 GB · 150 GiB"]
    gw["labgw · CT 110<br/>1 vCPU · 256 MB"]
    b1["bastion-1 · 301<br/>4 GB · 50 GiB"]
  end
  subgraph n2["pve02 · Beelink S12 Pro · N100 · 16 GB"]
    k2["k3s-2 · VMID 202<br/>2 vCPU · 6 GB · 150 GiB"]
    d1["devk3s1 · 2001<br/>2 GB · 20 GiB"]
    a1["am-1 · 303<br/>4 GB · 50 GiB"]
    dc["ad-dc · 300<br/>Server Core · 2 GB · 64 GiB"]
  end
  subgraph n3["pve03 · Beelink S13 Pro · N150 · 16 GB"]
    k3["k3s-3 · VMID 203<br/>2 vCPU · 6 GB · 150 GiB<br/>stopped during the PAM lab"]
    d2["devk3s2 · 2002<br/>2 GB · 20 GiB"]
    fg["forge · 2003<br/>2 GB · 40 GiB"]
    b2["bastion-2 · 302<br/>4 GB · 50 GiB"]
    a2["am-2 · 304<br/>4 GB · 50 GiB"]
  end

  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  classDef cPam fill:#F3E1FF,stroke:#8250DF,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  class k1,k2,k3 cK8s
  class gw,d1,d2,fg cLab
  class b1,b2,a1,a2,dc cPam
```

Blue: the platform, always on. Green: labgw (always on) and the DevOps lab; the cyber range's guests go here too when imported. Purple: the PAM lab, which `make pam CMD=start` runs with the green labs and k3s-3 stopped.

### Flux layers

Flux applies `gitops/` in four Kustomizations. Each waits for the one before it to be ready, so CRDs exist before anything uses them.

```mermaid
flowchart LR
  subgraph c["infra-controllers"]
    c1["HelmRepositories"]
    c2["cert-manager"]
    c3["MetalLB"]
    c4["CloudNativePG"]
    c5["prometheus-operator CRDs"]
    c6["Keycloak operator"]
  end
  subgraph g["infra-configs"]
    g1["lab CA issuers"]
    g2["host certificates<br/>pve01–03, Pi-hole"]
    g3["MetalLB pool<br/>.30 ingress · .31 syslog"]
  end
  subgraph m["monitoring · ns monitoring"]
    m1["kube-prometheus-stack<br/>Prometheus · Alertmanager · Grafana"]
    m2["Loki · Alloy"]
    m3["blackbox and PVE exporters"]
    m4["Uptime Kuma · alert rules"]
  end
  subgraph a["apps"]
    a1["keycloak ns<br/>Keycloak ×2 · Postgres ×2 · realm lab"]
    a2["pamv2 ns<br/>PAM v2 · Postgres ×2"]
  end
  sops[("sops-age secret")]
  c --> g --> m
  g --> a
  sops -. "decrypts secrets" .-> m & a

  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  classDef cPam fill:#F3E1FF,stroke:#8250DF,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  class c1,c2,c3,c4,c5,c6,g1,g2,g3,m1,m2,m3,m4,a1,a2 cK8s
  class sops cExt
```

### Request paths

How a browser reaches an app, how `kubectl` reaches the API, and where sign-in happens.

```mermaid
flowchart LR
  user(["Browser"])
  admin(["kubectl"])
  dns["Pi-hole<br/>*.lab.local"]
  subgraph v20["VLAN 20"]
    vip1["API VIP 10.10.20.20<br/>keepalived"]
    vip2["Ingress VIP 10.10.20.30<br/>MetalLB L2"]
    tr["Traefik<br/>(k3s bundled)"]
    k8s["k3s API :6443<br/>on k3s-1..3"]
    kc["Keycloak<br/>realm lab"]
    gr["Grafana"]
    uk["Uptime Kuma"]
  end
  pve["Proxmox web UI<br/>pve01–03 :8006"]
  user -- "1. resolve" --> dns
  user -- "2. HTTPS" --> vip2 --> tr
  tr -- "IngressRoute, re-encrypted,<br/>lab CA checked" --> kc
  tr --> gr & uk
  gr -. "OIDC sign-in" .-> kc
  pve -. "OIDC sign-in" .-> kc
  admin --> vip1 --> k8s

  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  classDef cPam fill:#F3E1FF,stroke:#8250DF,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  class vip1,vip2,tr,k8s,kc,gr,uk cK8s
  class dns,user,admin cExt
  class pve cPve
```

Certificates come from the lab CA in cert-manager: Grafana's and Uptime Kuma's through Ingress annotations, Keycloak's from a `Certificate` (`gitops/apps/keycloak/certificate.yaml`), the nodes' and the Pi-hole's as host certificates that Ansible and you install ([Bootstrap and deploy](Bootstrap-and-deploy.md)).

### Metrics, logs and alerts

```mermaid
flowchart LR
  subgraph src["Sources"]
    s1["PVE exporter<br/>whole cluster through pve01"]
    s2["node-exporter on the hosts :9100"]
    s3["kubelets, cAdvisor, etcd :2381"]
    s4["cert-manager, Flux (kube-state-metrics)"]
    s5["blackbox probes, every minute"]
  end
  prom["Prometheus<br/>15 days or 20 GB"]
  am["Alertmanager"]
  tg(["Telegram"])
  pods["pod logs"]
  sys["syslog: nodes, labgw,<br/>DevOps VMs"]
  alloy["Alloy<br/>pods · syslog 10.10.20.31:1514"]
  loki["Loki<br/>7 days"]
  graf["Grafana"]
  src --> prom -- "lab-alerts + chart rules" --> am --> tg
  pods --> alloy
  sys --> alloy --> loki
  prom & loki --> graf

  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  classDef cPam fill:#F3E1FF,stroke:#8250DF,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  class s1,s2,s3,s4,s5,prom,am,alloy,loki,graf,pods cK8s
  class sys cLab
  class tg cExt
```

`Watchdog` goes nowhere, so a cluster that is down as a whole stays quiet (open item 22). While the PAM lab runs, k3s-3's alerts are silenced ([PAM lab](PAM-lab.md#run-it)).

### How a change reaches the lab

```mermaid
sequenceDiagram
  autonumber
  actor You
  participant GH as GitHub
  participant CI as CI
  participant Flux as Flux (in k3s)
  participant CN as Control node
  participant PVE as Proxmox and VMs
  You->>GH: pull request
  GH->>CI: tofu test, ansible-lint, kustomize and kubeconform,<br/>Helm renders, promtool, shellcheck, gitleaks
  CI-->>GH: pass
  You->>GH: merge to main
  Flux->>GH: poll gitops/
  Flux->>Flux: controllers, configs, monitoring, apps
  Note over CN,PVE: hosts, VMs and labs are applied by hand
  You->>CN: tofu apply · ansible-playbook · make
  CN->>PVE: Proxmox API and SSH
```

### The PAM lab swap

```mermaid
sequenceDiagram
  autonumber
  actor You
  participant S as make pam
  participant K as k3s API
  participant AM as Alertmanager
  participant P as Proxmox
  You->>S: CMD=start
  S->>P: PAM lab built? (tag pam)
  S->>K: k3s-1 and k3s-2 Ready?
  S->>P: stop the DevOps lab, the range, CISSP
  S->>K: drain k3s-3
  S->>AM: once Ready again, silence k3s-3's alerts (24 h)
  S->>P: stop k3s-3, start ad-dc, bastions, AMs (VMID order)
  You->>S: CMD=stop
  S->>P: stop the PAM lab, start k3s-3
  S->>K: wait for Ready, uncordon
  S->>AM: expire the silences
```

## Decisions and why

- **k3s with embedded etcd, 3 servers.** The control plane survives one node failure. Servicelb is disabled so MetalLB can provide the ingress IP. VMs have 6 GB each (of 16 GB per node). The local-path storage class stays enabled, because the apps use it.
- **Flux, not Argo CD.** It reconciles the Git repo and needs no UI. Helm releases come from their upstream repos.
- **OpenTofu for VMs, Ansible for hosts.** OpenTofu owns the VM lifecycle. Ansible owns the in-OS configuration, including the k3s install.
- **Local-path storage, no Ceph.** Ceph needs faster networking and more RAM than these nodes have. The trade-off is that PVCs stay on one node, so a node loss loses its local data unless the app replicates it (Postgres does, through CloudNativePG).
- **Lab CA for TLS.** The `*.lab.local` names aren't public, so cert-manager issues certificates from a lab CA. Clients must trust that CA.
- **No Proxmox HA.** The cluster gives one management plane and quorum, not failover: k3s is already redundant across the three nodes, and this hardware can't give HA what it needs. The reasoning, what a node failure does, and what would change the decision: [below](#proxmox-ha-why-it-is-off).
- **No UPS** (decided December 2026). A power cut stops the three nodes, the switch, the NAS and the Mac mini together, so there is no split quorum to resolve: everything comes back at once when the power does. What it costs and what helps: [Power cuts](#power-cuts).
- **Pi-hole on the NAS.** It's the lab DNS and ad blocker. It's a single point of failure for DNS, and DHCP gives out no fallback (a fallback would miss `lab.local`): if the NAS is down for long, point DHCP back at the router ([DNS (Pi-hole)](DNS-Pi-hole.md)).
- **Labs behind their own gateway.** The practice labs sit on SDN vnets (VLANs 120 and 130) behind `labgw`, off the platform's VLANs, so a lab guest can't reach the platform and the cyber range reaches nothing ([Labs](Labs.md)).
- **The second brain's notes stay off GitHub.** This repository is public and holds only the engine (`brain/`). The notes are a separate git repository on the Mac mini with no remote; the NAS backup is their only copy off that Mac.

## Power cuts

There is no UPS. What a power cut does, and what brings the lab back:

- **Starting again.** Set each node's BIOS to power on when power returns (on these Beelinks the setting is usually *State After G3*, set to *S0*; check the BIOS), and the NAS's *Restart automatically when power supply issue is fixed*. Proxmox forms quorum once two nodes are up, the k3s VMs start (`on_boot = true`), and etcd elects a leader once two members are back. The Mac mini runs nothing until someone logs in ([Mac mini and second brain](Mac-mini-and-second-brain.md)).
- **What can break.** Writes in flight are lost: etcd and the PostgreSQL clusters recover from their logs, but a cut during a write can still corrupt a file system or a volume on `local-path`. Disks are consumer SSDs without power-loss protection. Check `flux get kustomizations`, `kubectl get nodes` and the CloudNativePG clusters after a cut.
- **The PAM lab.** Its VMs don't start at boot (`on_boot = false`), but k3s-3 does: after a cut during the lab, the cluster comes back whole and the lab is off.
- **No warning.** Nothing alerts during the cut itself: the alert pipeline is in the cluster. `Watchdog` and an outside heartbeat (gap 22) would tell you afterwards.

## Proxmox HA: why it is off

Proxmox HA (`ha-manager`) restarts a guest on another node when its node dies. It is off for every guest here, on purpose.

| HA needs | This lab has |
|---|---|
| The guest's disk on another node: shared storage, or ZFS replication | Node-local LVM-thin. The NAS as shared storage would put all three etcd members on one consumer NAS, over the same 1 GbE link. Ceph is out (above). ZFS replication is asynchronous: the copy is 1 to 15 minutes old |
| Fencing that doesn't misfire: redundant cluster links | One NIC per node (`vmbr0` carries everything), one switch, no UPS. With HA on, a node that runs an HA guest resets itself after about a minute without quorum. A switch reboot would hard-reset all three nodes, and the three k3s servers with them. With HA off, the guests keep running and rejoin when the switch is back |
| Spare capacity on the surviving nodes | 16 GB per node. A second 6 GB k3s VM would take the whole lab budget, and its 150 GB replica a third of the disk |
| A guest that isn't redundant by itself | k3s is: three servers, and keepalived moves the API address in seconds. HA takes two minutes or more to fence and restart |

Guest by guest:

| Guest | Without HA, when its node dies | Would HA help? |
|---|---|---|
| `k3s-1..3` | The other two keep etcd quorum and the API | No. The design is one server per node, and with a node down there is no free node to move to. A server restarted from a replica comes back with an older disk; etcd expects a member that lost data to be removed and added again, not restarted |
| `labgw` (pve01) | The labs lose DHCP, DNS and their route until pve01 returns | Technically yes (2 GB, almost no state), but it would arm the reset on the node that also runs a k3s server, for a practice network. It is rebuilt from code instead |
| DevOps lab, cyber range | Stopped until the node returns | No: on demand and rebuilt from code |
| PAM lab | Stopped until the node returns; a Bastion or Access Manager on another node keeps serving | No: a trial, and it runs only with k3s-3 stopped |

What a node failure does today:

- The Kubernetes API, Keycloak (two replicas) and both Postgres clusters carry on. CloudNativePG promotes the other instance, as long as the two instances sit on different VMs (its default preference; check with `kubectl get pods -A -o wide`).
- Pods whose local-path volume is on the lost VM stay `Pending` until it returns: Prometheus, Loki, Grafana and Uptime Kuma have one replica each. If that VM held Prometheus, no alert is evaluated and Telegram stays quiet ([Gaps](Gaps-and-open-items.md), open item 22).
- Losing pve01 also takes `labgw` and the Proxmox exporter's view of the cluster.
- When the node boots again, its k3s VM and `labgw` start by themselves (`on_boot`), once two nodes are up and the cluster has quorum. Set the BIOS to power on after a power cut ([Remote access](Remote-access.md#4-when-a-node-is-off)).
- If the node's disk died, its local volumes are gone. HA wouldn't change that; backups would ([Gaps](Gaps-and-open-items.md), open item 17).

What to do instead, in order of value: a UPS (open item 5), the heartbeat from outside the cluster (22), backups (17). If monitoring has to survive a node loss, do it in Kubernetes (a second Prometheus and Alertmanager replica on another VM), not with Proxmox HA. That isn't built.

Revisit HA when all of these are true: a second NIC and switch for the cluster link, a UPS, ZFS on the nodes, and a single-instance guest that can't be made redundant itself (an appliance, for example). Then turn it on for that guest only. Until then, install the nodes with the default LVM-thin layout: ZFS's cache takes memory the labs need, and on ZFS a guest only rolls back to its newest snapshot ([Cyber range](Cyber-range.md)).
