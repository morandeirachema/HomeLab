# Secrets

Secrets are encrypted with SOPS and age, and committed as encrypted files. Flux decrypts them with the `sops-age` secret in `flux-system`. Plain-text secrets are never committed. `.gitignore` excludes `tofu/terraform.tfvars`, state files, `*.decrypted.yaml` and age key files.

## Where each secret lives

| Secret | Created by | Stored in | Read by |
|---|---|---|---|
| Proxmox API token | `pveum` on the node | `tofu/terraform.tfvars` (git-ignored) | OpenTofu |
| k3s token, keepalived password | you | SOPS file under `ansible/group_vars/k3s_servers/` (encrypted) | Ansible roles |
| `lan_nic` per Proxmox host | you | `ansible/host_vars/<node>.yml` (plain; not secret) | `proxmox_base` |
| age private key | `age-keygen` | `~/.config/sops/age/keys.txt` on the laptop; copied to the cluster as `sops-age` | SOPS, Flux |
| `grafana-admin`, `grafana-oauth`, `pve-exporter-credentials` | you | `gitops/monitoring/secrets.sops.yaml` (encrypted) | Grafana, PVE exporter |
| `pam-secrets` (PAMv2 keys and DB URL) | you | `gitops/apps/pam-v2/secrets.sops.yaml` (encrypted) | PAMv2 chart |
| `keycloak-initial-admin` (first Keycloak admin) | you | `gitops/apps/keycloak/secrets.sops.yaml` (encrypted) | Keycloak operator |
| `keycloak-db-app`, `pamv2-pg-app` | CloudNativePG | cluster only (generated) | Keycloak, PAMv2 |
| `keycloak-tls`, `grafana-tls`, `lab-ca-secret` | cert-manager | cluster only (generated) | ingress, Keycloak |
| Keycloak client secrets | Keycloak | copied into the SOPS files above | Grafana, Proxmox |
| `PIHOLE_PASSWORD` | you | NAS project `.env` | Pi-hole |

## Setup, once

1. Generate the age key: `age-keygen -o ~/.config/sops/age/keys.txt`. Put the **public** key in `.sops.yaml`, replacing `REPLACE_WITH_AGE_PUBLIC_KEY`.
2. Create the decryption secret in the cluster, from the private key file:

   ```bash
   kubectl -n flux-system create secret generic sops-age \
     --from-file=age.agekey=$HOME/.config/sops/age/keys.txt
   ```

3. Encrypt the Ansible group vars that hold the k3s token and keepalived password, and use the same key for the Ansible run.

## Adding an app secret

Each folder with secrets has a `secrets.example.yaml` template. It isn't listed in `kustomization.yaml`, so it's never applied.

```bash
cp gitops/monitoring/secrets.example.yaml gitops/monitoring/secrets.sops.yaml
# edit: replace every REPLACE_ME value
sops --encrypt --in-place gitops/monitoring/secrets.sops.yaml
# then add the file to gitops/monitoring/kustomization.yaml, commit and push
```

Do the same for `gitops/apps/pam-v2/`. Keep the encrypted file and delete the plain copy.

## Rules

- Never commit a plain-text secret, `terraform.tfvars`, state, or the age private key.
- Don't put account emails, tokens or API keys in docs.
- Rotate anything that was pasted into a chat or a commit.
