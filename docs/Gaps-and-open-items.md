# Gaps and open items

Ordered by how much each one blocks a first deploy.

## Blocks the first deploy

1. **Secrets not created.** k3s token, `lan_nic` per host, `pam-secrets`, `grafana-oauth`, `grafana-admin`, `pve-exporter-credentials`, the Keycloak client secrets, the age key.
2. **Age public key placeholder** in `.sops.yaml`.
3. **Hardware facts unknown:** disk sizes, and the NIC names on each node.
4. **Flux not bootstrapped.** Nothing has reconciled in a live cluster.
5. **Pinned versions unverified** for cert-manager, Loki, OpenTofu and kubeconform. See [Versions](Versions.md).

## Affects reliability or safety

6. **Backups.** Proxmox Backup Server isn't set up. CloudNativePG has no backup target. The Pi-hole data isn't backed up.
7. **Terraform state is local.** Losing the laptop loses the state.
8. **Proxmox HA not configured.** VMs don't move when a node fails. k3s survives one node down. Two nodes down loses quorum.
9. **No UPS.** A power cut takes down all three nodes at once.
10. **Ollama has no authentication.** The bind address is limited, but the firewall rule is manual.
11. **Pi-hole is a single point of failure** for DNS.
12. **Alerting is not configured.** No alert rules, no receivers.
13. **Keycloak has no ingress.** The service is HTTPS and needs a Traefik ServersTransport.
14. **Grafana OIDC client secret** isn't in SOPS yet.
15. **PAMv2 database** uses `sslmode=require`, not `verify-full`.

## Housekeeping

16. Pi-hole image and Uptime Kuma use tags that aren't pinned.
17. The Keycloak realm import doesn't update existing realms.
18. The Mac mini's DHCP reservation and the NAS's static address aren't set.
19. The documentation lives in `docs/` in the repo. The GitHub wiki was dropped in favour of this folder.
20. Wallix is deferred. Where it will run is undecided. See [Deferred: Wallix](Deferred-Wallix.md).

## Found in the latest audit

21. **No Flux ordering.** `gitops/clusters/lab` is applied as one Flux Kustomization, with no `dependsOn`. Apps that need CRDs from infrastructure (ClusterIssuer, MetalLB pool, Keycloak CR, HelmReleases) fail until those CRDs exist, then retry. Split it into infrastructure, monitoring and apps Kustomizations, with `dependsOn` between them.
22. **The API VIP `10.10.20.20` isn't served by anything.** The k3s config only adds it as a TLS SAN. Add kube-vip or keepalived, or the API has no failover address.
23. **Undefined Secrets are only documented.** `grafana-admin`, `grafana-oauth`, `pve-exporter-credentials`, and `pam-secrets` have no SOPS file, and Flux has no decryption configured.
24. **Pi-hole env var names unverified.** `FTLCONF_webserver_api_password` and `FTLCONF_dns_listeningMode` came from memory and the research snippets, not the Pi-hole docs. Check them against the v6 docs before the first deploy.
25. **Chart pins still floating.** `cert-manager 1.x`, `loki 6.x`, `prometheus-pve-exporter *`, `pihole latest`. Only the MetalLB, CNPG and kube-prometheus-stack pins are close to exact.
26. **Two CI warning groups** (Node 20 deprecation for `actions/checkout@v4` and `setup-opentofu@v1`; yamllint line length in the vendored Keycloak manifests). Both are warnings, not failures.

