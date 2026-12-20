# DNS (Pi-hole)

Pi-hole v6 runs in Docker on the Synology NAS. It serves DNS for the LAN, blocks ads and trackers, and resolves the `lab.local` names.

## Compose file

`dns/docker-compose.yml` sets:

- `TZ`, the web API password (from the NAS project's `.env`), and `FTLCONF_dns_listeningMode: ALL`.
- `FTLCONF_dns_hosts`: the local records, separated by `;`.
- `FTLCONF_webserver_port: 80r,443s`: the admin UI is HTTPS only; port 80 redirects.
- A macvlan network: Pi-hole has its own LAN address (`PIHOLE_IP`), because DSM already uses ports 80 and 443 on the NAS. Data lives in `./etc-pihole`.

Pi-hole v6 regenerates `custom.list` from its config, so records placed there don't persist. Change the records in the compose file, or in the web UI under Local DNS > DNS Records.

## Records

| Name | Address | Points at |
|---|---|---|
| `keycloak`, `grafana`, `uptime`.lab.local | 10.10.20.30 | MetalLB ingress VIP (VLAN 20) |
| `pve01`, `pve02`, `pve03`.lab.local | 10.10.10.11–13 | Proxmox nodes |
| `k3s`.lab.local | 10.10.20.20 | Kubernetes API VIP |
| `macmini`.lab.local | 10.10.30.50 | Mac mini |
| `pihole`.lab.local | `PIHOLE_IP` | Pi-hole's admin UI (its certificate's name) |

The ingress names only answer once MetalLB and Traefik are running. Prometheus, Alertmanager and Loki have no login, so they have no DNS name.

## Network rules

- Pi-hole's own address is `PIHOLE_IP` = `192.168.1.211`; keep it outside the router's DHCP range. The NAS itself can't reach it (a macvlan limit); every other device can.
- In the router's DHCP settings, set the Pi-hole as the only LAN DNS server, with no second one: clients may send a query to any server they get, so one that goes to a fallback misses `lab.local` and the blocking. If the NAS is down for long, point the router's DHCP back at the router itself until it returns.
- Allow TCP and UDP 53 from VLANs 10, 20, 30 and 40 to the Pi-hole only, and from the Pi-hole to its upstream resolvers (`PIHOLE_UPSTREAMS` in the `.env`, Quad9 by default). Block other DNS. Lab guests ask `labgw`, which asks from its VLAN 30 address.

## Setup on the NAS

1. Create a Container Manager project from `dns/docker-compose.yml`.
2. Add `PIHOLE_PASSWORD`, `PIHOLE_IP`, `LAN_SUBNET`, `LAN_GATEWAY` and `NAS_PARENT_IF` to the project's `.env` (see `dns/README.md`).
3. Start the project, then check `dig @<PIHOLE_IP> keycloak.lab.local` and that `http://<PIHOLE_IP>/admin` redirects to HTTPS.
4. Set `dns_servers = ["<PIHOLE_IP>"]` in `tofu/terraform.tfvars`, so the k3s VMs resolve `lab.local`, and `uplink.dns` in `config/labs.yml`, so the lab gateway forwards the labs' queries to it.
5. Once the cluster runs, install the admin UI's certificate ([Bootstrap and deploy](Bootstrap-and-deploy.md#8-host-certificates)). Until the PEM file exists the HTTPS port has no lab-CA certificate.

## Limits

- YouTube ads: DNS blocking removes only some. Ads and video share YouTube's servers. See [Not managed as code](Not-managed-as-code.md).
- Browsers with DNS over HTTPS bypass the Pi-hole. Turn that off on the devices that rely on it.
- `lab.local` sits inside `.local`, which multicast DNS (mDNS) reserves. The name is kept (decided December 2026; changing it means reissuing every certificate), so some clients need a nudge to ask the Pi-hole:
  - macOS and iOS ask mDNS first for `.local` names, so lookups can be slow or fail. On a Mac, send `lab.local` to the Pi-hole: `sudo mkdir -p /etc/resolver && echo "nameserver <PIHOLE_IP>" | sudo tee /etc/resolver/lab.local`. iOS has no such file: test the Grafana and Keycloak sign-ins from a phone on the first deploy.
  - Linux with `libnss-mdns` (`hosts: ... mdns4_minimal [NOTFOUND=return] dns` in `/etc/nsswitch.conf`) never asks DNS for `.local`. Drop `[NOTFOUND=return]`, or put `dns` before `mdns4_minimal`. Debian servers without `libnss-mdns`, the k3s VMs and the Proxmox nodes included, aren't affected, and neither are pods (CoreDNS forwards to the Pi-hole).
- The Pi-hole is a single point of failure for DNS: when the NAS is down, nothing resolves until it returns or you point DHCP elsewhere. Open item 22 (an outside heartbeat) would tell you.
