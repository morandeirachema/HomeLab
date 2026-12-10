# Secrets

Nothing secret is committed in plain text. `.gitignore` excludes `tofu/terraform.tfvars`, state files, `*.decrypted.yaml` and age key files.

## Where each secret lives

| Secret | Created by | Stored in | Read by |
|---|---|---|---|
| Proxmox API token | `pveum` on the node | `tofu/terraform.tfvars` (git-ignored) | OpenTofu |
| k3s token | `openssl rand -hex 32` | SOPS file under Ansible group vars | `k3s_server` role |
| age private key | `age-keygen` | `~/.config/sops/age/keys.txt` on the laptop (not in repo) | SOPS |
| `pam-secrets` (PAMv2 master key, API key, DB URL) | You, with `kubectl create secret` | Cluster only | PAMv2 chart |
| `grafana-oauth` (Keycloak client secret) | You | Cluster only (move to SOPS) | Grafana |
| `grafana-admin` | You | Cluster only | Grafana |
| `pve-exporter-credentials` (Proxmox token) | You | Cluster only | PVE exporter |
| Keycloak client secrets | Keycloak | Keycloak, copied to the app | Grafana, Proxmox |
| `PIHOLE_PASSWORD` | You | NAS project `.env` | Pi-hole |

## SOPS

`.sops.yaml` routes files named `*.sops.yaml` and `gitops/**/secret*.yaml` to the age recipient. The recipient is still a placeholder (`REPLACE_WITH_AGE_PUBLIC_KEY`). Replace it with your public key before encrypting anything.

```bash
sops --encrypt --in-place path/to/secret.sops.yaml
sops path/to/secret.sops.yaml    # edit
```

Flux needs SOPS decryption configured on the `Kustomization` that uses the files, with the age private key in a cluster secret. That step isn't in the repo yet.

## Rules

- Never commit `terraform.tfvars`, state, or decrypted secrets.
- Don't put account emails, tokens or API keys in docs or the wiki.
- Rotate anything that was pasted into a chat or a commit.
