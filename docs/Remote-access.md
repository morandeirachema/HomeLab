# Remote access and the lab console

Four layers, from everyday use down to "the node is off".

## 1. At home

| Interface | What for |
|---|---|
| Web UI: `https://pve01.lab.local:8006` (or pve02, pve03) | Consoles (for example a guest's first boot), a quick look at state. Sign in with Keycloak (realm `keycloak`) or as root |
| SSH with keys (`ssh pve01` once `make control` has written `~/.ssh/lab.conf`) | Ansible, one-off commands |
| API token `tofu@pve!tofu` (`make access` writes it) | OpenTofu (`make labs-plan`, `make labs-apply`) and `make lab`, without logging in anywhere |

`make lab` is the remote control for labs. It talks to the Proxmox API from your machine, so no SSH session on a node is involved:

```sh
make lab LAB=devops CMD=status
make lab LAB=devops CMD=start
make lab LAB=cyber CMD=snapshot NAME=before-exercise
```

### The console UI: `make tui`

`make tui` opens a terminal UI over the same API, with the same token, CA and endpoint settings as `make lab`. It refreshes every 5 seconds (`LABTUI_REFRESH`).

| Tab (key) | Shows | Keys |
|---|---|---|
| Cluster (`1`) | quorum, each node's status, CPU, memory, uptime | `ctrl+r` refresh |
| Labs (`2`) | every lab in `config/labs.yml`, plus `infra`: guests, how many run, on which nodes | `s` start · `d` stop · `n` snapshot · `b` roll back · `l` list snapshots |
| Guests (`3`) | every VM and container (the k3s VMs too): lab, node, status, CPU, memory, uptime | `s` start · `d` shut down (forced after 180 s) · `x` force stop · `e` reboot |
| Apps (`4`) | each node's web UI, the platform's Kubernetes API, Grafana, Keycloak, Uptime Kuma, the log collector, labgw's DNS, the practice k3s and Forgejo, checked every 30 s | `o`/Enter open in the browser · `h` SSH · `c` check now |
| Workflows (`5`) | every `make` target, read from the Makefile's `##` comments | Enter: optional arguments, then it runs in the terminal |

- **Lab-wide actions run `scripts/lab-ctl.sh`**, so the boot order, delays and timeouts are lab-ctl's, and its output scrolls in the activity pane. Per-guest power actions call the same API endpoints that lab-ctl does.
- **Confirmations:** stopping, rebooting and rolling back ask first, with *No* focused. Snapshot names follow lab-ctl's rule.
- **Workflows run in the real terminal.** The UI suspends, so prompts such as `tofu apply`'s work, and comes back when you press Enter.
- Every app's address comes from the inventory and `config/labs.yml`, so a change there shows up on the next start.

The code is `tui/labtui.py`: Python and [Textual](https://textual.textualize.io), run by uv from the pinned `tui/uv.lock`. Its 21 tests, against a fake Proxmox API, run in `make tui-test` and in CI (`tui` job).

## 2. Away from home: Tailscale

Tailscale needs no open ports on the router. Never port-forward 8006 or 22 to the internet.

1. Enable it in `ansible/group_vars/proxmox/main.yml`:
   ```yaml
   tailscale_enabled: true
   ```
2. **One** node is the subnet router: create `ansible/host_vars/pve01.yml` with `tailscale_subnet_router: true` (next to `lan_nic`). It advertises the platform VLANs (`tailscale_platform_routes`: 10.10.10.0/24, 10.10.20.0/24, 10.10.30.0/24, and 10.10.40.0/24 for the [PAM lab](PAM-lab.md)) and every routed lab net from `config/labs.yml` (`lab_routed_nets` in `ansible/group_vars/all/labs.yml`). The isolated cyber range is never advertised.
3. Generate a **one-off** (not reusable) auth key in the Tailscale admin console. That's Tailscale's own advice in [Securely handle an auth key](https://tailscale.com/docs/features/access-control/auth-keys/how-to/secure-auth-keys). Load it without it landing in your shell history, then:
   ```sh
   export TS_AUTHKEY=$(cat)       # paste the key, then Ctrl-D
   make remote
   ```
4. **Approve the routes** on the admin console's *Machines* page, in that node's subnet settings. An advertised route is not used until it is approved, unless you set up autoApprovers.

Each node also gets its own tailnet address, so you can reach the web UI or SSH on any node directly. `tailscale_accept_dns: false` keeps each node on its own DNS. The `*.lab.local` names still need the Pi-hole: add it as a split-DNS nameserver for `lab.local` in the Tailscale admin console if you want them away from home.

## 3. Trusting the certificates

The nodes serve certificates from the lab CA once you install them ([Bootstrap and deploy](Bootstrap-and-deploy.md), "Host certificates"). Then:

- Add `ansible/lab-tls/ca.crt` to the trust store of each machine you use (on macOS: `sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain ansible/lab-tls/ca.crt`).
- `make lab` and `make tui`: `export PROXMOX_VE_CACERT=ansible/lab-tls/ca.crt` (it takes precedence over the Makefile's `PROXMOX_VE_INSECURE=true`). The labs' OpenTofu targets read `PROXMOX_VE_INSECURE` too.
- OpenTofu: `pve_insecure = false` in `tofu/terraform.tfvars` and `proxmox_insecure = false` in `tofu/labs/terraform.tfvars`.

The certificates cover `pveNN.lab.local` and the node's IP, so either endpoint form verifies.

## 4. When a node is off

These mini PCs have no IPMI. Two BIOS settings stand in for it:

- **After a power cut**, *State After G3 = S0* (or "Power on after power loss") powers the node back on by itself. Set it on each node.
- **Wake-on-LAN** is enabled in the BIOS by default. Proxmox can send the packet from another node once the NIC's MAC is registered:
  ```sh
  ssh pve02 pvenode config set --wakeonlan <pve02 NIC MAC>   # once per node, on that node
  ssh pve01 pvenode wakeonlan pve02                           # later, from a running node
  ```
  `pvenode wakeonlan` broadcasts the magic packet on UDP port 9. Whether the NIC wakes from a *Linux* shutdown can also depend on the driver's setting; check with `ethtool <nic> | grep Wake-on` on the node (`g` = magic packet).

## Hardening checklist

- [ ] Key-only root SSH on the nodes once key login works (`PasswordAuthentication no` in a file under `/etc/ssh/sshd_config.d/`).
- [ ] Two-factor login: Keycloak OTP for the `keycloak` realm ([Keycloak lab](Keycloak-lab.md), exercise 3), and TOTP for root under *Datacenter → Permissions → Two Factor*.
- [ ] Trust the lab CA and turn TLS verification on (section 3).
- [ ] Confirm the `TofuProvisioner` role needs nothing more, and nothing less ([Gaps](Gaps-and-open-items.md), open item 14).
- [ ] No port forwards to the nodes; remote access goes only through Tailscale.
