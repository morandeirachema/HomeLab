# DNS: Pi-hole on Synology

Pi-hole v6 runs in Docker on the Synology NAS. It serves DNS for the LAN, blocks ads and trackers, and resolves the `lab.local` names for the cluster.

## Records

`dns/docker-compose.yml` sets the local records with `FTLCONF_dns_hosts`. Pi-hole v6 regenerates `custom.list` from its config, so records placed in that file don't persist. Edit the compose file (or the web UI under Local DNS > DNS Records) and redeploy.

Ingress names point at the MetalLB VIP `10.10.30.30`. That IP only answers once MetalLB and Traefik are running in the cluster.

## Secrets and setup

- Put `PIHOLE_PASSWORD` in the NAS project's `.env` file. Don't commit it.
- Set the NAS's static address (`PIHOLE_IP`, not yet decided). In the router's DHCP settings, make the Pi-hole the only LAN DNS server. Keep a fallback in case the NAS is down.
- Allow outbound DNS (TCP/UDP 53) from VLANs 10, 20, 30 and 40 to the Pi-hole only.
- Pin the image tag in the compose file before the first deploy. `latest` is used for now.

## Not covered by DNS

- YouTube ads: DNS blocking removes only some of them, because ads and video share YouTube's servers. See `docs/tv-youtube-ads.md`.
- Clients that use hard-coded DNS (such as DNS over HTTPS in a browser) bypass the Pi-hole.

## Open items

- NAS IP address and backup of `etc-pihole/` (to the NAS or to Proxmox Backup Server).
