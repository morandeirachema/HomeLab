# Kubernetes and GitOps

Flux reconciles `gitops/clusters/lab`. That folder includes four kustomizations: infrastructure, monitoring, the Keycloak app and the PAM v2 app.

## Layout

```
gitops/
├─ clusters/lab/kustomization.yaml     entry point for Flux
├─ infrastructure/                     platform services
│  ├─ kustomization.yaml
│  ├─ sources.yaml                     HelmRepositories: prometheus-community, grafana, cnpg, jetstack, metallb
│  ├─ cert-manager.yaml                cert-manager HelmRelease (CRDs on)
│  ├─ issuers.yaml                     selfsigned bootstrap → lab-ca Certificate → lab-ca ClusterIssuer
│  ├─ cnpg.yaml                        CloudNativePG operator HelmRelease
│  ├─ metallb.yaml                     MetalLB HelmRelease, pool 10.10.30.30/32, L2Advertisement
│  └─ keycloak-operator/               Keycloak 26.6.4 operator, vendored (CRDs, RBAC, deployment)
├─ monitoring/                         see Applications
├─ apps/keycloak/                      see Applications
└─ apps/pam-v2/                        see Applications
```

## Infrastructure services

**cert-manager.** Installs the CRDs. Used by the lab CA and by ingress annotations.

**Lab CA.** `issuers.yaml` makes a self-signed issuer, signs a CA certificate (`lab-ca`, ECDSA P-256), and exposes a `lab-ca` ClusterIssuer for `*.lab.local`. Export the CA certificate from the `lab-ca-secret` in the `cert-manager` namespace and install it on the devices that open these names.

**CloudNativePG.** The operator for PostgreSQL clusters. The apps declare `Cluster` resources. Backups aren't configured (see [Gaps](Gaps-and-open-items.md)).

**MetalLB.** Layer 2 mode, one address pool (`10.10.30.30/32`) on VLAN 30. Traefik (built into k3s) takes that address as its LoadBalancer IP. Keep the address outside the DHCP range.

**Keycloak operator.** The 26.6.4 files are vendored from the upstream `keycloak-k8s-resources` repo, with the namespace set to `keycloak`. To upgrade, download the new release files into the folder and update the version comments together.

## Ingress and names

- Ingress class: `traefik` (k3s default), on the MetalLB VIP.
- Names: `*.lab.local`, resolved by the Pi-hole (see [DNS (Pi-hole)](DNS-Pi-hole.md)).
- TLS: cert-manager annotation `cert-manager.io/cluster-issuer: lab-ca`.

## Upgrading

1. Change the version in the relevant `HelmRelease` or vendored folder.
2. Commit and push. CI validates the manifests.
3. Flux applies the change. Check with `flux get helmreleases -A`.

Keep chart and operator pins exact before the first deploy. Ranges like `87.x` float to new minor releases.
