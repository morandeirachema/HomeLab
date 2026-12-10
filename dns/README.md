# DNS: Pi-hole on Synology

Pi-hole runs on the Synology NAS (Docker). It serves DNS for the LAN, blocks ads and trackers, and resolves the `lab.local` names for the cluster.

## Pi-hole records as code

`custom.list` holds the local records (`IP hostname`). Apply it through the Pi-hole v6 web UI or API. Local DNS records are in the web UI under **Local DNS > DNS Records**. The file can also be copied to `/etc/pihole/hosts/custom.list` on the NAS if you use that path.

Keep the file in sync with the cluster. Ingress names point at the services VIP `10.10.30.30`.

## Network

- Give the NAS a static or reserved address. It is not set in this repo yet (`PIHOLE_IP`, to be filled in).
- In the router's DHCP settings, make the Pi-hole the only DNS server for the LAN. Keep a fallback (such as the router) in case the NAS is down.
- The lab VLANs need DNS from the Pi-hole too. Allow outbound DNS (TCP/UDP 53) from VLANs 10, 20, 30 and 40 to the Pi-hole only.

## Not covered by DNS

- YouTube ads: blocking DNS removes only some of them, because ads and video share YouTube's servers. See `docs/tv-youtube-ads.md`.
- Anything that uses hard-coded DNS (for example DNS over HTTPS in a browser) bypasses the Pi-hole.

## Open items

- NAS IP address and the Docker setup (compose file or Synology package). Neither is in the repo yet.
- Whether the Pi-hole should be backed up to the NAS or to Proxmox Backup Server.
