# Setup, start to finish

Everything it takes to go from bare hardware to the whole lab running, in one order. This page gives the order and the commands; the page linked at each step explains them. Where a step runs into a known problem, the workaround is right there.

How to read it:

- **You:** only you can do it: hardware, an account, a router or NAS screen, a password you choose.
- **Gap N:** a known problem at this step, open item N in [Gaps and open items](Gaps-and-open-items.md#open), and what to do about it today.
- Commands run from the repository root unless a step says otherwise.
- [Manual setup](Manual-setup.md) has every **You:** step on one page, with how to do it (installer screens, router settings, DSM and web-UI clicks).

| Part | You end up with | Needs |
|---|---|---|
| [1. Before you start](#1-before-you-start) | accounts, network, addresses | — |
| [2. Mac mini](#2-mac-mini) | the control node's tools, Ollama, the notes folder | 1 |
| [3. DNS](#3-dns-pi-hole-on-the-nas) | Pi-hole on the NAS | 1 |
| [4. Proxmox nodes](#4-proxmox-nodes) | the cluster, the OpenTofu token | 1 |
| [5. Secrets](#5-secrets) | age key, `terraform.tfvars`, every encrypted secret file | 3, 4 |
| [6. VMs and k3s](#6-vms-and-k3s) | three k3s servers behind the API address | 5 |
| [7. GitOps](#7-gitops) | Flux, the infrastructure, monitoring and the apps | 6 |
| [8. Host certificates](#8-host-certificates) | lab-CA certificates on the nodes and the Pi-hole | 7 |
| [9. Keycloak sign-in](#9-keycloak-sign-in) | Grafana and Proxmox sign-in through Keycloak | 8 |
| [10. Monitoring and alerts](#10-monitoring-and-alerts) | proof that alerts reach Telegram | 7 |
| [11. Remote access](#11-remote-access-optional) | Tailscale (optional) | 4 |
| [12. Labs](#12-labs) | the DevOps lab and the cyber range | 7 |
| [13. Second brain backups](#13-second-brain-backups) | encrypted copies on the NAS, and offsite | 2 |
| [14. Afterwards](#14-afterwards) | the checks and the yearly jobs | all |

## 1. Before you start

- [ ] **You:** the hardware in [Architecture](Architecture.md#hardware): three nodes, the Mac mini, the Synology NAS, a switch that carries VLANs. No UPS (gap 5, decided): set each node's BIOS to power on when power returns, and the NAS to restart after a power failure ([Architecture: Power cuts](Architecture.md#power-cuts)).
- [ ] **You:** the VLANs in [Architecture: Network](Architecture.md#network) on the router and switch: 10, 20, 30 and 40, trunked to the three nodes, with VLAN 10 untagged (native) on those ports: each node's address sits untagged on `vmbr0` ([Manual setup: B](Manual-setup.md#b-router-and-switch)). The labs add 120 and 130 later ([part 12](#12-labs)).
- [ ] **You:** reserve these addresses outside the DHCP ranges:

  | VLAN | Addresses |
  |---|---|
  | 10 | .11, .12, .13: the nodes |
  | 20 | .20: API address · .21–.23: the k3s VMs · .30: ingress · .31: log collector |
  | 30 | .10: lab gateway · .50: Mac mini (a DHCP reservation) |
  | 40 | .41–.45: the PAM lab ([part 12](#12-labs)) |

- [ ] **You:** a Telegram bot now: steps 1 and 2 of [Applications: Alerts](Applications.md#alerts) give you a token and a chat ID. Alertmanager won't start without them (gap 6).
- [ ] **You:** a GitHub personal access token that can administer this repository, for `flux bootstrap` in [part 7](#7-gitops) (it adds a deploy key and pushes to `main`).
- [x] The repository's GitHub settings (done in December 2026): private vulnerability reporting, secret scanning with push protection, Dependabot security updates, and branch protection on `main` that requires the six `validate` jobs (`tofu`, `ansible`, `manifests`, `helm`, `checks`, `tui`). Administrators can bypass it, which `flux bootstrap` in part 7 and the secret steps need, because they push to `main` directly.

## 2. Mac mini

The Mac mini is the control node: its Brewfile installs every tool the later parts use (OpenTofu, Ansible, Flux, SOPS, age, kubectl, Helm, jq, uv and the rest). Details: [Mac mini and second brain](Mac-mini-and-second-brain.md) and [`mac-mini/`](../mac-mini/README.md). To use another machine as the control node, install the same tools there yourself, and keep to that one machine: the OpenTofu state and the token file stay on it (gaps 18 and 37).

- [ ] **You:** decide on FileVault. The brain's privacy page recommends it; with it on, nothing runs after a power cut until someone logs in ([Mac mini](Mac-mini-and-second-brain.md#mac-mini-mac-mini)).
- [ ] **You:** install Homebrew from [brew.sh](https://brew.sh). `bootstrap.sh` stops without it.
- [ ] Get the repository and run the bootstrap. It asks before installing the Brewfile and before pulling the models. Without asking, it replaces Homebrew's Ollama service with the `com.lab.ollama` agent (localhost only) and runs `make brain-vault`, which creates `~/Notes` and links the brain's engine into it:
  ```bash
  mkdir -p ~/code && cd ~/code
  git clone https://github.com/morandeirachema/HomeLab.git && cd HomeLab
  ./mac-mini/bootstrap.sh
  ```
  If `make brain-vault` reports a problem (a real file where a link belongs, or private files git already tracks), the bootstrap stops there. Do what it says, then run it again.
- [ ] **You:** turn on Remote Login (System Settings → General → Sharing, your user only) and run `ssh-copy-id` from your laptop. `macos.sh` skips the SSH hardening until a key is there.
- [ ] The always-on settings. They need `sudo`; log out and back in afterwards:
  ```bash
  ./mac-mini/macos.sh --dry-run
  ./mac-mini/macos.sh
  ```
- [ ] Check the engine ([brain setup, step 3](../brain/_brain/docs/setup.md#3-check-the-engine)): `ollama list` shows both models, then
  ```bash
  cd ~/Notes
  ./brain status
  ./brain index
  ./brain search "second brain"
  ```
- [ ] **You:** in Obsidian, *Open folder as vault* → `~/Notes` ([step 5](../brain/_brain/docs/setup.md#5-obsidian)).
- [ ] The background service ([step 7](../brain/_brain/docs/setup.md#7-the-background-service)): `./brain service install`, then `./brain service status`. **You:** allow `python3` on the network volume and on the local network when macOS asks.
- [ ] **You:** sign in to Claude and Antigravity ([Not managed as code](Not-managed-as-code.md)). Write the deny rules for `99-Private/` in `~/Notes/.claude/settings.json` yourself ([agents](../brain/_brain/docs/agents.md#permissions-that-enforce-the-rules)), and follow [step 8](../brain/_brain/docs/setup.md#8-the-agents). The Brewfile installs the Claude desktop app; the `claude` command for the terminal isn't in it.

Until [part 13](#13-second-brain-backups), every copy of the notes is on this one disk.

## 3. DNS: Pi-hole on the NAS

Do this before the VMs, so they get the Pi-hole from their first boot. Details: [DNS (Pi-hole)](DNS-Pi-hole.md#setup-on-the-nas) and [`dns/README.md`](../dns/README.md#secrets-and-setup).

- [ ] **You:** `PIHOLE_IP` is `192.168.1.211`: check it is a free LAN address outside the router's DHCP range.
- [ ] **You:** on the NAS, create a Container Manager project from `dns/docker-compose.yml`, with an `.env` holding `PIHOLE_PASSWORD`, `PIHOLE_IP`, `LAN_SUBNET`, `LAN_GATEWAY` and `NAS_PARENT_IF` (`eth0`, or `ovs_eth0` when Open vSwitch is on). Start it.
- [ ] Check: `dig @<PIHOLE_IP> keycloak.lab.local` answers. The admin UI may not answer on HTTPS until its certificate arrives in [part 8](#8-host-certificates) (gap 64); DNS doesn't need it.
- [ ] **You:** on the router, give out `PIHOLE_IP` as the DHCP DNS server and allow port 53 to it from VLANs 10 to 40 ([network rules](DNS-Pi-hole.md#network-rules)). Gap 54: a fallback DNS server keeps working when the NAS is down, but clients that use it don't resolve `lab.local`.
- [ ] Keep `PIHOLE_IP` for `dns_servers` ([part 5](#5-secrets)), the nodes ([part 4](#4-proxmox-nodes)) and `uplink.dns` ([part 12](#12-labs)). The Pi-hole's own certificate comes in [part 8](#8-host-certificates).

## 4. Proxmox nodes

Details: [Bootstrap and deploy, step 1](Bootstrap-and-deploy.md#1-proxmox-nodes).

- [ ] **You:** install Proxmox VE 9.x on pve01, pve02 and pve03, at 10.10.10.11, .12 and .13 on VLAN 10. In the installer's network step, turn on pinning of the interface names, so the LAN port is `nic0` (the naming convention in `ansible/group_vars/proxmox/main.yml`).
- [ ] **You:** put your SSH key on root of each node; Ansible and OpenTofu log in as root with it, through your ssh-agent:
  ```bash
  for ip in 10.10.10.11 10.10.10.12 10.10.10.13; do ssh-copy-id root@$ip; done
  ssh-add -L   # must list that key
  ```
- [ ] `pve_dns_servers: [192.168.1.211]` is set in `ansible/group_vars/proxmox/main.yml`, so start the Pi-hole ([part 3](#3-dns-pi-hole-on-the-nas)) before this part: the nodes' Keycloak sign-in needs `keycloak.lab.local` to resolve, and `proxmox_base` (the next steps) sets each node's DNS from it.
- [ ] On each node, check the cabled port is `nic0`: `ip -br link` shows `nic0` in the `UP` state, and `grep bridge-ports /etc/network/interfaces` names it. If the installer didn't pin the names, run `pve-network-interface-pinning generate` and reboot. `lan_nic: nic0` is the default for every node; only if a node's cabled port has another name, override it (pve03 is a different model, so check it too). `proxmox_base` refuses a name the node doesn't have and changes one node at a time, but a real interface that isn't the cabled one would still cut that node off, and only a console fixes it:
  ```bash
  cp ansible/host_vars/pve01.yml.example ansible/host_vars/pve03.yml   # only if needed: set lan_nic
  ```
- [ ] **You:** form the cluster: `pvecm create` on pve01, then `pvecm add` on pve02 and pve03, while they have no VMs.
- [ ] Configure the hosts, add the `import` and `snippets` content types to `local` (no VM templates are needed: OpenTofu downloads the Debian 13 cloud image in part 6), and create the OpenTofu user, role and token. Run it on the control node: the token's secret is written only on the machine that creates it, to `~/.config/proxmox-cluster/tofu-api-token` ([Secrets](Secrets.md#rotating-the-platform-secrets) if it goes missing):
  ```bash
  (cd ansible && ansible-galaxy collection install -r requirements.yml && ansible-playbook site.yml --limit proxmox)
  ```
- [ ] The same run creates the Proxmox exporter's read-only user and token and writes the secret to `~/.config/proxmox-cluster/pve-exporter-token`. Keep it for [part 5](#5-secrets), then delete the file.

## 5. Secrets

Every secret is created now, before Flux, so that nothing starts without one. Details: [Secrets](Secrets.md).

- [ ] The age key. Put the public key in `.sops.yaml` in place of `REPLACE_WITH_AGE_PUBLIC_KEY`, in both rules. **You:** keep a copy of the private key in your password manager: without it no encrypted file can be read again.
  ```bash
  mkdir -p ~/.config/sops/age && age-keygen -o ~/.config/sops/age/keys.txt
  ```
- [ ] `cp tofu/terraform.tfvars.example tofu/terraform.tfvars` (git-ignored), then set:
  - `pve_api_token`: the contents of `~/.config/proxmox-cluster/tofu-api-token`
  - `ssh_public_key`: your public key
  - `dns_servers = ["192.168.1.211"]` (the Pi-hole, as the example has it): a later change needs the k3s VMs rebooted one at a time
  - `pve_insecure = true` (as the example has it) until [part 8](#8-host-certificates): the nodes start with self-signed certificates.
- [ ] The k3s secrets ([Secrets: Setup, once](Secrets.md#setup-once)): the k3s token (`openssl rand -hex 32`) and the keepalived password (exactly 8 characters):
  ```bash
  cp ansible/group_vars/k3s_servers/secrets.sops.yaml.example ansible/group_vars/k3s_servers/secrets.sops.yaml
  # edit both values, then:
  sops --encrypt --in-place ansible/group_vars/k3s_servers/secrets.sops.yaml
  ```
- [ ] Two Keycloak client secrets, one for `grafana` and one for `proxmox`: `openssl rand -hex 32` twice. Each goes in two files below.
- [ ] The app secrets, from their templates ([Secrets: Adding an app secret](Secrets.md#adding-an-app-secret)):

  | File (from the `.example` beside it) | What goes in |
  |---|---|
  | `gitops/monitoring/secrets.sops.yaml` | `grafana-admin`: a password you choose · `grafana-oauth`: the `grafana` client secret · `alertmanager-telegram`: the bot token and chat ID from part 1 · `pve-exporter-credentials`: the exporter token from part 4, with `verify_ssl: false` (as the example has it) until part 8 |
  | `gitops/apps/keycloak/secrets.sops.yaml` | `keycloak-bootstrap-admin`: a long random password · `keycloak-client-secrets`: both client secrets |
  | `ansible/group_vars/proxmox/secrets.sops.yaml` | `pve_oidc_client_secret`: the `proxmox` client secret |

  Encrypt each with `sops --encrypt --in-place <file>` and delete any plain copy. Uncomment `# - secrets.sops.yaml` in `gitops/monitoring/kustomization.yaml` and `gitops/apps/keycloak/kustomization.yaml`, then commit and push. PAM v2's secret needs its database first: [part 7](#7-gitops).

## 6. VMs and k3s

Details: [Bootstrap and deploy, steps 3 and 4](Bootstrap-and-deploy.md#3-vms) and [Infrastructure](Infrastructure-tofu-ansible.md).

- [ ] The three k3s VMs (k3s-1 to k3s-3, VMIDs 201 to 203, each on its own node). The apply first downloads the pinned Debian 13 cloud image to each node, then waits for each VM's guest agent, which cloud-init installs from the internet on first boot (a few minutes; if it times out, check VLAN 20 reaches the internet and the Pi-hole):
  ```bash
  (cd tofu && tofu init && tofu plan && tofu apply)
  ```
- [ ] keepalived and k3s, one server at a time (run Ansible from `ansible/`, where `ansible.cfg` loads the SOPS plugin). Accept the VMs' host keys first:
  ```bash
  for ip in 10.10.20.21 10.10.20.22 10.10.20.23; do ssh debian@$ip true; done
  (cd ansible && ansible-playbook site.yml)
  ```
- [ ] A kubeconfig for the cluster, pointed at the API address. Keep it outside the repository:
  ```bash
  ssh debian@10.10.20.21 sudo cat /etc/rancher/k3s/k3s.yaml > ~/.config/proxmox-cluster/kubeconfig
  chmod 600 ~/.config/proxmox-cluster/kubeconfig
  sed -i '' 's#https://127.0.0.1:6443#https://10.10.20.20:6443#' ~/.config/proxmox-cluster/kubeconfig
  export KUBECONFIG=~/.config/proxmox-cluster/kubeconfig
  kubectl get nodes   # three servers, Ready
  ```

## 7. GitOps

Details: [Bootstrap and deploy, step 5](Bootstrap-and-deploy.md#5-gitops) and [Kubernetes and GitOps](Kubernetes-and-GitOps.md).

- [ ] The decryption secret, then Flux:
  ```bash
  kubectl create namespace flux-system
  kubectl -n flux-system create secret generic sops-age \
    --from-file=age.agekey=$HOME/.config/sops/age/keys.txt
  export GITHUB_TOKEN=…   # the token from part 1
  flux bootstrap github --owner=morandeirachema --repository=HomeLab --branch=main \
    --path=gitops/clusters/lab --personal
  git pull   # bootstrap pushed gitops/clusters/lab/flux-system to main
  ```
- [ ] Watch it come up: `flux get kustomizations` and `flux get helmreleases -A`. If a release failed while something was missing, kube-prometheus-stack and PAMv2 retry by themselves; for any other, `flux reconcile helmrelease <name> -n <namespace> --force`.
- [ ] PAM v2: once Flux has created the database `pamv2-pg`, follow [its README](../gitops/apps/pam-v2/README.md#before-the-first-reconcile). It reads the generated database password, and `PAM_MASTER_KEY` needs `pam-server -genkey` from the PAMv2 project, which nothing here installs. Encrypt, uncomment the line in `gitops/apps/pam-v2/kustomization.yaml`, push, then `flux reconcile helmrelease pamv2 -n pamv2 --force`.
- [ ] Check the Proxmox exporter is up (`kubectl -n monitoring get pods -l app=pve-exporter`); it now has a writable `/tmp`. If `ProxmoxExporterDown` fires anyway, see open item 11.

## 8. Host certificates

Details: [Bootstrap and deploy, step 8](Bootstrap-and-deploy.md#8-host-certificates).

- [ ] Copy the lab CA and the node certificates out of the cluster, and install them on the nodes:
  ```bash
  mkdir -p ansible/lab-tls   # git-ignored
  kubectl -n cert-manager get secret lab-ca-secret -o jsonpath='{.data.ca\.crt}' | base64 -d > ansible/lab-tls/ca.crt
  for n in pve01 pve02 pve03; do
    kubectl -n cert-manager get secret $n-tls -o jsonpath='{.data.tls\.crt}' | base64 -d > ansible/lab-tls/$n.crt
    kubectl -n cert-manager get secret $n-tls -o jsonpath='{.data.tls\.key}' | base64 -d > ansible/lab-tls/$n.key
  done
  chmod 600 ansible/lab-tls/*.key
  (cd ansible && ansible-playbook site.yml --limit proxmox)
  ```
- [ ] Now turn verification on: `pve_insecure = false` in `tofu/terraform.tfvars`, and `verify_ssl: true` in the exporter's secret (`sops gitops/monitoring/secrets.sops.yaml`, then commit and push).
- [ ] **You:** trust the CA on each machine and browser you use ([Remote access](Remote-access.md#3-trusting-the-certificates)). On a Mac:
  ```bash
  sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain ansible/lab-tls/ca.crt
  ```
- [ ] The Pi-hole's certificate: build `pihole.pem` (key first, then certificate) as in [step 8](Bootstrap-and-deploy.md#8-host-certificates), copy it to `tls/pihole.pem` in the NAS project, and restart the container. Check with `openssl s_client -connect <PIHOLE_IP>:443 -CAfile ansible/lab-tls/ca.crt </dev/null` (look for `Verify return code: 0`), and open `https://pihole.lab.local/admin` in a browser: the certificate holds that name, not the address, unless you add `PIHOLE_IP` in `host-certificates.yaml`. Also check that `http://<PIHOLE_IP>/admin` redirects to HTTPS ([Admin HTTPS](../dns/README.md#admin-https)).

## 9. Keycloak sign-in

Details: [Keycloak lab: Setup](Keycloak-lab.md#setup). The secrets are already in place from part 5.

- [ ] The import: `kubectl -n keycloak get keycloak,keycloakrealmimport` shows `Ready` and `Done`.
- [ ] The Proxmox realm `keycloak` already exists: `site.yml` added it in parts 6 and 8 from the secret you set in part 5. Only if you changed the `proxmox` client's secret since, run `(cd ansible && ansible-playbook site.yml --limit proxmox)` again.
- [ ] **You:** open `https://keycloak.lab.local/admin/` with the `keycloak-bootstrap-admin` account, create a permanent admin in the `master` realm, sign in with it, and delete the temporary one.
- [ ] **You:** in realm `lab` → Client scopes, check that the built-in scopes (`profile`, `email`, `basic`) exist; Grafana and Proxmox need them. The realm import doesn't run again, so if they're missing, fix the code and re-create the realm.
- [ ] **You:** in realm `lab`, create your user with a non-temporary password and add it to `lab-admins`.
- [ ] Sign in to `https://grafana.lab.local` with *Sign in with Keycloak*, and to Proxmox with realm *keycloak*. If it fails: [troubleshooting](Keycloak-lab.md#troubleshooting).

## 10. Monitoring and alerts

Details: [Applications](Applications.md).

- [ ] `kubectl -n monitoring get pods`: all running.
- [ ] Send a test alert ([Applications: Alerts](Applications.md#alerts)) and see it arrive in Telegram. It needs `amtool`, which nothing here installs:
  ```bash
  kubectl -n monitoring port-forward svc/kube-prometheus-stack-alertmanager 9093
  amtool alert add test severity=warning --alertmanager.url=http://localhost:9093
  ```
- [ ] **You:** open `https://uptime.lab.local`. Uptime Kuma has its own login, which you set on the first visit.
- [ ] Know what doesn't alert yet: a cluster that is down as a whole (gap 22).

## 11. Remote access (optional)

Details: [Remote access: Tailscale](Remote-access.md#2-away-from-home-tailscale).

- [ ] Add `tailscale_enabled: true` to `ansible/group_vars/proxmox/main.yml`, and `tailscale_subnet_router: true` to `ansible/host_vars/pve01.yml` (the file from part 4).
- [ ] **You:** create a one-off auth key in the Tailscale admin console, then:
  ```bash
  export TS_AUTHKEY=$(cat)   # paste the key, then Ctrl-D
  make remote
  ```
- [ ] **You:** approve pve01's routes on the *Machines* page. To use `lab.local` names away from home, add the Pi-hole as split DNS for `lab.local`.
- [ ] Go through the [hardening checklist](Remote-access.md#hardening-checklist).

## 12. Labs

Details: [Labs: Build order](Labs.md#build-order), [DevOps lab](DevOps-lab.md#build-it), [Cyber range](Cyber-range.md#build-it). Run everything from the control node, with your key loaded (`ssh-add -L` lists it): the labs put that key on their guests.

- [ ] **You:** on the router, a static route `10.20.20.0/24` via `10.10.30.10`. On the switch, trunk VLANs 120 and 130 to all three nodes, with no IP interface on either ([Reaching the labs](Labs.md#reaching-the-labs)).
- [ ] In `config/labs.yml`: `uplink.dns: [192.168.1.211]` is set (a list; the lab guests can't resolve `lab.local` through the router), and set `storage.vm: local-zfs` if the nodes run ZFS.
- [ ] Build the labs (`make access` already ran in part 4, and gave `local` the `import` content type they need). Check the memory per node with `tofu output guest_memory_mb` in `tofu/labs` ([Memory budget](Labs.md#memory-budget)):
  ```bash
  make labs-init labs-apply
  ssh root@10.10.30.10 true   # accept labgw's host key
  make gateway logs
  ```
- [ ] The DevOps lab ([Build it](DevOps-lab.md#build-it)). Accept all three host keys before `make devops`:
  ```bash
  make control
  make lab LAB=devops CMD=start
  ssh devk3s1 true; ssh devk3s2 true; ssh forge true
  make devops
  export KUBECONFIG=~/.config/proxmox-cluster/devops-kubeconfig && kubectl get nodes   # the lab's own k3s, not the platform's
  make stack
  export KUBECONFIG=~/.config/proxmox-cluster/kubeconfig   # back to the platform, for make pam and the rest
  ```
  From the Mac mini, if the router drops the lab's replies (they come back from labgw directly, gap 48), add a route on the Mac. It lasts until the next restart: `sudo route -n add -net 10.20.20.0/24 10.10.30.10`.
- [ ] **You:** open `http://10.20.20.20:3000/` as `labadmin` (password in `~/.config/proxmox-cluster/forgejo-admin-password`) and change the password ([The forge](DevOps-lab.md#the-forge)). After `make stack`, watch its run under Actions; Grafana is at `http://10.20.20.11:30300/` ([Deploy from CI](DevOps-lab.md#deploy-from-ci-the-monitoring-stack)).
- [ ] The cyber range ([Build it](Cyber-range.md#build-it)): `make kali`, then paste the entry it prints under `labs.cyber.vms` in `config/labs.yml`. **You:** download any targets yourself, and import OVAs with `make unpack OVA=~/…` (the script expands `~` itself). Then:
  ```bash
  make labs-apply
  make lab LAB=devops CMD=stop   # if memory is tight
  make lab LAB=cyber CMD=start
  ```
- [ ] **You:** from the Proxmox console, log in to Kali as `kali`/`kali`, run `passwd`, then [check the isolation](Cyber-range.md#check-the-isolation-first) before anything else. Snapshot the clean state with the lab stopped: `make lab LAB=cyber CMD=stop`, then `make lab LAB=cyber CMD=snapshot NAME=clean`.
- [ ] Once certificates are trusted (part 8), set `proxmox_insecure = false` in `tofu/labs/terraform.tfvars`, or run the make targets with `PROXMOX_VE_INSECURE=false`.

- [ ] The PAM lab ([PAM lab](PAM-lab.md)), once the WALLIX media, the Windows Server ISO and the trial licence are ready. It runs in turns with the labs above: `make pam CMD=start` stops them and k3s-3.
  ```bash
  # upload the files to their nodes (PAM-lab.md, step 3), then in tofu/terraform.tfvars:
  #   pam_lab_enabled = true and pam_lab_media = { ... }
  (cd tofu && tofu plan && tofu apply)   # only with the PAM lab stopped
  export KUBECONFIG=~/.config/proxmox-cluster/kubeconfig
  make pam CMD=start
  make pam CMD=stop
  ```

The CISSP projects need no setup of their own ([CISSP labs](CISSP-labs.md)). The console UI is `make tui`.

## 13. Second brain backups

Details: [backup](../brain/_brain/docs/backup.md#set-it-up), steps 0 to 7. Decide on encryption before anything reaches the NAS: an archive copied in clear text stays there and in the NAS's snapshots.

- [ ] **You:** [step 0](../brain/_brain/docs/backup.md#step-0-harden-the-nas-first): harden the NAS. [Step 1](../brain/_brain/docs/backup.md#step-1-a-share-and-a-user-that-can-do-one-thing): a share `vault-backup` with data checksums, and a user `vaultbackup` that can reach only that share. Keep its password in your password manager.
- [ ] **You:** [step 2](../brain/_brain/docs/backup.md#step-2-connect-the-mac-and-point-the-engine-at-it), 1 and 2: connect `smb://nas.local/vault-backup` from Finder, remember the password in the keychain, and add the volume to Login Items.
- [ ] **You:** [step 3](../brain/_brain/docs/backup.md#step-3-decide-on-encryption-before-the-first-copy-matters): in `~/Notes`, run `./brain backup --set-passphrase`, and put the same passphrase in your password manager.
- [ ] `~/Notes/brain.config.json` (step 2.3, with step 3's switch):
  ```json
  {"backup": {
    "destination": "/Volumes/vault-backup/Notes",
    "mount_url": "smb://vaultbackup@nas.local/vault-backup",
    "encrypt": true
  }}
  ```
- [ ] The first copy, then restart the service so it reads the new settings ([step 4](../brain/_brain/docs/backup.md#step-4-turn-on-the-service-and-prove-the-background-job-can-reach-the-nas)):
  ```bash
  ./brain backup --force
  ./brain backup --list    # a .tar.gz.enc under both staging and destination
  ./brain service install
  ./brain status           # the next morning: a second copy dated today
  ```
- [ ] If `./brain doctor` or `./brain status` counts unencrypted archives, delete them yourself from staging and from the share, once an encrypted copy is on the NAS.
- [ ] **You:** [step 5](../brain/_brain/docs/backup.md#step-5-snapshots-on-the-nas): daily snapshots of the share, immutable if your model offers it. [Step 6](../brain/_brain/docs/backup.md#step-6-an-offsite-copy): Hyper Backup offsite with client-side encryption turned on when you create the task. It can't be turned on later; keep its password and key file in your password manager. [Step 7](../brain/_brain/docs/backup.md#step-7-time-machine-as-an-extra-layer): Time Machine, optional.
- [ ] Prove a restore works: `./brain restore --drill` ([Checking that it works](../brain/_brain/docs/backup.md#checking-that-it-works)).

## 14. Afterwards

- [ ] Everything reconciled: `flux get kustomizations` and `flux get helmreleases -A` are all Ready. On the Mac mini, `./brain doctor` and `./brain status` show no problems.
- [ ] Optional, once nothing pushes to `main` directly: make branch protection apply to administrators too (part 1).
- Once a year, when `TLSCertificateExpiringSoon` fires: install the renewed host certificates (part 8).
- Every 90 days, when `./brain doctor` reminds you: `./brain restore --drill`.
- After `git pull` on the Mac mini: `make brain-vault` (it adds anything new, and checks the notes folder's `.gitignore`), then `./brain service install` in `~/Notes` to restart the engine.
- Upgrades: the pins in [Versions](Versions.md) are checked by hand, except those Dependabot watches (gap 23). To upgrade k3s: [Bootstrap and deploy, step 4](Bootstrap-and-deploy.md#4-hosts-and-k3s).
- What is still missing: [Gaps and open items](Gaps-and-open-items.md#open).
