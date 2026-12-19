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
│     ├─ host-certificates.yaml   one-year certificates for pve01–03 and the Pi-hole
│     └─ metallb-pool.yaml        pools services (10.10.20.30) and collector (10.10.20.31), L2Advertisement
├─ monitoring/                    kube-prometheus-stack, alert rules, Loki (community chart), Alloy and its syslog Service,
│                                 Uptime Kuma, PVE exporter, blackbox exporter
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

  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cMon fill:#FFE0D6,stroke:#E6522C,color:#1F2328
  classDef cApp fill:#E3DCF7,stroke:#6E56CF,color:#1F2328
  classDef cSec fill:#FFF3BF,stroke:#BF8700,color:#1F2328
  class git cExt
  class fs,ic,cfg cK8s
  class mon cMon
  class apps cApp
  class age cSec
```

| Name | Path | Depends on | Decryption |
|---|---|---|---|
| `infra-controllers` | `gitops/infrastructure/controllers` | — | no |
| `infra-configs` | `gitops/infrastructure/configs` | `infra-controllers` | no |
| `monitoring` | `gitops/monitoring` | `infra-configs` | SOPS (`sops-age`) |
| `apps` | `gitops/apps` | `infra-configs` | SOPS (`sops-age`) |

`infra-controllers` waits for its HelmReleases to be ready before the dependent layers start, so CRD-based resources don't fail on the first pass. `infra-configs` waits too, so the `lab-ca` issuer is ready before `monitoring` and `apps` ask it for certificates.

The `monitoring` and `apps` layers apply nothing secret until their `secrets.sops.yaml` files exist and are listed in each `kustomization.yaml` (the line is there, commented out): see [Secrets](Secrets.md).

The Prometheus Operator CRDs (ServiceMonitor and others) come from `prometheus-operator-crds` in `infra-controllers`, not from kube-prometheus-stack (`crds.enabled: false`). A Kustomization fails as a whole when one object's kind is unknown, so the ServiceMonitors in `monitoring` and `apps` need those CRDs to exist first. Keep the CRDs chart's operator version in step with kube-prometheus-stack's.

## Infrastructure services

**cert-manager.** Installs the CRDs. Used by the lab CA and by ingress annotations.

**Lab CA.** `configs/issuers.yaml` makes a self-signed issuer, signs a CA certificate (`lab-ca`, ECDSA P-256), and exposes a `lab-ca` ClusterIssuer for `*.lab.local`. Export the CA from the `lab-ca-secret` in the `cert-manager` namespace and install it on the devices that open these names. The CA lasts 5 years; the certificates it signs last 90 days by default and renew on their own.

**Host certificates.** `configs/host-certificates.yaml` issues one-year certificates for the Proxmox nodes and the Pi-hole. They are used outside the cluster, so each renewal has to be copied to its host ([Bootstrap and deploy](Bootstrap-and-deploy.md#8-host-certificates)).

**CloudNativePG.** The operator for PostgreSQL clusters. The apps declare `Cluster` resources. Backups aren't configured (see [Gaps](Gaps-and-open-items.md)).

**MetalLB.** Layer 2 mode, two pools. `services` (`10.10.20.30/32`) gives Traefik its LoadBalancer IP. `collector` (`10.10.20.31/32`, `autoAssign: false`) is handed out only to the Service that asks for it, Alloy's syslog listener, so Traefik always keeps .30. Both must be on VLAN 20: Layer 2 mode answers ARP only on a network the nodes are on, and the k3s VMs have one NIC, on VLAN 20. Keep both addresses outside the DHCP range.

**Keycloak operator.** Vendored from the upstream `keycloak-k8s-resources` repo at 26.6.4, namespace `keycloak`. To upgrade, download the new release files into the folder and update the version comments together.

## Ingress, TLS and the API VIP

- Ingress class: `traefik` (k3s default), on the MetalLB VIP `10.10.20.30`.
- Published: `grafana.lab.local`, `uptime.lab.local` (Ingress) and `keycloak.lab.local` (Traefik IngressRoute that re-encrypts to Keycloak's HTTPS port; the operator's own Ingress is off). Prometheus, Alertmanager and Loki have no login and stay inside the cluster.
- Names: `*.lab.local`, resolved by Pi-hole (see [DNS (Pi-hole)](DNS-Pi-hole.md)).
- TLS: cert-manager annotation `cert-manager.io/cluster-issuer: lab-ca`.
- Not HTTP: the log collector, Alloy's syslog listener on `10.10.20.31:1514` (TCP), a LoadBalancer Service of its own ([Applications](Applications.md)).
- Kubernetes API VIP `10.10.20.20`: held by keepalived on the three k3s servers (VRRP on VLAN 20). A health check on `/readyz` (with k3s's admin client certificate, since k3s turns anonymous auth off) moves the VIP when an API server isn't ready. See [Infrastructure](Infrastructure-tofu-ansible.md).

## Replacing a k3s server

The first server in the inventory (k3s-1) starts with `--cluster-init`, the others with `--server` pointing at it. Once a server has etcd data both flags are ignored, so restarts are safe. A server rebuilt with an empty disk is different: k3s-1 would start a new, empty one-member cluster. To replace one (k3s-1 shown; for k3s-2 or k3s-3 skip the `-e`):

1. From a working server, remove the old member: `kubectl delete node k3s-1` (k3s removes its etcd member too). The other two keep quorum.
2. Rebuild the VM: `cd tofu && tofu apply -replace='proxmox_virtual_environment_vm.k3s["k3s-1"]'`, then accept its new host key (`ssh-keygen -R 10.10.20.21`, then `ssh debian@10.10.20.21 true`).
3. Join it to a running server: `cd ansible && ansible-playbook site.yml --limit k3s-1 -e k3s_server_init_host=k3s-2`.
4. Check `kubectl get nodes` and `kubectl -n kube-system get pods`. Later runs without `-e` are fine: the node now has etcd data.

keepalived gives k3s-1 the API address back only once its `/readyz` check passes, so the rebuilt node takes it after it has joined.

## Upgrading

1. Change the version in the relevant `HelmRelease` or vendored folder.
2. Commit and push. CI validates the manifests.
3. Flux applies the change. Check with `flux get kustomizations` and `flux get helmreleases -A`.

Keep chart pins exact. Ranges like `87.x` float to new minor releases. When you bump kube-prometheus-stack, bump `prometheus-operator-crds` to the release with the same operator version.
