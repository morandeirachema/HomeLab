# Gaps and open items

Status after the latest fix pass. **Fixed** means the repo now handles it. **Open** means it needs your input or a live cluster to finish.

## Fixed in the repo

| # | Gap | What changed |
|---|---|---|
| 1 | Secrets not created | Encrypted per-app secret files (SOPS) with templates; the k3s token and keepalived password are in encrypted group vars |
| 2 | `.sops.yaml` placeholder | Still a placeholder until you generate the age key (see open items) |
| 4 | Flux ordering | Four Flux Kustomizations with `dependsOn`: controllers → configs → monitoring and apps |
| 5 | Versions unverified | cert-manager `v1.21.3`, Loki `18.7.6` (community chart), PVE exporter image `3.12.0`, checkout `v5` |
| 13 | Keycloak had no ingress | Still open (see below); the TLS certificate is in place |
| 22 | API VIP not served | keepalived role holds `10.10.20.20` on VLAN 20, with an API health check |
| 23 | Secrets only documented | Decryption wired on the monitoring and apps Kustomizations (`sops-age`); templates in each folder |
| 24 | Pi-hole env vars unverified | `FTLCONF_webserver_api_password` and the `FTLCONF_<section>_<key>` format are confirmed by Pi-hole's docs. `FTLCONF_dns_hosts` isn't confirmed in the docs (see open items) |
| 26 | CI warnings | `actions/checkout` moved to `v5`; yamllint skips the vendored Keycloak manifests |
| — | Ansible safety | `proxmox_base` and `k3s_server` refuse placeholder values; `host_vars` example added |
| — | Keycloak namespace order | The namespace is created with the operator, so it exists before anything else in `keycloak` |

## Security audit (latest pass)

Fixed: k3s binary downloaded with a pinned SHA-256; `--secrets-encryption` on; kubeconfig mode 0600; kubeconform download checked against the release CHECKSUMS; GitHub Actions pinned to commit SHAs with Dependabot; ECDSA leaf certificates and a 5-year lab CA; `keycloak-initial-admin` added (the Keycloak CR had no admin); pod `securityContext` on the exporter and Uptime Kuma; `.gitignore` covers `.env`, kubeconfigs and keys; the Proxmox token is no longer `--privsep 0`; `SECURITY.md` added.

Still open (see `SECURITY.md` for the accepted risks):
- Proxmox API TLS not verified (`pve_insecure = true`, exporter `verify_ssl: false`): install a lab-CA certificate on each node, then turn verification on.
- The k3s install script (`get.k3s.io`) is downloaded without a checksum; the binary is verified.
- `pip install` in CI has no pinned versions.
- The Terraform lock file isn't committed yet; commit `tofu/.terraform.lock.hcl` after the first `tofu init`.
- Pi-hole admin over HTTP; Ollama with no auth; PAMv2 `sslmode=require`; VRRP PASS auth.
- `runAsNonRoot` for the exporter, once the image's user is confirmed.
- Pi-hole and Uptime Kuma image tags, as listed above.

## Open

Needs you:
1. **Hardware facts:** disk sizes on the S12 and S13 Pro, and the NIC name on each node (`host_vars/<node>.yml`).
2. **Age key:** generate it, put the public key in `.sops.yaml`, create the `sops-age` secret in `flux-system`.
3. **Secrets:** encrypt `monitoring/secrets.sops.yaml` and `apps/pam-v2/secrets.sops.yaml`, then list them in their kustomizations. Keycloak client secrets go in the Grafana and PAM files.
4. **NAS:** a static address for Pi-hole (`PIHOLE_IP`), and the Pi-hole password in the NAS `.env`.
5. **UPS:** losing two Proxmox nodes loses quorum.

Needs a live cluster or a check against upstream:
6. **Flux not bootstrapped.** Nothing has reconciled. The dependsOn order and the CRD waits are untested.
7. **Loki repo URL** `https://grafana-community.github.io/helm-charts`: not checked against the chart index.
8. **PVE exporter config:** the `--config.file` path, the port 9221, and the ServiceMonitor `params` are from memory. Check the exporter's README.
9. **Pi-hole `FTLCONF_dns_hosts`:** not in Pi-hole's docs. Confirm the records load after the first deploy; if not, add the records in the web UI.
10. **Pi-hole image** `latest`: find a full tag on Docker Hub and pin it.
11. **Uptime Kuma** `:1`: pin a full tag.
12. **`setup-opentofu@v1`:** the Node 20 warning remains. Check the action's releases for a Node 24 version.
13. **Keycloak ingress:** the service is HTTPS, so it needs a Traefik ServersTransport before `keycloak.lab.local` can route to it.
14. **PAMv2 database:** `sslmode=require`; upstream recommends `verify-full`, which needs the CNPG CA mounted.

Not built:
15. **Backups:** Proxmox Backup Server, CloudNativePG backup target, and the Pi-hole data.
16. **Terraform state is local.** A remote backend is needed before sharing the repo.
17. **Proxmox HA:** not configured, so VMs don't move when a node fails.
18. **Alert rules and receivers** for Alertmanager.
19. **Wallix** is deferred. See [Deferred: Wallix](Deferred-Wallix.md).
