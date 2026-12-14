# Kubernetes and GitOps

Flux bootstraps on `gitops/clusters/lab`. That folder holds four Flux Kustomizations, applied in dependency order. It has no `kustomization.yaml` on purpose: Flux then generates one that also includes the `flux-system/` folder `flux bootstrap` writes there, so Flux keeps managing itself.

```
infra-controllers  ──►  infra-configs  ──►  monitoring
                                        └─►  apps
```

## Layout

```
gitops/
├─ clusters/lab/
│  ├─ flux-system/                written by `flux bootstrap` (not in Git until then)
│  └─ flux-kustomizations.yaml    the four Flux Kustomizations below
├─ infrastructure/
│  ├─ controllers/                installs operators and CRDs
│  │  ├─ sources.yaml             HelmRepositories: prometheus-community, grafana-community, grafana, cnpg, jetstack, metallb
│  │  ├─ prometheus-operator-crds.yaml  ServiceMonitor and other Prometheus CRDs, chart 33.0.2
│  │  ├─ cert-manager.yaml        cert-manager v1.21.3 (CRDs on)
│  │  ├─ cnpg.yaml                CloudNativePG operator, chart 0.30.0
│  │  ├─ metallb.yaml             MetalLB controller, chart 0.16.2
│  │  └─ keycloak-operator/       Keycloak 26.6.4 operator, vendored (namespace, CRDs, RBAC, deployment)
│  └─ configs/                    needs the CRDs above
│     ├─ issuers.yaml             lab CA: selfsigned → lab-ca Certificate → lab-ca ClusterIssuer
│     └─ metallb-pool.yaml        IPAddressPool 10.10.20.30/32 and L2Advertisement
├─ monitoring/                    kube-prometheus-stack, alert rules, Loki (community chart), Alloy, Uptime Kuma, PVE exporter
└─ apps/                          Keycloak, PAM v2 (each folder has its own secrets.example.yaml template)
```

## Flux Kustomizations

```mermaid
flowchart LR
  git[("GitHub<br/>gitops/clusters/lab")] --> fs["flux-system<br/>(bootstrap)"]
  fs --> ic["infra-controllers<br/>cert-manager · CloudNativePG · MetalLB<br/>Prometheus Operator CRDs · Keycloak operator"]
  ic -- "waits for Ready" --> cfg["infra-configs<br/>lab CA issuer · MetalLB pool<br/>host certificates"]
  cfg -- "waits for Ready" --> mon["monitoring<br/>(SOPS)"]
  cfg -- "waits for Ready" --> apps["apps<br/>Keycloak · PAM v2 (SOPS)"]
  age{{"sops-age secret"}} -. "decrypts" .-> mon & apps
```

| Name | Path | Depends on | Decryption |
|---|---|---|---|
| `infra-controllers` | `gitops/infrastructure/controllers` | — | no |
| `infra-configs` | `gitops/infrastructure/configs` | `infra-controllers` | no |
| `monitoring` | `gitops/monitoring` | `infra-configs` | SOPS (`sops-age`) |
| `apps` | `gitops/apps` | `infra-configs` | SOPS (`sops-age`) |

`infra-controllers` waits for its HelmReleases to be ready before the dependent layers start, so CRD-based resources don't fail on the first pass.

The Prometheus Operator CRDs (ServiceMonitor and others) come from `prometheus-operator-crds` in `infra-controllers`, not from kube-prometheus-stack (`crds.enabled: false`). A Kustomization fails as a whole when one object's kind is unknown, so the ServiceMonitors in `monitoring` and `apps` need those CRDs to exist first. Keep the CRDs chart's operator version in step with kube-prometheus-stack's.

## Infrastructure services

**cert-manager.** Installs the CRDs. Used by the lab CA and by ingress annotations.

**Lab CA.** `configs/issuers.yaml` makes a self-signed issuer, signs a CA certificate (`lab-ca`, ECDSA P-256), and exposes a `lab-ca` ClusterIssuer for `*.lab.local`. Export the CA from the `lab-ca-secret` in the `cert-manager` namespace and install it on the devices that open these names.

**CloudNativePG.** The operator for PostgreSQL clusters. The apps declare `Cluster` resources. Backups aren't configured (see [Gaps](Gaps-and-open-items.md)).

**MetalLB.** Layer 2 mode. The pool `services` (`10.10.20.30/32`, VLAN 20) gives Traefik its LoadBalancer IP. It must be on VLAN 20: Layer 2 mode answers ARP only on a network the nodes are on, and the k3s VMs have one NIC, on VLAN 20. Keep the address outside the DHCP range.

**Keycloak operator.** Vendored from the upstream `keycloak-k8s-resources` repo at 26.6.4, namespace `keycloak`. To upgrade, download the new release files into the folder and update the version comments together.

## Ingress, TLS and the API VIP

- Ingress class: `traefik` (k3s default), on the MetalLB VIP `10.10.20.30`.
- Published: `grafana.lab.local`, `uptime.lab.local` (Ingress) and `keycloak.lab.local` (Traefik IngressRoute that re-encrypts to Keycloak's HTTPS port; the operator's own Ingress is off). Prometheus, Alertmanager and Loki have no login and stay inside the cluster.
- Names: `*.lab.local`, resolved by Pi-hole (see [DNS (Pi-hole)](DNS-Pi-hole.md)).
- TLS: cert-manager annotation `cert-manager.io/cluster-issuer: lab-ca`.
- Kubernetes API VIP `10.10.20.20`: held by keepalived on the three k3s servers (VRRP on VLAN 20). A health check on `/ping` (k3s's unauthenticated endpoint; `/healthz` needs credentials because k3s turns anonymous auth off) moves the VIP when an API server fails. See [Infrastructure](Infrastructure-tofu-ansible.md).

## Upgrading

1. Change the version in the relevant `HelmRelease` or vendored folder.
2. Commit and push. CI validates the manifests.
3. Flux applies the change. Check with `flux get kustomizations` and `flux get helmreleases -A`.

Keep chart pins exact. Ranges like `87.x` float to new minor releases. When you bump kube-prometheus-stack, bump `prometheus-operator-crds` to the release with the same operator version.
