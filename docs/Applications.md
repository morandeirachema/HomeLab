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
| Proxmox exporter | Deployment `pve-exporter` (image 3.12.0) and a ServiceMonitor | Asks pve01 for the whole cluster. Config from the `pve-exporter-credentials` secret (`pve.yml`): user `monitoring@pve`, token `exporter`, created by Ansible `proxmox_access` ([Bootstrap and deploy](Bootstrap-and-deploy.md), step 1.8). It trusts the lab CA through `REQUESTS_CA_BUNDLE`. The path, port 9221 and scrape parameters follow the exporter's defaults; the scrape is unconfirmed until the first deploy |
| Blackbox exporter | HelmRelease, chart `prometheus-blackbox-exporter` `12.1.1` | Probes `https://pve01–03.lab.local:8006`, the Pi-hole, Keycloak and Grafana every minute and checks each served certificate against the lab CA. This is what sees the host certificates, which cert-manager can't |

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

  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cMon fill:#FFE0D6,stroke:#E6522C,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  class pveapi,ne,hosts cPve
  class k8s,pods cK8s
  class bb,prom,am,alloy,loki,graf,kuma cMon
  class tg cExt
```

The Proxmox hosts' own node-exporter (installed by `proxmox_base`) is scraped as job `node-exporter` (`role=proxmox-host`), so the chart's node alerts cover their disks and memory too. Still missing: scrape targets for the Mac mini and the NAS, and a heartbeat that reaches you when the cluster itself is down ([Gaps](Gaps-and-open-items.md), open items 21 and 22). Prometheus and Alertmanager have no login, so they get no ingress: use Grafana or `kubectl port-forward`.

### Alerts

The chart's default rules cover nodes, pods, volumes, kube-state-metrics, Prometheus, Alertmanager and etcd. The defaults for the controller manager, scheduler and kube-proxy are off: k3s runs them inside its own process with metrics on 127.0.0.1, so they'd always look down. etcd is scraped on each k3s VM at port 2381 (k3s `--etcd-expose-metrics`).

`lab-alerts` adds:

| Alert | Fires when | Severity |
|---|---|---|
| `ProxmoxExporterDown` | the exporter can't scrape the cluster through pve01 for 5 minutes (every other `pve_` alert goes quiet then) | critical |
| `ProxmoxHostDown` | a host's node-exporter doesn't answer for 3 minutes; works without the exporter, and names the host | critical |
| `ProxmoxClusterNotQuorate` | the Proxmox cluster loses quorum | critical |
| `ProxmoxNodeOffline` | a Proxmox node is offline for 2 minutes | critical |
| `ProxmoxK3sVMNotRunning` | a VM tagged `k3s` (not a template) is stopped for 5 minutes. `make pam CMD=start` silences it, and k3s-3's other alerts, while the PAM lab runs | critical |
| `ProxmoxStorageUnavailable` | a storage is unavailable for 10 minutes | warning |
| `ProxmoxStorageFilling` / `ProxmoxStorageAlmostFull` | a storage is over 85% for 15 minutes / 95% for 5 minutes | warning / critical |
| `CertificateExpiringSoon` | a cert-manager certificate has under 14 days left (renewal is failing) | warning |
| `LabCAExpiringSoon` | the lab CA has under 120 days left. It would renew itself only at 30 days, so renew it by hand when this fires: `cmctl renew -n cert-manager lab-ca` (keeps the key), or set `renewBefore: 2880h` on `lab-ca` in `issuers.yaml` until it has renewed, then set it back. Then install the new `ca.crt` on every client. The renewal clears the alert | warning |
| `CertificateNotReady` | a certificate isn't ready for 15 minutes | warning |
| `TLSCertificateExpiringSoon` | a certificate an endpoint serves has under 21 days left: for a Proxmox node or the Pi-hole, the renewed copy is waiting to be installed | warning |
| `EndpointProbeFailing` | an HTTPS endpoint fails its probe for 15 minutes | warning |
| `FluxReconciliationFailure` | a Kustomization, HelmRelease, GitRepository or HelmRepository isn't ready for 15 minutes | warning |
| `FluxResourceSuspended` | a Flux resource has been suspended for a day | warning |

The Flux alerts use `gotk_resource_info`, which kube-state-metrics builds from the Flux objects (custom resource state, set in `kube-prometheus-stack.yaml`). The certificate alerts use cert-manager's ServiceMonitor, the endpoint alerts the blackbox exporter's probes. CI checks the rules and runs unit tests on them (`.github/tests/alert-rules.test.yaml`).

**Receiver: Telegram.** Alertmanager sends every alert (except `Watchdog` and `InfoInhibitor`) to one Telegram chat, grouped by alert name and namespace, with resolved notices. Because `Watchdog` goes nowhere, nothing reports a cluster that is down as a whole: Telegram just stays quiet. The bot token and chat ID come from the secret `alertmanager-telegram` (keys `bot-token` and `chat-id`) in the SOPS-encrypted monitoring secrets, read through `bot_token_file` and `chat_id_file`, so neither is in Git in clear text.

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
| `secrets.example.yaml` | Template for `secrets.sops.yaml`: the first admin (`keycloak-bootstrap-admin`) and the OIDC client secrets (`keycloak-client-secrets`) |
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

Its secret, `pam-secrets`, is SOPS-encrypted in `secrets.sops.yaml`. Start from `secrets.example.yaml`, as described in [Secrets](Secrets.md). The database password in it is generated by CloudNativePG, so the secret can only be completed after `pamv2-pg` first starts ([folder README](../gitops/apps/pam-v2/README.md)).

Known gaps:
- `PAM_DATABASE_URL` uses `sslmode=require`. The upstream docs recommend `verify-full`, which needs the CNPG CA mounted.
- No ingress. The service is reachable inside the cluster only.
- The upstream project is alpha and unaudited.
