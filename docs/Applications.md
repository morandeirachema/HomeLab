# Applications

## Monitoring (`gitops/monitoring/`)

Namespace `monitoring`.

| Component | How | Notes |
|---|---|---|
| kube-prometheus-stack | HelmRelease, chart `96.2.1` | Prometheus (15 days or 20 GB retention, 30 GB on local-path; scrapes every ServiceMonitor), Grafana (5 GB, Prometheus and Loki datasources), Alertmanager enabled |
| Grafana sign-in | Keycloak OIDC, client `grafana`; `lab-admins` → Admin, `lab-viewers` → Viewer, others refused | Client secret from the `grafana-oauth` secret. Ingress at `grafana.lab.local` with the lab CA. Grafana trusts the lab CA (`tls_client_ca`) for the token calls, and resolves `keycloak.lab.local` through CoreDNS, so the k3s VMs must use the Pi-hole (`dns_servers`) |
| Loki | HelmRelease, chart `22.0.1` from the `grafana-community` repo | Monolithic mode (`singleBinary`, 1 replica), filesystem storage, TSDB schema v13, 7-day retention (enforced by the compactor), 30 GB. Caches, gateway and canary off to fit the VMs |
| Alloy | HelmRelease, chart `1.16.1` from the `grafana` repo | Reads pod logs through the Kubernetes API and pushes them to Loki. Also receives syslog (RFC 5424 over TCP 1514) from the Proxmox nodes, the lab gateway and the DevOps lab VMs (`make logs`), published on `10.10.20.31` by `alloy-syslog.yaml`; those land as `{job="syslog", host=..., app=...}`. One replica |
| Uptime Kuma | Plain Deployment, PVC 2 GB | Image `louislam/uptime-kuma:2.5.13`. Ingress at `uptime.lab.local` (its own login) |
| Alert rules | PrometheusRule `lab-alerts` (`alert-rules.yaml`) plus the chart's default rules | See [Alerts](#alerts) |
| Proxmox exporter | Deployment `pve-exporter` (image 3.12.0) and a ServiceMonitor | Config from the `pve-exporter-credentials` secret (`pve.yml`). The config path and port are unverified: check the exporter README |

```mermaid
flowchart LR
  subgraph sources["Metrics sources"]
    pveapi["Proxmox API on pve01<br/>via pve-exporter"]
    ne["node-exporter<br/>pve01–03"]
    bb["blackbox exporter<br/>HTTPS and certificate checks"]
    k8s["kubelet · kube-state-metrics (+ Flux)<br/>etcd :2381 · cert-manager · Keycloak"]
  end
  pveapi & ne & bb & k8s --> prom["Prometheus<br/>15 days / 20 GB"]
  prom -- "lab-alerts + chart rules" --> am["Alertmanager"] -- "bot" --> tg(["Telegram"])
  pods["Pod logs"] --> alloy["Alloy"] --> loki["Loki<br/>7 days"]
  hosts["Host journals over syslog<br/>pve01–03 · labgw · DevOps lab VMs"] -- "TCP 10.10.20.31:1514" --> alloy
  prom & loki --> graf["Grafana<br/>Keycloak sign-in"]
  kuma["Uptime Kuma<br/>its own checks and login"]
```

The Proxmox hosts' own node-exporter (installed by `proxmox_base`) is scraped as job `node-exporter` (`role=proxmox-host`), so the chart's node alerts cover their disks and memory too. Still missing: scrape targets for the Mac mini and the NAS. Prometheus and Alertmanager have no login, so they get no ingress: use Grafana or `kubectl port-forward`.

### Alerts

The chart's default rules cover nodes, pods, volumes, kube-state-metrics, Prometheus, Alertmanager and etcd. The defaults for the controller manager, scheduler and kube-proxy are off: k3s runs them inside its own process with metrics on 127.0.0.1, so they'd always look down. etcd is scraped on each k3s VM at port 2381 (k3s `--etcd-expose-metrics`).

`lab-alerts` adds:

