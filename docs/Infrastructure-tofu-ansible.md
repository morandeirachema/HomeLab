# Infrastructure: OpenTofu and Ansible

## OpenTofu (`tofu/`)

| File | Purpose |
|---|---|
| `versions.tf` | Required versions and the `bpg/proxmox` provider (`~> 0.110`) |
| `variables.tf` | API endpoint and token, datastore, one template VMID per node (`template_vmids`), VM DNS servers, the k3s node map, the Wallix map (empty) |
| `main.tf` | `proxmox_virtual_environment_vm.k3s` (full clone of the template on the same node, 2 vCPU, 6 GB, 150 GB disk, VLAN 20) |
| `outputs.tf` | k3s IPs and Wallix VMIDs |
| `terraform.tfvars.example` | Copy to `terraform.tfvars` (git-ignored) |
| `tests/k3s.tftest.hcl` | `tofu test`: plan-only checks with a mocked provider (no Proxmox needed) |

Notes:
- State is local and git-ignored. A remote backend is a gap (see [Gaps](Gaps-and-open-items.md)).
- `pve_insecure` defaults to `false`: give each node a lab-CA certificate first (see [Bootstrap and deploy](Bootstrap-and-deploy.md)). Set it to `true` only until then.
- Each node needs its own template (VMIDs are unique across the cluster, and a local disk can't be cloned to another node). A plan fails with a clear message if a node has no entry in `template_vmids`.
- The Wallix block in `variables.tf` is commented out. It's deferred, see [Deferred: Wallix](Deferred-Wallix.md).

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
| `inventory.yml` | Groups `proxmox` (pve01–03) and `k3s_servers` (k3s-1–3), with the API VIP |
| `ansible.cfg` | Inventory, and the `community.sops` vars plugin that decrypts `*.sops.yaml` in group_vars and host_vars |
| `requirements.yml` | The `community.sops` collection (install with `ansible-galaxy collection install -r requirements.yml`) |
| `site.yml` | Runs `proxmox_base` on the Proxmox hosts, then `keepalived` and `k3s_server` one host at a time |
| `group_vars/proxmox/main.yml` | Gateway, and `lan_nic: CHANGE_ME` (must be set per host) |
| `group_vars/k3s_servers/main.yml` | Plain settings (`k3s_nic`) |
| `group_vars/k3s_servers/secrets.sops.yaml` | The k3s token and keepalived password, SOPS-encrypted (you create it from `secrets.sops.yaml.example`) |
| `host_vars/` | Per-host values, such as the NIC name |
| `roles/proxmox_base` | Proxmox no-subscription repo, base packages, VLAN-aware bridge `vmbr0`, PBS note |
| `roles/keepalived` | Holds the API VIP; VRRP firewall applied at boot by `vrrp-firewall.service` |
| `roles/k3s_server` | Installs k3s with `--cluster-init` on the first server, then joins the others |

### `proxmox_base`

- Asserts that `lan_nic` and `lan_gateway` are set, so it can't overwrite networking with placeholders.
- Removes the PVE and Ceph enterprise repositories, which return 401 without a subscription.
- Writes `/etc/network/interfaces` with `vmbr0` as VLAN-aware (VLANs 2–4094), keeping `source /etc/network/interfaces.d/*` for Proxmox SDN. Reloads with `ifreload -a`.
- Adds the Proxmox backup server with `pvesm add pbs`, which is a manual step (documented in the task).

### `keepalived`

- Asserts that the VRRP password isn't `CHANGE_ME` and is exactly 8 characters.
- Health check: `https://127.0.0.1:6443/ping`. k3s runs the API server with anonymous auth off, so `/healthz` would answer 401 and keep the VIP down.
- VRRP is accepted only from the other k3s servers. The rules are in `/usr/local/sbin/vrrp-firewall`, run at boot by `vrrp-firewall.service`, so they survive a reboot.
- `/etc/keepalived/keepalived.conf` is mode 0600, because it holds the password.

### `k3s_server`

- Asserts that the token isn't `CHANGE_ME` and is at least 32 characters.
- Downloads the pinned k3s binary with `get_url` and checks its SHA-256. No install script runs; the role writes its own systemd unit.
- Flags: `--cluster-init` (first server), `--tls-san` (the API VIP), `--disable servicelb` (MetalLB replaces it), `--flannel-iface {{ k3s_nic }}`, `--etcd-expose-metrics` (etcd metrics on the node IP, port 2381, for Prometheus).
- Local-path storage stays on. Don't add `--disable local-storage`, because the apps need it.
- The version is set in `roles/k3s_server/defaults/main.yml`.

Commands:

```bash
cd ansible
ansible-galaxy collection install -r requirements.yml
ansible-lint site.yml
ansible-playbook site.yml --check   # dry run, where the role supports it
ansible-playbook site.yml
```
