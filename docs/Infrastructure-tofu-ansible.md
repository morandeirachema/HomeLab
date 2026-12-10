# Infrastructure: OpenTofu and Ansible

## OpenTofu (`tofu/`)

| File | Purpose |
|---|---|
| `versions.tf` | Required versions and the `bpg/proxmox` provider (`~> 0.110`) |
| `variables.tf` | API endpoint and token, datastore, template VMID, the k3s node map, the Wallix map (empty) |
| `main.tf` | `proxmox_virtual_environment_vm.k3s` (clones the template, full clone, 2 vCPU, 4 GB, 40 GB disk, VLAN 20) |
| `outputs.tf` | k3s IPs and Wallix VMIDs |
| `terraform.tfvars.example` | Copy to `terraform.tfvars` (git-ignored) |

Notes:
- State is local and git-ignored. A remote backend is a gap (see [Gaps](Gaps-and-open-items.md)).
- `pve_insecure = true` skips TLS checks, because Proxmox uses a self-signed certificate. Replace it with a proper CA when you have one.
- The Wallix block in `variables.tf` is commented out. It's deferred, see [Deferred: Wallix](Deferred-Wallix.md).

Commands:

```bash
cd tofu
tofu fmt -check -recursive
tofu init
tofu validate
tofu plan
tofu apply
```

## Ansible (`ansible/`)

| File | Purpose |
|---|---|
| `inventory.yml` | Groups `proxmox` (pve01–03) and `k3s_servers` (k3s-1–3), with the API VIP |
| `site.yml` | Runs `proxmox_base` on the Proxmox hosts, then `k3s_server` one host at a time |
| `group_vars/proxmox/main.yml` | Gateway, and `lan_nic: CHANGE_ME` (must be set per host) |
| `group_vars/k3s_servers.yml` | Placeholder note: the token goes in a SOPS file |
| `host_vars/` | Per-host values, such as the NIC name |
| `roles/proxmox_base` | Proxmox no-subscription repo, base packages, VLAN-aware bridge `vmbr0`, PBS note |
| `roles/k3s_server` | Installs k3s with `--cluster-init` on the first server, then joins the others |

### `proxmox_base`

- Asserts that `lan_nic` and `lan_gateway` are set, so it can't overwrite networking with placeholders.
- Writes `/etc/network/interfaces` with `vmbr0` as VLAN-aware (VLANs 2–4094). Reloads with `ifreload -a`.
- Adds the Proxmox backup server with `pvesm add pbs`, which is a manual step (documented in the task).

### `k3s_server`

- Asserts that the token isn't `CHANGE_ME` and is at least 32 characters.
- Downloads the k3s install script with `get_url`, then runs it with environment variables (no pipes).
- Flags: `--cluster-init` (first server), `--tls-san` (the API VIP), `--disable servicelb` (MetalLB replaces it), `--flannel-iface eth0`.
- Local-path storage stays on. Don't add `--disable local-storage`, because the apps need it.
- The version is set in `roles/k3s_server/defaults/main.yml`.

Commands:

```bash
cd ansible
ansible-lint site.yml
ansible-playbook site.yml --check   # dry run, where the role supports it
ansible-playbook site.yml
```
