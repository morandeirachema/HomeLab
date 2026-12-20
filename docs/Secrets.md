# Secrets

Secrets are encrypted with SOPS and age, and committed as encrypted files. Flux decrypts them with the `sops-age` secret in `flux-system`. Plain-text secrets are never committed. `.gitignore` excludes both OpenTofu stacks' `terraform.tfvars` and state, `*.decrypted.yaml`, age key files, `.env` files, kubeconfigs, `*.pem` and `*.key`, and the fetched host certificates (`ansible/lab-tls/`, `dns/tls/`). None of the encrypted files exists yet: each is created from its template, as below.

## Where each secret lives

| Secret | Created by | Stored in | Read by |
|---|---|---|---|
| k3s token, keepalived password | you | `ansible/group_vars/k3s_servers/secrets.sops.yaml` (encrypted; template `secrets.sops.yaml.example`) | Ansible, through the `community.sops` vars plugin |
| `lan_nic` (`nic0`, overridable per host) | the naming convention | `ansible/group_vars/proxmox/main.yml`, `ansible/host_vars/<node>.yml` (plain; not secret) | `proxmox_base` |
| age private key | `age-keygen` | `~/.config/sops/age/keys.txt` on the Mac mini (the control node; for now the only machine with the key); copied to the cluster as `sops-age` | SOPS, Flux |
| `grafana-admin`, `grafana-oauth`, `pve-exporter-credentials`, `alertmanager-telegram` (bot token, chat ID) | you (the bot token from @BotFather) | `gitops/monitoring/secrets.sops.yaml` (encrypted) | Grafana, PVE exporter, Alertmanager |
| Proxmox exporter token `monitoring@pve!exporter` (PVEAuditor) | Ansible `proxmox_access` (`make access`), which writes the secret once to `~/.config/proxmox-cluster/pve-exporter-token`; Proxmox shows it only then | inside `pve-exporter-credentials` (`token_value`) in `gitops/monitoring/secrets.sops.yaml` | PVE exporter |
| `pam-secrets` (PAMv2 keys and DB URL) | you; the database password is the one CloudNativePG generates (`pamv2-pg-app`) | `gitops/apps/pam-v2/secrets.sops.yaml` (encrypted) | PAMv2 chart |
| `keycloak-bootstrap-admin` (first Keycloak admin) | you | `gitops/apps/keycloak/secrets.sops.yaml` (encrypted) | Keycloak operator |
| `keycloak-db-app`, `pamv2-pg-app` | CloudNativePG | cluster only (generated) | Keycloak, PAMv2 |
| `keycloak-tls`, `grafana-tls`, `uptime-kuma-tls`, `lab-ca-secret` | cert-manager | cluster only (generated) | ingress, Keycloak, Traefik (lab CA for the Keycloak backend), Grafana (lab CA) |
| `keycloak-client-secrets` (OIDC client secrets `grafana`, `proxmox`) | you (`openssl rand -hex 32`) | `gitops/apps/keycloak/secrets.sops.yaml`; the same values in `grafana-oauth` and `ansible/group_vars/proxmox/secrets.sops.yaml` (`pve_oidc_client_secret`) | Keycloak (realm import), Grafana, Proxmox |
| OpenTofu API token `tofu@pve!tofu` | Ansible `proxmox_access` (Proxmox shows it once) | `~/.config/proxmox-cluster/tofu-api-token` (0600); for the platform stack also `tofu/terraform.tfvars` (git-ignored) | OpenTofu: the platform reads `pve_api_token`, the labs' `make` targets export the file as `PROXMOX_VE_API_TOKEN` |
| Host certificates (`pve01–03-tls`, `pihole-tls`) | cert-manager | cluster; copies in `ansible/lab-tls/` (git-ignored) and on the hosts | pveproxy, Pi-hole |
| `PIHOLE_PASSWORD` | you | NAS project `.env` | Pi-hole |
| Forgejo admin password (`labadmin`) | Ansible `forgejo` role (random, once) | `~/.config/proxmox-cluster/forgejo-admin-password` (0600) | you |
| Practice k3s kubeconfig, its Grafana password | Ansible `devops_k3s` role | `~/.config/proxmox-cluster/devops-kubeconfig`, `devops-grafana-admin-password` (0600) | you, the forge's CI (as a repository secret) |
| Tailscale auth key | you (one-off key from the admin console) | your shell's `TS_AUTHKEY`, never stored | `make remote`, first join only |
| Second brain: NAS share and user | you | `~/Notes/brain.config.json` on the Mac mini (never in this repo; the shipped `brain/_brain/config.json` is public) | the brain's backup |
| Second brain: backup passphrase | you (`./brain backup --set-passphrase`) | the macOS login keychain, and your password manager | the brain's backup, with `encrypt: true` |
| The notes themselves, `99-Private/` included | you | `~/Notes` on the Mac mini: a git repository with no remote | the brain; cloud agents never read `99-Private/` |

How an encrypted secret reaches its user:

