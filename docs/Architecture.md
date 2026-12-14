# Architecture

## Hardware

| Node | Model | CPU | RAM | Role |
|---|---|---|---|---|
| pve01 | Beelink S12 Pro | Intel N100 | 16 GB | Proxmox node, k3s-1 |
| pve02 | Beelink S12 Pro | Intel N100 | 16 GB | Proxmox node, k3s-2 |
| pve03 | Beelink S13 Pro | Intel N150 | 16 GB | Proxmox node, k3s-3 |
| Mac mini | Mac mini | Apple M4 | 16 GB | Second brain (Ollama with Qwen, the brain's engine, the notes in `~/Notes`), lab control node, Claude and Antigravity apps |
| NAS | Synology | — | — | Pi-hole (Docker); backup share for the notes (not set up yet) |

Each node has a 500 GB disk.

### Disk plan (per node)

| Use | Size | Notes |
|---|---|---|
| Proxmox root, swap and free space | about 120 GB | Installer defaults for a 500 GB disk (root up to 96 GB) |
| k3s VM disk | 150 GB | Thin-provisioned on local-lvm or local-zfs |
| Debian template (9001–9003) | a few GB | Its disk is copied by each full clone |
| Free | about 230 GB | Room for the lab guests (`labgw` 2 GB on pve01; DevOps VMs 20 GB on pve02, 20 + 40 GB on pve03; Kali when imported), the Wallix VMs on pve03 (100 + 60 GB) and snapshots |

Inside a k3s VM, local-path doesn't enforce PVC sizes and places each volume on the node where its pod first runs. The worst case is one VM holding every volume: Prometheus 30 GB (capped at 20 GB of data by `retentionSize`), Loki 30 GB, Postgres 2 × 10 GB, Grafana 5 GB and Uptime Kuma 2 GB. With the OS, container images and etcd, that's about 110 GB, under the 150 GB disk. Kubernetes' node disk alerts fire well before the disk fills.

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

```mermaid
flowchart TB
  subgraph pve["Proxmox cluster · quorum of 3"]
    direction LR
    p1["pve01 (N100)<br/>k3s-1 VM"]
    p2["pve02 (N100)<br/>k3s-2 VM"]
    p3["pve03 (N150)<br/>k3s-3 VM"]
  end

  subgraph k3s["k3s HA control plane on k3s-1..3 · API VIP 10.10.20.20 (keepalived)"]
    subgraph infra["infrastructure"]
      cm["cert-manager<br/>lab CA"]
      mlb["MetalLB"]
      cnpg["CloudNativePG"]
      kop["Keycloak operator"]
    end
    subgraph monitoring["monitoring"]
      kps["kube-prometheus-stack"]
      logs["Loki · Alloy"]
      probes["Proxmox exporter · blackbox exporter"]
      kuma["Uptime Kuma"]
    end
    subgraph apps["apps"]
      kc["Keycloak · 2 replicas<br/>Postgres"]
      pam["PAM v2<br/>Postgres"]
    end
    traefik["Traefik · MetalLB VIP 10.10.20.30"]
  end

  subgraph labs["labs · on demand · behind labgw"]
    devops["DevOps lab<br/>practice k3s · Forgejo"]
    cyber["Cyber range · isolated<br/>Kali · targets"]
  end

  traefik --> kc & kps & kuma
  pihole["Pi-hole (NAS)"] -. "*.lab.local" .-> traefik
  pve -. "syslog · node-exporter" .-> monitoring
  devops -. "syslog to Alloy 10.10.20.31" .-> logs
  mac["Mac mini 10.10.30.50 · lab control node<br/>Ollama on 127.0.0.1:11434<br/>second brain: notes in ~/Notes"]
  nasb[("NAS backup share")]
  mac -. "archives of the notes" .-> nasb
```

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
    wallix["Wallix (deferred)"]
  end
  subgraph labs["VLANs 120 and 130 · labs (SDN)"]
    lab["devops 10.20.20.0/24<br/>cyber 10.20.30.0/24 (isolated)"]
  end
  nas["NAS LAN<br/>Pi-hole at PIHOLE_IP"]
  router --- v10 & v20 & v30 & v40
  router --- nas
  labgw --- labs
```

| VLAN | Subnet | Use | Notes |
|---|---|---|---|
| 10 | 10.10.10.0/24 | Proxmox management | pve01 .11, pve02 .12, pve03 .13; gateway .1 |
| 20 | 10.10.20.0/24 | Kubernetes nodes | k3s-1 .21, k3s-2 .22, k3s-3 .23; API VIP .20; ingress VIP .30 and log collector .31 (MetalLB) |
| 30 | 10.10.30.0/24 | Services | Mac mini .50; lab gateway uplink .10 |
| 40 | 10.10.40.0/24 | Security lab | Reserved for Wallix (deferred) |
| 120 | 10.20.20.0/24 | DevOps lab | SDN vnet `devops`, behind `labgw` ([Labs](Labs.md)) |
| 130 | 10.20.30.0/24 | Cyber range | SDN vnet `cyber`, isolated |

The switch or router must trunk VLANs 10, 20, 30, 40, 120 and 130 to the nodes (120 and 130 with no IP interface on the router), and route 10.20.20.0/24 via the lab gateway (10.10.30.10). Keep the MetalLB address outside the DHCP range. It sits on VLAN 20 because MetalLB's Layer 2 mode only answers on a network the nodes are on. Pi-hole has its own LAN address on the NAS network (`PIHOLE_IP`, not yet set).

## Decisions and why

- **k3s with embedded etcd, 3 servers.** The control plane survives one node failure. Servicelb is disabled so MetalLB can provide the ingress IP. VMs have 6 GB each (of 16 GB per node). The local-path storage class stays enabled, because the apps use it.
- **Flux, not Argo CD.** It reconciles the Git repo and needs no UI. Helm releases come from their upstream repos.
- **OpenTofu for VMs, Ansible for hosts.** OpenTofu owns the VM lifecycle. Ansible owns the in-OS configuration, including the k3s install.
- **Local-path storage, no Ceph.** Ceph needs faster networking and more RAM than these nodes have. The trade-off is that PVCs stay on one node, so a node loss loses its local data unless the app replicates it (Postgres does, through CloudNativePG).
- **Lab CA for TLS.** The `*.lab.local` names aren't public, so cert-manager issues certificates from a lab CA. Clients must trust that CA.
- **No Proxmox HA.** HA can only restart a VM on another node if its disk is on shared or replicated storage, and every VM here is on node-local storage. It would also be the wrong fix for k3s: its three servers are already spread one per node, and moving a server onto a node that runs another would put two etcd members on one machine. The control plane survives one node failure on its own. The Wallix VMs are trials started by hand.
- **Pi-hole on the NAS.** It's the lab DNS and ad blocker. It's a single point of failure for DNS, so keep a fallback DNS server in DHCP.
- **Labs behind their own gateway.** The practice labs sit on SDN vnets (VLANs 120 and 130) behind `labgw`, off the platform's VLANs, so a lab guest can't reach the platform and the cyber range reaches nothing ([Labs](Labs.md)).
- **The second brain's notes stay off GitHub.** This repository is public and holds only the engine (`brain/`). The notes are a separate git repository on the Mac mini with no remote; the NAS backup is their only copy off that Mac.
