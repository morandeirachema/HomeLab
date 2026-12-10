# DNS (Pi-hole)

Pi-hole v6 runs in Docker on the Synology NAS. It serves DNS for the LAN, blocks ads and trackers, and resolves the `lab.local` names.

## Compose file

`dns/docker-compose.yml` sets:

- `TZ`, the web API password (from the NAS project's `.env`), and `FTLCONF_dns_listeningMode: ALL`.
- `FTLCONF_dns_hosts`: the local records, separated by `;`.
- Ports 53 (TCP and UDP) and 80. Data lives in `./etc-pihole`.

Pi-hole v6 regenerates `custom.list` from its config, so records placed there don't persist. Change the records in the compose file, or in the web UI under Local DNS > DNS Records.

## Records

| Name | Address | Points at |
|---|---|---|
| `keycloak`, `grafana`, `prometheus`, `alertmanager`, `loki`, `uptime`, `pam`.lab.local | 10.10.30.30 | MetalLB ingress VIP |
| `pve01`, `pve02`, `pve03`.lab.local | 10.10.10.11–13 | Proxmox nodes |
| `k3s`.lab.local | 10.10.20.20 | Kubernetes API VIP |
| `macmini`.lab.local | 10.10.30.50 | Mac mini |

The ingress names only answer once MetalLB and Traefik are running.

## Network rules

- Make the NAS's address static (not yet decided, `PIHOLE_IP`).
- In the router's DHCP settings, set the Pi-hole as the only LAN DNS server. Keep a fallback DNS server in case the NAS is down.
- Allow TCP and UDP 53 from VLANs 10, 20, 30 and 40 to the Pi-hole only. Block other DNS.

## Setup on the NAS

1. Create a Container Manager project from `dns/docker-compose.yml`.
2. Add `PIHOLE_PASSWORD=...` to the project's `.env`.
3. Pin the image tag (the file uses `latest`).
4. Start the project, then check `dig @<NAS-IP> keycloak.lab.local`.

## Limits

- YouTube ads: DNS blocking removes only some. Ads and video share YouTube's servers. See [Not managed as code](Not-managed-as-code.md).
- Browsers with DNS over HTTPS bypass the Pi-hole. Turn that off on the devices that rely on it.
- The Pi-hole is a single point of failure for DNS. Keep the fallback.