```mermaid
flowchart LR
  key["age key<br/>~/.config/sops/age/keys.txt"]
  plain["secrets.sops.yaml<br/>(plain, local only)"] -- "sops --encrypt" --> enc["Encrypted file in Git<br/>values only"]
  key -. "public key in .sops.yaml" .-> enc
  enc -- "Flux, with the sops-age secret" --> k8s["Kubernetes Secret"] --> app["Grafana · Keycloak<br/>Alertmanager · PAM v2"]
  enc -- "Ansible community.sops vars plugin" --> vars["Ansible variables"] --> hosts["k3s token · keepalived<br/>Proxmox OIDC secret"]
  key -. "private key" .-> k8s & vars

  classDef cSec fill:#FFF3BF,stroke:#BF8700,color:#1F2328
  classDef cHand fill:#FFFFFF,stroke:#57606A,color:#1F2328,stroke-dasharray:4 3
  classDef cK8s fill:#D6E4FF,stroke:#326CE5,color:#1F2328
  classDef cApp fill:#E3DCF7,stroke:#6E56CF,color:#1F2328
  classDef cPve fill:#FDE3C8,stroke:#E57000,color:#1F2328
  class key,enc cSec
  class plain cHand
  class k8s cK8s
  class app cApp
  class vars,hosts cPve
```

## Setup, once

1. Generate the age key: `age-keygen -o ~/.config/sops/age/keys.txt`. Put the **public** key in `.sops.yaml`, replacing `REPLACE_WITH_AGE_PUBLIC_KEY`.
2. Create the decryption secret in the cluster, from the private key file (create the `flux-system` namespace first if Flux isn't bootstrapped yet: [Bootstrap and deploy](Bootstrap-and-deploy.md#5-gitops)):

   ```bash
   kubectl -n flux-system create secret generic sops-age \
     --from-file=age.agekey=$HOME/.config/sops/age/keys.txt
   ```

3. Create the Ansible secrets and install the SOPS vars plugin:

   ```bash
   cp ansible/group_vars/k3s_servers/secrets.sops.yaml.example ansible/group_vars/k3s_servers/secrets.sops.yaml
   # edit: k3s token (openssl rand -hex 32) and keepalived password (exactly 8 characters)
   sops --encrypt --in-place ansible/group_vars/k3s_servers/secrets.sops.yaml
   cd ansible && ansible-galaxy collection install -r requirements.yml
   ```

   `ansible/ansible.cfg` enables the `community.sops.sops` vars plugin, which decrypts the file at run time with your age key. Run Ansible from the `ansible/` folder so it reads that config.

## Adding an app secret

Each folder with secrets has a `secrets.example.yaml` template. It isn't listed in `kustomization.yaml`, so it's never applied.

```bash
cp gitops/monitoring/secrets.example.yaml gitops/monitoring/secrets.sops.yaml
# edit: replace every REPLACE_ME value
sops --encrypt --in-place gitops/monitoring/secrets.sops.yaml
# then add the file to gitops/monitoring/kustomization.yaml, commit and push
```

Do the same for `gitops/apps/pam-v2/` and `gitops/apps/keycloak/`: each `kustomization.yaml` has the `secrets.sops.yaml` line commented out, ready to enable. For the Proxmox realm's client secret, copy `ansible/group_vars/proxmox/secrets.sops.yaml.example` the same way. Keep the encrypted file and delete the plain copy. For files under `gitops/`, `.sops.yaml` encrypts only `data` and `stringData`, so Flux and reviewers can still read the metadata.

## Rotating the platform secrets

- **k3s token.** k3s encrypts its bootstrap data in etcd with the token, so a new value written into the file breaks each server at its next restart. The `k3s_server` role refuses to change it. Rotate on k3s-1 with `sudo k3s token rotate --token <old> --new-token <new>`, restart k3s on each server one at a time, then put the new value in `ansible/group_vars/k3s_servers/secrets.sops.yaml`.
- **keepalived (VRRP) password.** A server with the new password and one with the old ignore each other, and both claim `10.10.20.20` while `site.yml` restarts them one by one. Avoid the split: edit the SOPS file, stop keepalived on k3s-2 and k3s-3 (`sudo systemctl stop keepalived`), then run `site.yml`. k3s-1 holds the address alone until the others come back with the new password.
- **Keycloak's `proxmox` client secret.** Change it in both SOPS files (`keycloak-client-secrets` and `ansible/group_vars/proxmox/secrets.sops.yaml`); `proxmox_access` sets it on the realm at each run.

- **OpenTofu token file** (`~/.config/proxmox-cluster/tofu-api-token`). Proxmox shows a token's secret only when it is created, so `make access` writes the file only in that run. On a second machine, copy the file over (mode 0600). If no copy is left, re-create the token: `ssh root@10.10.10.11 pveum user token remove tofu@pve tofu`, then `make access`, which creates it again with its ACL and writes the file. Any other copy of the old secret stops working. `make access` says so when the token exists and the file doesn't.

## Rules

- Never commit a plain-text secret, `terraform.tfvars`, state, or the age private key. This repository is public.
- Back up the age private key outside the lab (a password manager): without it no encrypted file here can be read again.
- Don't put account emails, tokens or API keys in docs.
- Rotate anything that was pasted into a chat or a commit.
