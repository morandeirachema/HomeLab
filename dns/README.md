# DNS: Pi-hole on Synology

Pi-hole v6 runs in Docker on the Synology NAS. It serves DNS for the LAN, blocks ads and trackers, and resolves the `lab.local` names for the cluster.

## Records

`dns/docker-compose.yml` sets the local records with `FTLCONF_dns_hosts`. Pi-hole v6 regenerates `custom.list` from its config, so records placed in that file don't persist. Edit the compose file (or the web UI under Local DNS > DNS Records) and redeploy.

Ingress names (`keycloak`, `grafana`, `uptime`) point at the MetalLB VIP `10.10.20.30` on VLAN 20. That IP only answers once MetalLB and Traefik are running in the cluster. Prometheus, Alertmanager and Loki have no login, so they get no DNS name or Ingress: reach them through Grafana or `kubectl port-forward`.

## Admin HTTPS

The admin UI is served over HTTPS (port 443) with a certificate from the lab CA. The PEM file must hold the private key and the certificate (in that order), and be readable by the container.

cert-manager issues it (`pihole` in `gitops/infrastructure/configs/host-certificates.yaml`: one year, reissued 30 days before expiry). Build the PEM from the `pihole-tls` secret and place it at `dns/tls/pihole.pem` on the NAS, the first time and after each renewal ([Bootstrap and deploy](../docs/Bootstrap-and-deploy.md#8-host-certificates)); the `TLSCertificateExpiringSoon` alert fires 21 days before the served copy expires. Keep it out of Git (`dns/tls/` is git-ignored). Check the result with `openssl s_client -connect <PIHOLE_IP>:443 -CAfile ansible/lab-tls/ca.crt </dev/null` (`Verify return code: 0`), and by name at `https://pihole.lab.local/admin`: the certificate holds the name, not the address, unless you add it.

The settings used: `FTLCONF_webserver_port=80r,443s` (443 with TLS; port 80 only redirects to 443, per the `webserver.port` docs in Pi-hole FTL) and `FTLCONF_webserver_tls_cert`, the environment form of `webserver.tls.cert`. `dns.hosts` is a real FTL setting, so `FTLCONF_dns_hosts` follows the same `FTLCONF_<section>_<key>` rule. On the first deploy, check that `http://<PIHOLE_IP>/admin` redirects to HTTPS.

## Network (macvlan)

DSM already listens on ports 80 and 443 on the NAS, so Pi-hole can't publish them on the NAS address. The compose file gives Pi-hole its own LAN address instead (a Docker macvlan network), and Pi-hole uses ports 53, 80 and 443 there.

- `PIHOLE_IP`: a free address on the NAS LAN, outside the DHCP range. This is the DNS server clients use.
- `NAS_PARENT_IF`: `eth0`, or `ovs_eth0` if Open vSwitch is enabled on the NAS (Control Panel > Network). Check with `ip link` over SSH.
- macvlan limitation: the NAS itself can't reach `PIHOLE_IP`, though every other device can. Leave the NAS's own DNS on the router.

## Secrets and setup

- Put `PIHOLE_PASSWORD`, `PIHOLE_IP`, `LAN_SUBNET`, `LAN_GATEWAY` and `NAS_PARENT_IF` in the NAS project's `.env` file, and optionally `PIHOLE_UPSTREAMS` (`;`-separated; Quad9 by default). Don't commit it. The compose file refuses to start while a required one is missing.
- In the router's DHCP settings, make `PIHOLE_IP` the only LAN DNS server, with no second one: clients may send a query to any server they get, so one that goes to a fallback misses `lab.local` and the blocking. If the NAS is down for long, point the router's DHCP back at the router itself until it returns.
- Point the k3s VMs at it too: `dns_servers = ["<PIHOLE_IP>"]` in `tofu/terraform.tfvars`, so CoreDNS resolves `keycloak.lab.local` for Grafana's sign-in.
- Point the lab gateway at it: `uplink.dns` in `config/labs.yml`, then `make gateway`.
- Optionally add `PIHOLE_IP` under `ipAddresses` of the `pihole` certificate, to open the admin UI by address without a warning.
- Allow outbound DNS (TCP/UDP 53) from VLANs 10, 20, 30 and 40 to the Pi-hole only, and from the Pi-hole to its upstream resolvers (`PIHOLE_UPSTREAMS`, Quad9 by default).
- The image tag is pinned (`2026.11.0`).

## Not covered by DNS

- YouTube ads: DNS blocking removes only some of them, because ads and video share YouTube's servers. See [Not managed as code](../docs/Not-managed-as-code.md).
- Clients that use hard-coded DNS (such as DNS over HTTPS in a browser) bypass the Pi-hole.

## Open items

- Choose `PIHOLE_IP`, and back up `etc-pihole/` ([Gaps](../docs/Gaps-and-open-items.md), open items 4 and 17).