| Alert | Fires when | Severity |
|---|---|---|
| `ProxmoxExporterDown` | the exporter can't scrape pve01 for 10 minutes (the other Proxmox alerts go quiet then) | warning |
| `ProxmoxClusterNotQuorate` | the Proxmox cluster loses quorum | critical |
| `ProxmoxNodeOffline` | a Proxmox node is offline for 2 minutes | critical |
| `ProxmoxK3sVMNotRunning` | a VM tagged `k3s` (not a template) is stopped for 5 minutes | critical |
| `ProxmoxStorageUnavailable` | a storage is unavailable for 10 minutes | warning |
| `ProxmoxStorageFilling` / `ProxmoxStorageAlmostFull` | a storage is over 85% / 95% full | warning / critical |
| `CertificateExpiringSoon` | a cert-manager certificate has under 14 days left (renewal is failing) | warning |
| `CertificateNotReady` | a certificate isn't ready for 15 minutes | warning |
| `FluxReconciliationFailure` | a Kustomization, HelmRelease, GitRepository or HelmRepository isn't ready for 15 minutes | warning |
| `FluxResourceSuspended` | a Flux resource has been suspended for a day | info |

The Flux alerts use `gotk_resource_info`, which kube-state-metrics builds from the Flux objects (custom resource state, set in `kube-prometheus-stack.yaml`). The certificate alerts use cert-manager's ServiceMonitor. CI checks the rules and runs unit tests on them (`.github/tests/alert-rules.test.yaml`).

**Receiver: Telegram.** Alertmanager sends every alert (except `Watchdog` and `InfoInhibitor`) to one Telegram chat, grouped by alert name and namespace, with resolved notices. The bot token and chat ID come from the secret `alertmanager-telegram` (keys `bot-token` and `chat-id`) in the SOPS-encrypted monitoring secrets, read through `bot_token_file` and `chat_id_file`, so neither is in Git in clear text.

To set it up:

1. In Telegram, talk to @BotFather, run `/newbot`, and keep the token.
2. Send your new bot a message (or add it to a group), then open `https://api.telegram.org/bot<token>/getUpdates` and read `message.chat.id`. Group IDs are negative.
3. Put both in `monitoring/secrets.sops.yaml` (template: `monitoring/secrets.example.yaml`) and encrypt it.
4. Test after deploying: `kubectl -n monitoring port-forward svc/kube-prometheus-stack-alertmanager 9093` and send a test alert with `amtool alert add test severity=warning --alertmanager.url=http://localhost:9093`.

Alertmanager won't start without the secret, like Grafana without its own.

Check:

```bash
kubectl -n monitoring get pods
kubectl -n monitoring port-forward svc/kube-prometheus-stack-grafana 3000:80
```

## Keycloak (`gitops/apps/keycloak/`)

Namespace `keycloak`.

| File | Purpose |
|---|---|
| `postgres.yaml` | CloudNativePG cluster `keycloak-db`, 2 instances, 10 GB, database and owner `keycloak` |
| `certificate.yaml` | `keycloak-tls` for `keycloak.lab.local`, signed by `lab-ca` |
| `keycloak.yaml` | `Keycloak` CR (`k8s.keycloak.org/v2alpha1`), 2 instances (1 GiB request, 1.5 GiB limit each), Postgres from the `keycloak-db-app` secret, TLS from `keycloak-tls`, metrics on (the operator creates a ServiceMonitor) |
| `ingressroute.yaml` | Traefik `IngressRoute` for `keycloak.lab.local` and a `ServersTransport` that checks Keycloak's certificate against the lab CA |
| `realm-lab.yaml` | `KeycloakRealmImport` for realm `lab`: groups `lab-admins` and `lab-viewers`, a `groups` claim, and the `grafana` and `proxmox` clients. Client secrets come from `keycloak-client-secrets` through import placeholders |

Notes:
- The realm import only creates a realm that doesn't exist. Later changes need the admin console, or a tool such as `keycloak-config-cli`.
- The client secrets are generated by you and stored with SOPS (see [Secrets](Secrets.md)); the realm import puts them into Keycloak.
- Setup, group-to-role mapping and hands-on exercises: [Keycloak lab](Keycloak-lab.md).
- The `keycloak` namespace is created with the operator (`infrastructure/controllers/keycloak-operator/`). The operator's default Ingress is off (`ingress.enabled: false`); Traefik publishes `keycloak.lab.local` through `ingressroute.yaml`.
- Proxmox redirect URIs allow `https://pve01–03.lab.local:8006`. Open Proxmox by name, not by IP, to sign in with Keycloak.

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
