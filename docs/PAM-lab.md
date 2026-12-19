# PAM lab: WALLIX, Keycloak and Active Directory

Two WALLIX Bastions, two WALLIX Access Managers, Keycloak (already in k3s) and an Active Directory domain controller, on VLAN 40. The lab runs in turns with the other labs: its four appliances fit only with k3s-3 stopped ([Labs: Two labs, one at a time](Labs.md#two-labs-one-at-a-time)).

| VM | VMID | Node | Address | Size | Boots from |
|---|---|---|---|---|---|
| `ad-dc` | 300 | pve02 | 10.10.40.45 | 2 cores, 2 GB, 64 GiB | the Windows Server ISO (Server Core) |
| `bastion-1` | 301 | pve01 | 10.10.40.41 | 2 cores, 4 GB, 50 GiB | WALLIX's KVM image (`qcow2`) |
| `bastion-2` | 302 | pve03 | 10.10.40.42 | 2 cores, 4 GB, 50 GiB | the same image, imported again |
| `am-1` | 303 | pve02 | 10.10.40.43 | 2 cores, 4 GB, 50 GiB | the Access Manager image |
| `am-2` | 304 | pve03 | 10.10.40.44 | 2 cores, 4 GB, 50 GiB | the Access Manager image |

The code: `pam_lab_enabled`, `pam_lab_vms` and `pam_lab_media` in `tofu/variables.tf`, the `pam_lab` resource in `tofu/main.tf`, and `scripts/pam-lab.sh` (`make pam`). The addresses are set inside each guest; VLAN 40's gateway is the router, `10.10.40.1`. PAMv2's NetworkPolicy already allows egress to VLAN 40.

## Before the trial clock starts

1. **Get the media.** From the WALLIX support portal: the Bastion KVM image and the Access Manager image, with their signature files, and the licence process. From Microsoft: the Windows Server evaluation ISO (180 days). Verify each download.
2. **Read the sizing article** on the WALLIX support portal (`support.wallix.com/s/article/Wallix-Bastion-sizing`): the Bastion 12 deployment guide gives no figures and points there. The 4 GB, 50 GB and 2 CPU above come from Bastion 10.0's quick start and Access Manager 5.2's release notes ([Gaps](Gaps-and-open-items.md), open item 61).
3. **Upload each file to the node of each VM that uses it**, as `local` storage is per node: the Bastion image to pve01 and pve03 (content type `import`), the Access Manager image to pve02 and pve03, the ISO to pve02 (content type `iso`). If `local` doesn't offer `import` yet, add it on any node, keeping the types it has: `pvesm set local --content iso,vztmpl,backup,import`.
4. **Turn the lab on in `tofu/terraform.tfvars`** (the example file shows the form):

   ```hcl
   pam_lab_enabled = true
   pam_lab_media = {
     "bastion-1" = { image = "local:import/<bastion image>.qcow2" }
     "bastion-2" = { image = "local:import/<bastion image>.qcow2" }
     "am-1"      = { image = "local:import/<access manager image>" }
     "am-2"      = { image = "local:import/<access manager image>" }
     "ad-dc"     = { iso = "local:iso/<windows server>.iso" }
   }
   ```

   Then `tofu plan` and `tofu apply` in `tofu/`. The VMs are created stopped. Later applies leave every VM's power alone, so one during the lab doesn't start k3s-3.

   Once Windows is installed on `ad-dc`, replace its entry with `"ad-dc" = { installed = true }`: the CD drive goes, and the ISO can be deleted.

## Run it

```sh
make pam CMD=start    # stop the other labs, drain and stop k3s-3, start the five VMs
make pam CMD=status
make pam CMD=stop     # stop the five VMs, start k3s-3, wait for it, uncordon it
make lab LAB=pam CMD=snapshot NAME=clean   # with the lab stopped
```

`make pam` needs `kubectl` and `jq`, with `KUBECONFIG` pointing at the platform cluster (`~/.config/proxmox-cluster/kubeconfig`, not the DevOps lab's). It refuses to stop k3s-3 unless k3s-1 and k3s-2 are Ready, because etcd needs two of three. While the lab runs, the cluster has no spare: losing another node stops the API. Pods whose local-path volume is on k3s-3 wait until it is back: check `kubectl get pods -A -o wide` before starting if Prometheus or a Postgres primary lives there.

What `start` does, in order: stop the other labs, drain k3s-3, silence its alerts for 24 hours, stop it, start the five VMs (the DC first: VMID order is boot order). The silences cover its VM, its node and its etcd member, plus `TargetDown` and `etcdMembersDown` for the whole cluster, since those carry no node label; other alerts, such as pods left Pending, still reach Telegram. They come after the drain because the drain can move the Alertmanager pod, which keeps silences only in memory: if Alertmanager restarts during the lab, k3s-3's alerts return until you silence them again in its UI. If a PodDisruptionBudget blocks the drain (a CloudNativePG primary can), it stops there, before any silence: the other labs are already stopped, and k3s-3 is cordoned but still running.

Only `make pam` starts or stops the lab or k3s-3: `make lab LAB=pam` takes only `status`, `snapshots`, `snapshot` and `rollback` (a rollback leaves the guests stopped), the console UI only shows the lab's guests, and while the lab runs they refuse to start any other lab. Tailscale's subnet router advertises VLAN 40, so the lab is reachable away from home once that route is approved.

## Build notes

- **Bastion HA** in version 12 is database replication over SSH (port 2242) between IPv4 addresses, in Master/Master mode for exactly two Bastions on the same version. Don't make `bastion-2` by cloning `bastion-1`: replication fails on clones. If `bastion-replication --prerequisite-check` complains about a UUID with two imports of the same image, install `bastion-2` from WALLIX's ISO instead (`iso` in place of `image`).
- **Access Manager**: check whether the current version still wants three network interfaces (the 4.0 guide did). Each VM has one; add more in `tofu/main.tf` if so.
- **The domain controller** gets a SATA disk and an e1000 NIC, so Windows installs without the VirtIO drivers. Install Server Core, set `10.10.40.45`, and promote it. It is the domain's DNS; the Pi-hole can forward the domain to it.
- **Keycloak** federates the domain through LDAP (User federation), and Access Manager can sign in through Keycloak. Check in the WALLIX 12.x documentation whether that is SAML or OpenID Connect. See the [Keycloak lab](Keycloak-lab.md).
- The appliances' own configuration isn't code ([Not managed as code](Not-managed-as-code.md)). Keep notes in the wiki.

The WALLIX trial lasts one month, according to a review site. Confirm with WALLIX.
