# Applications

## Monitoring (`gitops/monitoring/`)

Namespace `monitoring`.

| Component | How | Notes |
|---|---|---|
| kube-prometheus-stack | HelmRelease, chart `87.x` | Prometheus (15 days or 20 GB retention, 30 GB on local-path), Grafana (5 GB), Alertmanager enabled |
| Grafana sign-in | Keycloak OIDC, client `grafana` | Client secret from the `grafana-oauth` secret. Ingress at `grafana.lab.local` with the lab CA |
| Loki | HelmRelease, chart `18.7.6` from the `grafana-community` repo (unverified URL) | Monolithic mode, filesystem storage, 7-day retention, 30 GB |
| Uptime Kuma | Plain Deployment, PVC 2 GB | Image `louislam/uptime-kuma:1`, pin a tag. Served on port 3001 inside the cluster |
| Proxmox exporter | Deployment `pve-exporter` (image 3.12.0) and a ServiceMonitor | Config from the `pve-exporter-credentials` secret (`pve.yml`). The config path and port are unverified: check the exporter README |

Still missing: alert rules, Alertmanager receivers, scrape targets for the Mac mini and the NAS, and an ingress for Prometheus and Alertmanager.

Check:

```bash
kubectl -n monitoring get pods
kubectl -n monitoring port-forward svc/kube-prometheus-stack-grafana 3000:80
```

## Keycloak (`gitops/apps/keycloak/`)

Namespace `keycloak`.

| File | Purpose |
|---|---|
| `namespace.yaml` | The namespace |
| `postgres.yaml` | CloudNativePG cluster `keycloak-db`, 2 instances, 10 GB, database and owner `keycloak` |
| `certificate.yaml` | `keycloak-tls` for `keycloak.lab.local`, signed by `lab-ca` |
| `keycloak.yaml` | `Keycloak` CR (`k8s.keycloak.org/v2alpha1`), 2 instances, Postgres from the `keycloak-db-app` secret, TLS from `keycloak-tls` |
| `realm-lab.yaml` | `KeycloakRealmImport` for realm `lab`, with the `grafana` and `proxmox` clients |

Notes:
- The realm import only creates a realm that doesn't exist. Later changes need the admin console, or a tool such as `keycloak-config-cli`.
- The `grafana` and `proxmox` clients have no secrets in Git. Create them in Keycloak and store the secrets (see [Secrets](Secrets.md)).
- No ingress yet. The Keycloak service speaks HTTPS, so it needs a Traefik ServersTransport before it can be published at `keycloak.lab.local`.
- Redirect URIs include `https://10.10.10.11:8006/*` for Proxmox's own sign-in. Adjust it if Proxmox uses another name.

## PAM v2 (`gitops/apps/pam-v2/`)

Namespace `pamv2`. [PAMv2](https://github.com/morandeirachema/PAMv2) is your public project, currently an alpha for learning. Don't use it with real privileged credentials.

| File | Purpose |
|---|---|
| `source.yaml` | Flux `GitRepository` for `morandeirachema/PAMv2` at tag `v0.1.1` |
| `postgres.yaml` | CloudNativePG cluster `pamv2-pg`. The name matters: the chart's NetworkPolicy selects it |
| `release.yaml` | HelmRelease from `deploy/helm/pamv2`: image pinned by digest, 5 GB persistence, ServiceMonitor, NetworkPolicy on (egress to the lab subnets), recording required |
| `namespace.yaml` | The namespace |

Its secret, `pam-secrets`, is SOPS-encrypted in `secrets.sops.yaml`. Start from `secrets.example.yaml`, as described in [Secrets](Secrets.md).

Known gaps:
- `PAM_DATABASE_URL` uses `sslmode=require`. The upstream docs recommend `verify-full`, which needs the CNPG CA mounted.
- No ingress. The service is reachable inside the cluster only.
- The upstream project is alpha and unaudited.
