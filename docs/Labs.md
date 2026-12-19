# Labs

Practice environments next to the platform: a DevOps lab, a cyber range and optional CISSP projects. They share the three nodes with the platform. The platform (k3s, Flux, monitoring, Keycloak) is always on. Each lab is built from code, started when you use it, and stopped or rolled back when you're done.

| Lab | Segment | What's in it | Guide |
|---|---|---|---|
| DevOps | `devops`, VLAN 120, `10.20.20.0/24`, internet allowed | A practice k3s (server + agent) and Forgejo with an Actions runner, whose CI deploys into that k3s | [DevOps lab](DevOps-lab.md) |
| Cyber range | `cyber`, VLAN 130, `10.20.30.0/24`, isolated | Kali and intentionally vulnerable targets, for CEH-style practice | [Cyber range](Cyber-range.md) |
| CISSP (optional) | any | Eight projects, one per CISSP domain, on this lab's real controls | [CISSP labs](CISSP-labs.md) |
| PAM lab (WALLIX, AD DC) | VLAN 40 (platform) | Built by `tofu/` when `pam_lab_enabled`; `make pam` | [PAM lab](PAM-lab.md) |

## How it fits together

```mermaid
flowchart TB
  subgraph platform["Platform VLANs (always on)"]
    v10["VLAN 10 · Proxmox nodes"]
    v20["VLAN 20 · k3s<br/>log collector 10.10.20.31"]
    v30["VLAN 30 · services<br/>labgw uplink 10.10.30.10"]
  end
  router["Router<br/>static route 10.20.20.0/24 via 10.10.30.10"]
  labgw["labgw (LXC on pve01)<br/>dnsmasq: DHCP and DNS<br/>nftables: policy and NAT"]
  subgraph labs["SDN zone 'labs' on vmbr0 (every node)"]
    devops["devops · VLAN 120 · 10.20.20.0/24<br/>devk3s1 · devk3s2 · forge"]
    cyber["cyber · VLAN 130 · 10.20.30.0/24<br/>Kali · targets"]
  end
  v10 & v20 & v30 --- router
  router --- labgw
  labgw -- "routed, internet, syslog to the collector" --- devops
  labgw -. "DHCP only" .- cyber

  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  class v10 cPve
  class v20 cK8s
  class v30,router cExt
  class labgw,devops,cyber cLab
```

