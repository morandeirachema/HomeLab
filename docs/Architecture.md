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
| Debian template (9001–9003) | a few GB | Its disk is copied by each full clone |
| Free | about 195 GiB | Room for the lab guests (`labgw` 2 GB on pve01; DevOps VMs 20 GB on pve02, 20 + 40 GB on pve03; Kali 81 GB when imported) and snapshots, or the PAM lab's appliances ([Labs](Labs.md#two-labs-one-at-a-time)) |

Inside a k3s VM, local-path doesn't enforce PVC sizes and places each volume on the node where its pod first runs. The worst case is one VM holding every volume: Prometheus 30 GiB (capped at 20 GB of data by `retentionSize`), Loki 30 GiB, Postgres 4 × 10 GiB (two instances each for Keycloak and PAMv2), Grafana 5 GiB, PAMv2 5 GiB and Uptime Kuma 2 GiB, 112 GiB in all. With the OS, container images and etcd, that's about 132 GiB, under the 150 GiB disk but with little margin. Loki has no size cap (7 days by time only), so a log flood eats that margin first (open item 45). Kubernetes' node disk alerts fire well before the disk fills.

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
  nas["NAS LAN<br/>Pi-hole at PIHOLE_IP"]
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

The switch or router must trunk VLANs 10, 20, 30, 40, 120 and 130 to the nodes (120 and 130 with no IP interface on the router), and route 10.20.20.0/24 via the lab gateway (10.10.30.10). Keep the MetalLB address outside the DHCP range. It sits on VLAN 20 because MetalLB's Layer 2 mode only answers on a network the nodes are on. Pi-hole has its own LAN address on the NAS network (`PIHOLE_IP`, not yet set).

## Decisions and why

- **k3s with embedded etcd, 3 servers.** The control plane survives one node failure. Servicelb is disabled so MetalLB can provide the ingress IP. VMs have 6 GB each (of 16 GB per node). The local-path storage class stays enabled, because the apps use it.
- **Flux, not Argo CD.** It reconciles the Git repo and needs no UI. Helm releases come from their upstream repos.
- **OpenTofu for VMs, Ansible for hosts.** OpenTofu owns the VM lifecycle. Ansible owns the in-OS configuration, including the k3s install.
- **Local-path storage, no Ceph.** Ceph needs faster networking and more RAM than these nodes have. The trade-off is that PVCs stay on one node, so a node loss loses its local data unless the app replicates it (Postgres does, through CloudNativePG).
- **Lab CA for TLS.** The `*.lab.local` names aren't public, so cert-manager issues certificates from a lab CA. Clients must trust that CA.
- **No Proxmox HA.** The cluster gives one management plane and quorum, not failover: k3s is already redundant across the three nodes, and this hardware can't give HA what it needs. The reasoning, what a node failure does, and what would change the decision: [below](#proxmox-ha-why-it-is-off).
- **Pi-hole on the NAS.** It's the lab DNS and ad blocker. It's a single point of failure for DNS, so keep a fallback DNS server in DHCP.
- **Labs behind their own gateway.** The practice labs sit on SDN vnets (VLANs 120 and 130) behind `labgw`, off the platform's VLANs, so a lab guest can't reach the platform and the cyber range reaches nothing ([Labs](Labs.md)).
- **The second brain's notes stay off GitHub.** This repository is public and holds only the engine (`brain/`). The notes are a separate git repository on the Mac mini with no remote; the NAS backup is their only copy off that Mac.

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
