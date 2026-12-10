# PAM v2 (lab deployment)

Deploys [PAMv2](https://github.com/morandeirachema/PAMv2) with Flux, using the chart in its repo at tag `v0.1.1`.

> PAMv2 is an alpha, educational project. It has not been audited and is not production-ready. Use it in the lab only, and not with real privileged credentials.

## Before the first reconcile

Create the secret the chart reads (`secret.existingSecret: pam-secrets`). Use values from `pam-server -genkey`, `openssl rand`, and the CNPG app secret. Do not commit these values.

```bash
kubectl create namespace pamv2 --dry-run=client -o yaml | kubectl apply -f -
kubectl -n pamv2 create secret generic pam-secrets \
  --from-literal=PAM_MASTER_KEY=... \
  --from-literal=PAM_API_KEY=... \
  --from-literal=PAM_DATABASE_URL=postgres://pamv2:...@pamv2-pg-rw:5432/pamv2?sslmode=require
```

The `PAM_DATABASE_URL` password comes from the `pamv2-pg-app` secret that CloudNativePG creates. Move this to SOPS once the age key is set up.

## Files

| File | Purpose |
|---|---|
| `source.yaml` | Flux GitRepository, pinned to tag `v0.1.1` |
| `postgres.yaml` | CloudNativePG cluster `pamv2-pg` (2 instances) |
| `release.yaml` | HelmRelease: image digest, persistence, metrics, NetworkPolicy |

## Notes

- The image is pinned by digest, so a re-pushed tag can't change it.
- The NetworkPolicy is on. Egress is limited to the lab subnets.
- No ingress yet. It's reachable only inside the cluster until you add one.
