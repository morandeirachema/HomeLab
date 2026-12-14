# PAM v2 (lab deployment)

Deploys [PAMv2](https://github.com/morandeirachema/PAMv2) with Flux, using the chart in its repo at tag `v0.1.1`.

> PAMv2 is an alpha, educational project. It has not been audited and is not production-ready. Use it in the lab only, and not with real privileged credentials.

## Before the first reconcile

The chart reads its secret from `pam-secrets` (`secret.existingSecret`). It comes from a SOPS-encrypted file in this folder, like every other app secret ([Secrets](../../../docs/Secrets.md#adding-an-app-secret)):

```bash
cp gitops/apps/pam-v2/secrets.example.yaml gitops/apps/pam-v2/secrets.sops.yaml
# edit: PAM_MASTER_KEY (pam-server -genkey), PAM_API_KEY (openssl rand -hex 32), PAM_DATABASE_URL
sops --encrypt --in-place gitops/apps/pam-v2/secrets.sops.yaml
# then uncomment secrets.sops.yaml in kustomization.yaml, commit and push
```

The password in `PAM_DATABASE_URL` is the one CloudNativePG generates in the `pamv2-pg-app` secret, so it only exists after the database's first start: let Flux create `pamv2-pg`, read the password (`kubectl -n pamv2 get secret pamv2-pg-app -o jsonpath='{.data.password}' | base64 -d`), then add the encrypted file. Until then the PAMv2 pod waits for its secret.

## Files

| File | Purpose |
|---|---|
| `namespace.yaml` | Namespace `pamv2` |
| `source.yaml` | Flux GitRepository, pinned to tag `v0.1.1` |
| `postgres.yaml` | CloudNativePG cluster `pamv2-pg` (2 instances, 10 GB). The name matters: the chart's NetworkPolicy selects it |
| `release.yaml` | HelmRelease: image digest, 5 GB persistence, ServiceMonitor, NetworkPolicy |
| `secrets.example.yaml` | Template for `secrets.sops.yaml`; never applied |

## Notes

- The image is pinned by digest, so a re-pushed tag can't change it.
- The NetworkPolicy is on. Egress is limited to the lab subnets (VLANs 10, 20 and 40).
- The database URL uses `sslmode=require`; `verify-full` needs a chart change upstream ([SECURITY.md](../../../SECURITY.md#known-accepted-risks)).
- No ingress yet. It's reachable only inside the cluster until you add one.
