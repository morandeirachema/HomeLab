# Manual setup

Everything the code in this repository can't do: hardware, the router and switch, the NAS, accounts, passwords you choose, and clicks in web UIs. It is in build order, and each step says how to do it. [Setup](Setup.md) is the full path, with the commands the code runs in between; the part named at each heading is where the step fits.

Write passwords, tokens and keys into a password manager, never into this repository. Values marked *(example)* depend on your network.

| Part | Where | When |
|---|---|---|
| [A. Hardware and BIOS](#a-hardware-and-bios) | the three nodes | before anything |
| [B. Router and switch](#b-router-and-switch) | the router's and switch's admin pages | before anything; the labs' part later |
| [C. Accounts](#c-accounts) | Telegram, GitHub | before the secrets |
| [D. Mac mini](#d-mac-mini) | the Mac mini | Setup part 2 |
| [E. NAS: Pi-hole](#e-nas-pi-hole) | DSM, Container Manager | Setup part 3 |
| [F. Proxmox nodes](#f-proxmox-nodes) | installer, console, shell | Setup part 4 |
| [G. Secrets you choose](#g-secrets-you-choose) | the Mac mini | Setup part 5 |
| [H. After Flux](#h-after-flux) | PAMv2 | Setup part 7 |
| [I. Certificates](#i-certificates) | every device you use, the NAS | Setup part 8 |
| [J. Keycloak, Grafana, Uptime Kuma](#j-keycloak-grafana-uptime-kuma) | browsers | Setup parts 9 and 10 |
| [K. Remote access](#k-remote-access-optional) | Tailscale | Setup part 11, optional |
| [L. Labs](#l-labs) | router, switch, Proxmox console, Forgejo | Setup part 12 |
| [M. Second brain backups](#m-second-brain-backups) | DSM, Finder | Setup part 13 |
| [N. Recurring](#n-recurring) | | afterwards |

## A. Hardware and BIOS

1. Cable each node (pve01, pve02, pve03) to a switch port that will carry the VLAN trunk ([B](#b-router-and-switch)). Note which port each node uses.
2. In each node's BIOS (on the Beelinks: press `Del` at power-on):
   - **Power on after a power cut.** There is no UPS. The setting is usually *State After G3* (or *Restore on AC Power Loss*), set to *S0* / *Power On*.
   - **Virtualisation on:** *Intel VT-x* (and *VT-d* if offered).
   - **Boot order:** the internal disk first, once Proxmox is installed. For the install, boot from USB (`F7` on most Beelinks).
3. On the NAS (DSM → Control Panel → Hardware & Power): turn on *Restart automatically when power supply issue is fixed*.

Why: [Architecture: Power cuts](Architecture.md#power-cuts).

## B. Router and switch

Your router's and switch's screens differ by model. These are the settings to find.

1. **VLANs** (the subnets are in [Architecture: Network](Architecture.md#network)):

   | VLAN | Subnet | Gateway on the router | DHCP |
   |---|---|---|---|
   | 10 | 10.10.10.0/24 | 10.10.10.1 | optional; reserve .11–.13 |
   | 20 | 10.10.20.0/24 | 10.10.20.1 | optional; reserve .20–.23, .30, .31 |
   | 30 | 10.10.30.0/24 | 10.10.30.1 | yes; reserve .10, and .50 for the Mac mini |
   | 40 | 10.10.40.0/24 | 10.10.40.1 | optional; reserve .41–.45 |

   Reserve the addresses (or keep them outside the DHCP range): nothing else may take them. The Mac mini gets 10.10.30.50 from a DHCP reservation on its MAC address.
2. **The nodes' switch ports:** VLAN 10 **untagged** (native, PVID 10), and VLANs 20, 30 and 40 **tagged**. The node's own address sits untagged on its bridge (`vmbr0`), and the VMs tag their own VLANs. With VLAN 10 tagged instead, the node can't be reached after install.
3. **The Mac mini's port:** VLAN 30, untagged. **The NAS's port:** the home LAN (the one with `192.168.1.0/24` *(example)*), untagged.
4. **Pi-hole address:** check `192.168.1.211` is outside the home LAN's DHCP range, or reserve it.
5. **Firewall:** allow TCP and UDP 53 from VLANs 10, 20, 30 and 40 to `192.168.1.211` only, and from the Pi-hole to the internet; block other DNS from those VLANs. VLANs 10 to 40 need outbound internet (package installs, image downloads, Helm charts). The k3s VMs install their guest agent from the internet on first boot.
6. **DHCP DNS:** later, once the Pi-hole runs ([E](#e-nas-pi-hole)), make `192.168.1.211` the only DNS server the router hands out, with no second one.

The labs' part (VLANs 120 and 130, a static route) comes in [L](#l-labs).

## C. Accounts

1. **Telegram bot** (alerts; Alertmanager won't start without it):
   1. In Telegram, open a chat with `@BotFather`, send `/newbot`, give it a name and a username ending in `bot`. Keep the token it replies with.
   2. Send your new bot any message (or add it to a group and post there).
   3. Open `https://api.telegram.org/bot<token>/getUpdates` in a browser and read `message.chat.id` (negative for a group). Keep it.
2. **GitHub personal access token** for `flux bootstrap`: GitHub → Settings → Developer settings → Personal access tokens. A classic token with the `repo` scope works; a fine-grained one needs this repository with *Administration*, *Contents* (read and write) and *Metadata*. Give it a short expiry: it's used once. Flux keeps its own deploy key afterwards.
3. **Tailscale account** (only for [K](#k-remote-access-optional)).

## D. Mac mini

The bootstrap script does the rest ([Setup part 2](Setup.md#2-mac-mini)).

1. **FileVault:** decide (System Settings → Privacy & Security → FileVault). On means nothing runs after a power cut until someone logs in.
2. **Homebrew:** install it from [brew.sh](https://brew.sh) (the one command on that page). `bootstrap.sh` stops without it.
3. **Remote Login:** System Settings → General → Sharing → Remote Login on, *Allow access for* your user only. Then from your laptop: `ssh-copy-id <you>@10.10.30.50`.
4. After `./mac-mini/macos.sh`: log out and back in.
5. **Obsidian:** open it, *Open folder as vault*, choose `~/Notes`.
6. **macOS prompts:** when the brain's service starts, allow `python3` on the network volume and on the local network.
7. **Sign-ins:** the Claude desktop app and Antigravity ([Not managed as code](Not-managed-as-code.md)).
8. **The deny rules for `99-Private/`** in `~/Notes/.claude/settings.json`: write them yourself, as the [brain's agents page](../brain/_brain/docs/agents.md#permissions-that-enforce-the-rules) shows.

## E. NAS: Pi-hole

[DNS (Pi-hole)](DNS-Pi-hole.md#setup-on-the-nas) has the background.

1. DSM → Package Center: install **Container Manager**.
2. File Station: create a folder for the project, for example `docker/pihole`, and copy `dns/docker-compose.yml` into it.
3. In the same folder, create `.env`:
   ```bash
   PIHOLE_PASSWORD=<a password you choose, for the admin UI>
   PIHOLE_IP=192.168.1.211
   LAN_SUBNET=192.168.1.0/24       # (example) the home LAN
   LAN_GATEWAY=192.168.1.1         # (example) the router on that LAN
   NAS_PARENT_IF=eth0              # ovs_eth0 if Open vSwitch is on (DSM → Network → Network Interface)
   ```
4. Container Manager → Project → Create: pick the folder, use the existing `docker-compose.yml`, and start it.
5. From the Mac mini: `dig @192.168.1.211 keycloak.lab.local` answers. The NAS itself can't reach the Pi-hole (a macvlan limit); every other device can.
6. On the router: the DHCP DNS step, [B.6](#b-router-and-switch).

## F. Proxmox nodes

1. **Installer USB:** download the Proxmox VE 9 ISO from [proxmox.com](https://www.proxmox.com/en/downloads), check its SHA-256, and write it to a USB stick (balenaEtcher, or `dd` on macOS).
2. **Install, on each node** (graphical installer):

   | Screen | pve01 | pve02 | pve03 |
   |---|---|---|---|
   | Target disk | the internal disk, ext4 (the default: LVM-thin, [why not ZFS](Architecture.md#proxmox-ha-why-it-is-off)) | same | same |
   | Root password and email | yours | yours | yours |
   | Management interface | the cabled port; **turn on pinning of the interface names** (it becomes `nic0`) | same | same |
   | Hostname (FQDN) | `pve01.lab.local` | `pve02.lab.local` | `pve03.lab.local` |
   | IP / CIDR | `10.10.10.11/24` | `10.10.10.12/24` | `10.10.10.13/24` |
   | Gateway | `10.10.10.1` | `10.10.10.1` | `10.10.10.1` |
   | DNS | `192.168.1.211` | same | same |

3. **Check the NIC name** on each node's shell: `ip -br link` shows `nic0` `UP`. If not, run `pve-network-interface-pinning generate`, reboot, and check again. pve03 is a different model: check it too. Only if its cabled port has another name, set `lan_nic` in `ansible/host_vars/pve03.yml` (copy `pve01.yml.example`).
4. **Your SSH key on root**, from the Mac mini: `ssh-copy-id root@10.10.10.11` (and `.12`, `.13`), with the root password. `ssh-add -L` must list that key: Ansible and OpenTofu use it through the agent.
5. **Form the cluster**, before any VM exists: on pve01, `pvecm create lab`; on pve02 and pve03, `pvecm add 10.10.10.11` (it asks for pve01's root password). `pvecm status` on any node shows three votes.

No VM templates: OpenTofu downloads the Debian cloud image itself. `make access` sets up the rest of each node (repositories, network, storage content types, users and tokens).

## G. Secrets you choose

The commands are in [Setup part 5](Setup.md#5-secrets); these are the parts only you can hold.

1. **The age key:** after `age-keygen`, copy `~/.config/sops/age/keys.txt` into your password manager. Without it no encrypted file in the repository can be read again.
2. **Passwords you choose:** Grafana's admin (`grafana-admin`), and later Keycloak's permanent admin and your own Keycloak user ([J](#j-keycloak-grafana-uptime-kuma)). Keep each in the password manager.
3. **Generated values** (`openssl rand -hex 32`): the k3s token, the two Keycloak client secrets, the Keycloak bootstrap admin password. The keepalived password is exactly 8 characters: `openssl rand -hex 4`.
4. From [C](#c-accounts): the Telegram token and chat ID go in `gitops/monitoring/secrets.sops.yaml`.

## H. After Flux

1. **PAMv2's master key:** `PAM_MASTER_KEY` is the output of `pam-server -genkey`, a command from the PAMv2 project that nothing here installs. Run it from a PAMv2 build or release on your machine, and keep the key in the password manager: without it PAMv2 can't read its own data. `PAM_API_KEY` is `openssl rand -hex 32`, and `PAM_DATABASE_URL` uses the password Flux generated for `pamv2-pg`. All three go in `gitops/apps/pam-v2/secrets.sops.yaml` ([its README](../gitops/apps/pam-v2/README.md#before-the-first-reconcile)).

## I. Certificates

Once [Setup part 8](Setup.md#8-host-certificates) has written `ansible/lab-tls/ca.crt`:

1. **Trust the lab CA on each device you use:**
   - macOS: `sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain ansible/lab-tls/ca.crt`. Firefox has its own store: Settings → Privacy & Security → Certificates → View Certificates → Authorities → Import.
   - iPhone or iPad: AirDrop or mail `ca.crt` to it, install the profile (Settings → General → VPN & Device Management), then turn it on under Settings → General → About → Certificate Trust Settings.
   - Android: Settings → Security → Encryption & credentials → Install a certificate → CA certificate.
   - Linux: copy it to `/usr/local/share/ca-certificates/lab-ca.crt`, then `sudo update-ca-certificates`.
2. **The Pi-hole's certificate:** build `pihole.pem` as in [Bootstrap and deploy, step 8](Bootstrap-and-deploy.md#8-host-certificates), copy it with File Station to `tls/pihole.pem` in the Pi-hole project's folder on the NAS, and restart the project in Container Manager.
3. **`.lab.local` names on Macs and Linux:** see [DNS (Pi-hole): Limits](DNS-Pi-hole.md#limits), as `.local` is also multicast DNS.

## J. Keycloak, Grafana, Uptime Kuma

1. **Keycloak's permanent admin:** open `https://keycloak.lab.local/admin/`, sign in as the `keycloak-bootstrap-admin` account (user and password from `gitops/apps/keycloak/secrets.sops.yaml`). In realm `master` → Users → Add user: your admin name, *Email verified* on, Create. Credentials → Set password, *Temporary* off. Role mapping → Assign role → `admin`. Sign out, sign in as the new admin, and delete the bootstrap user.
2. **Check the realm's scopes:** realm `lab` → Client scopes: `profile`, `email` and `basic` exist.
3. **Your lab user:** realm `lab` → Users → Add user, *Email verified* on. Credentials: a password, *Temporary* off. Groups → Join group → `lab-admins`.
4. **Sign in:** `https://grafana.lab.local` → *Sign in with Keycloak*. Proxmox: `https://pve01.lab.local:8006`, realm *keycloak*. Also from a phone.
5. **Uptime Kuma:** open `https://uptime.lab.local` and create its admin account on the first visit. It has its own login, separate from Keycloak.
6. **Two-factor** ([hardening checklist](Remote-access.md#hardening-checklist)): Keycloak OTP for realm `lab`, and TOTP for `root@pam` under Proxmox → Datacenter → Permissions → Two Factor.

## K. Remote access (optional)

1. Tailscale admin console → Settings → Keys → *Generate auth key*: one-off, not reusable. Paste it into `make remote` ([Setup part 11](Setup.md#11-remote-access-optional)).
2. Machines → pve01 → *Edit route settings*: approve the advertised subnets.
3. DNS → Nameservers → *Add nameserver* → Custom: `192.168.1.211`, with *Restrict to domain* `lab.local` (split DNS).
4. No port forwards to the nodes on the router.

## L. Labs

1. **Router:** a static route to `10.20.20.0/24` via `10.10.30.10` (labgw).
2. **Switch:** add VLANs 120 and 130, tagged, to the three nodes' ports. No IP interface on the router for either.
3. **The cyber range's targets:** download any vulnerable VMs yourself, from sources you trust, and check their checksums ([Cyber range](Cyber-range.md#build-it)).
4. **Kali:** from the Proxmox console (pve node → the Kali VM → Console), log in as `kali` / `kali`, run `passwd`, then [check the isolation](Cyber-range.md#check-the-isolation-first) before anything else.
5. **Forgejo:** open `http://10.20.20.20:3000/` as `labadmin`, with the password from `~/.config/proxmox-cluster/forgejo-admin-password`, and change it (avatar → Settings → Account).
6. **The PAM lab:** the WALLIX images and signature files and the trial licence, from the WALLIX support portal (an account). Read the sizing article there. The Windows Server evaluation ISO comes from Microsoft's Evaluation Center (180 days). Upload each file to its node in the Proxmox UI: the node → `local` → *Import* (images) or *ISO Images* → Upload ([PAM lab](PAM-lab.md#before-the-trial-clock-starts)). Inside the guests: each appliance's network, the AD domain and the WALLIX configuration ([Not managed as code](Not-managed-as-code.md)).

## M. Second brain backups

The steps are in the brain's [backup guide](../brain/_brain/docs/backup.md#set-it-up). In short:

1. **Harden the NAS** (step 0): automatic DSM security updates, no port forwards, UPnP or QuickConnect to it, the default `admin` account disabled, 2-factor for administrators, Auto Block and the firewall on, then Security Advisor. The step's table says where each is.
2. **A share and a user** (step 1): on a Btrfs volume, Control Panel → Shared Folder → Create `vault-backup`, with *Enable data checksum* ticked (it can't be turned on later). Control Panel → User → Create `vaultbackup`, read and write on `vault-backup` only, no access elsewhere and no applications.
3. **Connect the Mac** (step 2): Finder → Go → Connect to Server → `smb://vaultbackup@nas.local/vault-backup`, remember the password in the keychain, then add the volume to System Settings → General → Login Items.
4. **The backup passphrase** (step 3): `./brain backup --set-passphrase` in `~/Notes`, with the same passphrase in the password manager.
5. **Snapshots** (step 5): Snapshot Replication → `vault-backup` → daily, immutable if your model offers it.
6. **Offsite** (step 6): Hyper Backup → a cloud target, with **client-side encryption on when you create the task** (it can't be added later). Keep its password and key file in the password manager.
7. **Time Machine** (step 7): optional.

## N. Recurring

| When | What |
|---|---|
| Once a year, when `TLSCertificateExpiringSoon` fires | Install the renewed host certificates ([Setup part 8](Setup.md#8-host-certificates)), and the Pi-hole's again ([I.2](#i-certificates)) |
| Every 90 days, when `./brain doctor` says so | `./brain restore --drill` on the Mac mini |
| Every few months | The pins nobody watches ([Versions](Versions.md)): read the release pages, update by hand |
| When the GitHub token or Tailscale key expires | Nothing: both are used once |
| After a power cut | `kubectl get nodes`, `flux get kustomizations`, the CloudNativePG clusters; log in on the Mac mini if FileVault is on ([Architecture: Power cuts](Architecture.md#power-cuts)) |
