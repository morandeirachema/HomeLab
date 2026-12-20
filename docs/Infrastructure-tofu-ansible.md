# Infrastructure: OpenTofu and Ansible

This page covers the platform: the k3s VMs and the hosts under them. The labs have their own OpenTofu stack (`tofu/labs/`, built from `config/labs.yml`) and their own playbooks; they are described in [Labs](Labs.md).

## OpenTofu (`tofu/`)

| File | Purpose |
|---|---|
| `versions.tf` | Required versions and the `bpg/proxmox` provider (`~> 0.110`) |
| `variables.tf` | API endpoint and token, datastore, the k3s VMs' cloud image (`k3s_image`, `image_datastore`), VM DNS servers, the k3s node map, the PAM lab (`pam_lab_enabled`, off; `pam_lab_vms`; `pam_lab_media`) |
| `main.tf` | `proxmox_download_file.k3s_image` and `proxmox_virtual_environment_file.k3s_vendor_data` (one each per node), `proxmox_virtual_environment_vm.k3s` (disk imported from its node's image, 2 vCPU, 6 GB, 150 GB disk, VLAN 20, user `debian`), and `pam_lab` (five VMs on VLAN 40, created only with `pam_lab_enabled`; [PAM lab](PAM-lab.md)) |
| `outputs.tf` | k3s IPs and PAM lab VMIDs |
| `terraform.tfvars.example` | Copy to `terraform.tfvars` (git-ignored) |
| `tests/k3s.tftest.hcl` | `tofu test`: plan-only checks with a mocked provider (no Proxmox needed) |
| `labs/` | The labs' stack, with its own state and lock file ([Labs](Labs.md)) |

Notes:
- State is local and git-ignored. A remote backend is a gap (see [Gaps](Gaps-and-open-items.md)).
- The API token comes from Ansible (`proxmox_access`, below), not from `pveum` by hand.
- `pve_insecure` defaults to `false`, but `terraform.tfvars.example` sets it to `true`, because the nodes start with self-signed certificates. Set it back to `false` once they serve lab-CA ones (see [Bootstrap and deploy](Bootstrap-and-deploy.md#8-host-certificates)).
- No hand-made templates. The first apply downloads the pinned Debian 13 cloud image to `local` on each node (a file there is seen by its own node only) and uploads a cloud-init vendor-data snippet that installs `qemu-guest-agent`, which OpenTofu waits for. The `import` and `snippets` content types come from `make access`. A newer `k3s_image` only affects VMs created afterwards (`ignore_changes`), so it never replaces a running server.
- The PAM lab's VMs exist only with `pam_lab_enabled = true`. See [PAM lab](PAM-lab.md).

Commands:

```bash
cd tofu
tofu fmt -check -recursive
tofu init
tofu validate
tofu test
tofu plan
tofu apply
```

## Ansible (`ansible/`)

| File | Purpose |
|---|---|
| `inventory.yml` | Groups `proxmox` (pve01–03) and `k3s_servers` (k3s-1–3), with the API VIP; for the labs, `lab_gateway` (`labgw`) and `devops` (`devk3s1`, `devk3s2`, `forge`), which OpenTofu reads too |
| `ansible.cfg` | Inventory, the roles path, and the `community.sops` vars plugin that decrypts `*.sops.yaml` in group_vars and host_vars |
| `requirements.yml` | The `community.sops` collection (install with `ansible-galaxy collection install -r requirements.yml`) |
| `site.yml` | Three plays: `proxmox_base` on every Proxmox host, one at a time; `proxmox_access` on the first one (its objects are cluster-wide); then `debian_autoupdates`, `keepalived` and `k3s_server` on the k3s servers, one host at a time |
| `playbooks/` | The labs and their tools: `lab-gateway.yml`, `devops.yml`, `log-forward.yml`, `remote-access.yml`, `control-node.yml`, each behind a `make` target ([Labs](Labs.md), [Remote access](Remote-access.md)) |
| `group_vars/proxmox/main.yml` | Gateway, `lan_nic: nic0` (the pinned-name convention), and `lab_tls_dir` (where the host certificates are fetched to) |
| `group_vars/proxmox/secrets.sops.yaml` | `pve_oidc_client_secret` for the Keycloak realm, SOPS-encrypted (you create it from the `.example`; the realm is skipped until it exists) |
| `group_vars/all/labs.yml` | Loads `config/labs.yml` as `lab` in every play, and derives the routed lab nets |
| `group_vars/k3s_servers/main.yml` | Plain settings (`k3s_nic`) |
| `group_vars/k3s_servers/secrets.sops.yaml` | The k3s token and keepalived password, SOPS-encrypted (you create it from `secrets.sops.yaml.example`) |
| `host_vars/` | Per-host overrides, such as a NIC name other than `nic0` (`pve01.yml.example` is the template) |
| `roles/proxmox_base` | Proxmox no-subscription repo, base packages (node-exporter included), VLAN-aware bridge `vmbr0`, the lab CA and the node's certificate |
| `roles/proxmox_access` | The `import` and `snippets` content types on `local`; the OpenTofu user, role and API token; the Proxmox exporter's read-only user and token; the Keycloak sign-in realm and its groups |
| `roles/debian_autoupdates` | Unattended security updates on the k3s VMs (and, from the lab playbooks, on `labgw` and the DevOps VMs) |
| `roles/keepalived` | Holds the API VIP; VRRP firewall applied at boot by `vrrp-firewall.service` |
| `roles/k3s_server` | Installs k3s with `--cluster-init` on the first server (`k3s_server_init_host`), then joins the others ([replacing a server](Kubernetes-and-GitOps.md#replacing-a-k3s-server)) |
| `roles/lab_gateway`, `devops_k3s`, `forgejo`, `log_forward`, `tailscale`, `control_node` | The labs' roles, used by `playbooks/` ([Labs](Labs.md), [DevOps lab](DevOps-lab.md), [Remote access](Remote-access.md)) |

### `proxmox_base`

- Asserts that `lan_nic` and `lan_gateway` are set (`lan_nic` is `nic0`, the pinned name), and that the host really has an interface called `lan_nic`, so it can't overwrite networking with a placeholder or a wrong name.
- Removes the PVE and Ceph enterprise repositories, which return 401 without a subscription.
- Writes `/etc/network/interfaces` with `vmbr0` as VLAN-aware (VLANs 2–4094), keeping `source /etc/network/interfaces.d/*` for Proxmox SDN. Reloads with `ifreload -a` and checks the node still answers before the play moves on: it runs one node at a time (`serial: 1`), so a bad change stops at the first node.
- Installs `vlan`, `ifupdown2`, `chrony` and `prometheus-node-exporter` (Prometheus scrapes the hosts on port 9100).
- Trusts the lab CA and installs the node's certificate (`pvenode cert set`), once the files are in `ansible/lab-tls/` ([Bootstrap and deploy](Bootstrap-and-deploy.md#8-host-certificates)). Until then those tasks are skipped.
- It doesn't add backup storage. A comment in the tasks shows the `pvesm add pbs` command for when a Proxmox Backup Server exists ([Gaps](Gaps-and-open-items.md)).

### `proxmox_access`

- Runs on one node: users, roles, tokens, realms and ACLs live in `/etc/pve`, which the cluster shares.
- Creates the role `TofuProvisioner` (privileges in the role's defaults), the user `tofu@pve` and the token `tofu@pve!tofu` with privilege separation, and grants the role on `/` to both. A privsep token can only do what its own ACL and its user's both allow.
- Writes the token secret, which Proxmox shows once, to `~/.config/proxmox-cluster/tofu-api-token` (mode 0600) on the machine running Ansible.
- With `pve_oidc_client_secret` set: adds the OpenID realm `keycloak` and the groups `lab-admins-keycloak` (Administrator) and `lab-viewers-keycloak` (PVEAuditor) on `/` ([Keycloak lab](Keycloak-lab.md)).
- Creates the Proxmox exporter's read-only user `monitoring@pve` and token `exporter` with PVEAuditor on `/` for both, and writes the token secret once to `~/.config/proxmox-cluster/pve-exporter-token`, for the monitoring secrets.

### `debian_autoupdates`

- Installs `unattended-upgrades` and turns on the daily check. Which origins are upgraded stays the package default.
- Keeps managed config files on upgrade (`--force-confold`), so a package such as keepalived isn't held back.
- k3s isn't an apt package, so it only changes through `k3s_server_version`. Kernel updates wait for a reboot you choose.

### `keepalived`

- Asserts that the VRRP password isn't a placeholder (`CHANGE_ME`, or `REPLACE1` from an older template) and is exactly 8 characters.
- Health check: `https://127.0.0.1:6443/readyz`, authenticated with k3s's admin client certificate (`/var/lib/rancher/k3s/server/tls/client-admin.*`), because k3s runs the API server with anonymous auth off. Unlike `/ping`, it fails until the API server is ready, so a restarted server doesn't take the VIP back early.
- VRRP is accepted only from the other k3s servers. The rules are in `/usr/local/sbin/vrrp-firewall`, run at boot by `vrrp-firewall.service`, so they survive a reboot.
- `/etc/keepalived/keepalived.conf` is mode 0600, because it holds the password.

### `k3s_server`

- Asserts that the token isn't `CHANGE_ME` and is at least 32 characters.
- Downloads the pinned k3s binary with `get_url` and checks its SHA-256. No install script runs; the role writes its own systemd unit.
- Flags: `--cluster-init` (first server), `--token-file`, `--tls-san` (the API VIP and its name, `k3s_api_name`), `--disable servicelb` (MetalLB replaces it), `--flannel-iface {{ k3s_nic }}`, `--secrets-encryption`, `--etcd-expose-metrics` (etcd metrics on the node IP, port 2381, for Prometheus), `--write-kubeconfig-mode 0600`.
- Local-path storage stays on. Don't add `--disable local-storage`, because the apps need it.
- The version is set in `roles/k3s_server/defaults/main.yml`. Changing it restarts each server on the new binary, one at a time; a server that reports another version than the pin is restarted too.

Commands:

```bash
cd ansible
ansible-galaxy collection install -r requirements.yml
ansible-lint --profile production site.yml playbooks/*.yml
ansible-playbook site.yml --check   # dry run, where the role supports it
ansible-playbook site.yml
```