| Piece | Where | Notes |
|---|---|---|
| Declaration | `config/labs.yml` | The uplink, storage, segments, gateway, pools, every lab's VMs, the log collector |
| Addresses | `ansible/inventory.yml` | `lab_gateway` and `devops` groups; OpenTofu reads them too |
| Proxmox objects | `tofu/labs/` (its own state) | SDN zone and vnets, pools, `labgw`, lab VMs from cloud-init or imported disk images. Plan-time checks refuse duplicate VMIDs, bad names, addresses outside their net, and vnet tags 1 (the untagged default) and 10, 20, 30 and 40 (the platform's) |
| Configuration | `ansible/playbooks/` | `lab-gateway.yml`, `devops.yml`, `log-forward.yml`, `remote-access.yml`, `control-node.yml` |
| Operation | `Makefile`, `scripts/`, `tui/` | `make lab`, `make tui`, `make unpack`, `make kali` ([Remote access](Remote-access.md)) |

## The gateway's policy

`labgw` has one leg per lab segment plus its uplink on VLAN 30. Its nftables rules (`ansible/roles/lab_gateway/templates/nftables.conf.j2`) come from `gateway.nets`:

| From → to | Routed net (`devops`) | Isolated net (`cyber`) |
|---|---|---|
| Platform VLANs (`gateway.mgmt_cidr`, 10.10.0.0/16) → lab guests | allowed (SSH, Forgejo UI) | dropped |
| Lab guest → internet | only with `internet: true`, never to private ranges | dropped |
| Lab guest → platform VLANs, other lab nets | dropped | dropped |
| Lab guest → log collector `10.10.20.31:1514` | allowed (`collector` defaults to on) | only with `collector: true` |
| Lab guest → `labgw` | DHCP and DNS | DHCP only |

Every lab VM has a single NIC, so no guest can bridge two segments. With `sdn.type: vlan`, isolation also depends on the switch: it must carry tags 120 and 130 between the nodes, and have no IP interface on those VLANs.

## Reaching the labs

The router needs one static route: `10.20.20.0/24` via `10.10.30.10` (labgw's uplink). Then the admin laptop, the Mac mini and the nodes reach the DevOps lab's guests by address, or by name through `make control` (`ssh forge`). Guests register as `<name>.labs.home.arpa` in labgw's DNS. labgw forwards other names to `uplink.dns` in `config/labs.yml`: the router (`10.10.30.1`) until you put the Pi-hole's address there, so lab guests don't resolve `lab.local` names before that. The cyber range has no route on purpose: use the Proxmox console. Away from home, Tailscale advertises the same routes ([Remote access](Remote-access.md)).

## Build order

```mermaid
flowchart LR
  a["make access<br/>OpenTofu token"] --> b["make labs-apply<br/>SDN, pools, labgw, VMs"]
  b --> c["make gateway<br/>dnsmasq, nftables"]
  c --> d["make logs<br/>journals to Loki"]
  c --> e["make lab LAB=devops CMD=start<br/>make devops"]
  c --> f["make kali · make unpack<br/>make lab LAB=cyber CMD=start"]

  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cLab fill:#D9F2E0,stroke:#2DA44E,color:#1F2328
  classDef cMon fill:#FFE0D6,stroke:#E6522C,color:#1F2328
  class a cPve
  class b,c,e,f cLab
  class d cMon
```

1. `make access` (once): the OpenTofu user, role and token ([Bootstrap and deploy](Bootstrap-and-deploy.md), step 1.7).
2. Add the router's static route above.
3. `make labs-init`, then `make labs-apply`: the SDN zone and vnets, the pools, `labgw` (running) and the lab VMs (stopped). `tofu output guest_memory_mb` in `tofu/labs` shows the memory each lab takes per node.
4. `make gateway`: DHCP, DNS and the firewall on `labgw`.
5. `make logs`: the nodes', `labgw`'s and the running DevOps VMs' journals go to Loki through the collector in k3s. Query `{job="syslog"}` in Grafana.
6. Per lab: the [DevOps lab](DevOps-lab.md) and the [Cyber range](Cyber-range.md).

The Proxmox storage `local` needs the `import` content type for disk images: `pvesm set local --content iso,vztmpl,backup,import` (keep the types it already has).

## Memory budget

Each node has 16 GB. The k3s VM takes 6 GB and Proxmox itself about 1.5 GB, which leaves about 8 GB per node for labs:

| Node | Always on | DevOps lab (when started) | Free for the range |
|---|---|---|---|
| pve01 | k3s-1 (6 GB), labgw (256 MB) | — | about 8 GB |
| pve02 | k3s-2 (6 GB) | devk3s1 (2 GB) | about 6 GB |
| pve03 | k3s-3 (6 GB) | devk3s2, forge (4 GB) | about 4 GB |

Run one lab at a time if they don't fit together (`make lab LAB=devops CMD=stop`).

### Two labs, one at a time

Not everything has to run at once. The labs fall into two groups that take turns; the platform (k3s, labgw) runs under both.

**The PAM lab:** two WALLIX Access Managers, two Bastions, Keycloak (already in k3s) and an Active Directory domain controller. `make pam CMD=start` stops the DevOps lab and the range, drains and stops k3s-3, then starts it; `make pam CMD=stop` undoes it ([PAM lab](PAM-lab.md)):

| Node | Guests | Memory left | Disk (GiB, of about 195 free) | vCPU on 4 threads |
|---|---|---|---|---|
| pve01 | k3s-1, labgw, bastion-1 (4 GB, 50 GiB) | about 4 GB | 52 | 5 |
| pve02 | k3s-2, am-1 (4 GB, 50 GiB), the DC (Windows Server Core, 2 GB, 64 GiB) | about 2.5 GB | 134, with devk3s1's disk | 6 |
| pve03 | bastion-2, am-2 (4 GB, 50 GiB each); k3s-3 stopped | about 6.5 GB | 160, with the DevOps disks | 4 |

Each pair is split across two nodes. The DC runs Server Core: with the Desktop Experience (4 GB recommended) pve02 would keep 0.5 GB. Sizes are the vendors' minimums (open item 61).

**Everything else:** the DevOps lab and the cyber range, with all three k3s VMs. The table above gives about 19 GB for the range, 17 GB after Kali's 2 GB, Disks don't take turns: a stopped VM keeps its disk. With the PAM lab built, pve01 has about 140 GiB free and pve02 and pve03 about 60 and 35 GiB, so put Kali's 81 GiB disk on pve01.

## Checks

`make labs-check` runs offline what CI runs: shellcheck on the scripts, `tofu fmt` and `validate` on `tofu/labs`, an offline plan that runs every precondition on `config/labs.yml` and the inventory, and the console UI's tests. CI also lints the lab playbooks (ansible-lint, production profile) and schema-checks the DevOps lab's monitoring stack.
