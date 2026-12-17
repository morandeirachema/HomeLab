# Backup and restore

How the vault is protected, how to finish the setup on your Synology NAS, and how to get everything back. Written for this setup: a Mac mini at home, a NAS on the same network (`nas.local`, SMB), and notes that are in no git remote: GitHub has the engine, never the notes.

**On a laptop** the loop runs only while the lid is open and the NAS is reachable only at home. Archives wait in staging and are copied when you are back; missed digests are caught up for up to seven days. Two things to adjust if you travel: raise `keep_local` so staging holds every archive made while away (at 4 a day, a week away needs about 28), and expect the stale-copy notification after `warn_days` (3) days away.

The research behind the choices, with sources, is in [the research report](../../reports/Obsidian%20second%20brain%20and%20NAS%20backup.md).

## Where you stand today

| Copy | Holds | State |
|---|---|---|
| The vault on the Mac | everything | live |
| Staging archives on the same Mac | everything, last 3 versions | works, but only when run by hand: the newest is from 2026-12-08, because the service that makes one every 6 hours is not installed ([setup, step 7](setup.md#7-the-background-service)) |
| The engine, on GitHub | the engine, rules and docs (public HomeLab repo). **No notes** | working |
| NAS share | everything, versioned | **not set up yet: steps 1 to 4 below** |
| Offsite copy of the NAS share | everything including `99-Private/` | not set up: step 6 |
| Time Machine | the whole Mac | not configured on this Mac: step 7 |

The one fact that drives the design: **no note is on GitHub.** Until the NAS copy exists, every note, private or not, lives on one disk.

## The target: 3-2-1-1-0

Three copies, two kinds of storage, one offsite, one that cannot be altered, zero unverified backups.

| Rule | How this setup meets it |
|---|---|
| 3 copies | Mac, NAS, offsite |
| 2 media | Mac SSD, NAS disks |
| 1 offsite | Hyper Backup of the NAS share (step 6) |
| 1 immutable | NAS snapshots (the backup user cannot change them; immutable snapshots on models that support it) |
| 0 errors | every archive is read back and checksummed when made, when copied, and weekly after; restore drills |

What each layer saves you from:

| Something goes wrong | What saves you |
|---|---|
| You or an agent delete or mangle a note | `git log` for that note; or any archive |
| Something wrecks `99-Private/` | staging archive; NAS archive |
| The Mac's disk dies, or the Mac is stolen | NAS archive (everything) |
| Malware on the Mac encrypts the vault and overwrites the files on the share | NAS snapshots from before it happened |
| The NAS dies | the Mac is still fine; the offsite copy |
| Fire or theft takes both | the offsite copy only: set up step 6 |

## What `./brain backup` does

1. Reads the whole vault except the rebuildable index: every note, `99-Private/`, `.git`, `.obsidian`, `brain.config.json`. Links that leave the vault are left out: the engine and the rulebook are links into the HomeLab checkout, a restore refuses links to outside its folder, and `make brain-vault` puts them back. GitHub has the engine.
2. Adds a `git bundle` of the full history, a consistent copy even if something commits while `.git` is being read.
3. Writes `Notes-YYYYMMDD-HHMMSS.tar.gz` to staging: `~/Library/Application Support/ObsidianIA/backups`, outside the vault so deleting the vault does not take its archives with it.
4. Optionally encrypts it (step 3).
5. Reads the archive back, counts its entries against what went in, and writes a SHA-256 checksum file beside it.
6. If the NAS folder is reachable: copies to a temporary name, re-reads the copy from the NAS, compares the checksum, and only then gives it its real name. Writes `README-RESTORE.txt` there.
7. Prunes: staging keeps the last 3; the NAS keeps the newest archive of each of the last 7 days, 4 weeks and 12 months.
8. Once a week re-reads every archive on the NAS against its checksum.

With the service on, an archive is made every 6 hours if anything changed, and copying is retried every 10 minutes until it succeeds. `Home.md`, `./brain status` and `./brain doctor` show the date of the last archive and the last NAS copy. If the NAS copy is more than 3 days old, or an archive fails its checksum, you get a macOS notification and a line in the log.

## Set it up

Steps 0 to 4 take about 40 minutes and give you a verified, versioned copy on the NAS. Steps 5 to 7 add depth.

### Step 0: Harden the NAS first

A backup target that can be broken into is not a backup. In autumn 2026 ransomware hit Synology units that were reachable from the internet and behind on updates; the flaw needed no password.

In DSM, as an administrator:

| Do | Where |
|---|---|
| Update DSM, and turn on automatic installation of important updates | Control Panel → Update & Restore |
| Remove any port forwarding or UPnP mapping to the NAS on your router | your router |
| Leave QuickConnect off unless you truly need it; leave SSH and the rsync service off | Control Panel → External Access; Terminal & SNMP; File Services |
| Disable the default `admin` account | Control Panel → User & Group → admin → Edit |
| Enforce 2-factor authentication for administrators | Control Panel → Security → Account |
| Turn on Auto Block | Control Panel → Security → Protection |
| Turn on the firewall: allow your LAN subnet, deny the rest | Control Panel → Security → Firewall |
| Run Security Advisor and fix what it flags | Security Advisor |

### Step 1: A share and a user that can do one thing

First check that the volume is **Btrfs** (Storage Manager shows it). Snapshots and checksums need it; an ext4 volume cannot be converted.

1. **Control Panel → Shared Folder → Create.** Name: `vault-backup`. Tick **Enable data checksum for advanced data integrity** now; it cannot be turned on later. Enable the recycle bin. Leave folder encryption off (step 3 explains why).
2. **Control Panel → User & Group → Create.** Name: `vaultbackup`, a long random password saved in your password manager, not in the administrators group. Permissions: Read/Write on `vault-backup`, No access on everything else.
3. **Control Panel → File Services → SMB → Advanced Settings:** minimum protocol SMB2 or higher.
4. **Storage Manager → Storage → Schedule Data Scrubbing:** every few months.

### Step 2: Connect the Mac and point the engine at it

1. Finder → Go → Connect to Server (`Cmd K`) → `smb://nas.local/vault-backup` → log in as `vaultbackup` and tick **Remember this password in my keychain**.
2. So it is there after a restart: System Settings → General → Login Items → add the mounted `vault-backup` volume.
3. In `brain.config.json` at the top of the notes folder (create it; it overrides the engine's `_brain/config.json`, which is in the public HomeLab repo and must not hold your NAS details):
   ```json
   {"backup": {
     "destination": "/Volumes/vault-backup/Notes",
     "mount_url": "smb://vaultbackup@nas.local/vault-backup"
   }}
   ```
   `mount_url` lets the engine remount the share by itself when it is missing.
4. If the archives will be encrypted (step 3, recommended), do step 3 now and come back: an archive copied before holds `99-Private/` in clear text and stays on the NAS, and in its snapshots, until you delete it. Then run it:
   ```sh
   ./brain backup
   ./brain backup --list
   ```
   You should see `copied Notes-….tar.gz.enc to /Volumes/vault-backup/Notes and verified it` (`.tar.gz` without encryption), and the archive listed under both `staging` and `destination`.

The engine will not write under `/Volumes/vault-backup` unless that path is a real mounted volume. A folder left behind by a lost connection is your local disk, and filling it with "backups" is a classic silent failure.

### Step 3: Decide on encryption before the first copy matters

The archives contain `99-Private/` in clear text. Three options:

| Option | Protects against | Cost |
|---|---|---|
| **Encrypt on the Mac** (recommended) | anyone who gets at the NAS, its disks, or the offsite copy | a passphrase you must not lose |
| Encrypted shared folder on the NAS | theft of the NAS disks | snapshots of it cannot be browsed; restoring is clumsier |
| Nothing | nothing | fine only if the NAS is physically safe and you add no offsite copy |

To encrypt on the Mac:

```sh
./brain backup --set-passphrase     # asks twice; stored in your login keychain
```

Put the same passphrase in your password manager now. If the Mac dies, the keychain dies with it, and without the passphrase every archive is noise. Then set `"encrypt": true` in the `backup` block and run `./brain backup --force`. Archives now end in `.tar.gz.enc`.

From then on the engine never copies an unencrypted archive to the NAS, and if the newest archive is one, the next backup makes an encrypted one even when nothing changed. Archives made before stay where they are: `./brain doctor` and `./brain status` count them until they are gone. Once an encrypted copy is on the NAS, delete them yourself from staging (`~/Library/Application Support/ObsidianIA/backups`) and from the share, with their `.sha256` files; a NAS snapshot taken meanwhile holds them too. The engine leaves that to you: deleting archives is not its job, nor an agent's.

What it is: AES-256-CBC through the system `openssl`, key derived with PBKDF2 (600,000 rounds). It needs nothing installed, and any Mac, Linux box or the NAS itself can decrypt it. Its limit: this mode has no built-in tamper detection, so integrity rests on the checksum file, which catches corruption but not a deliberate forger. The research report prefers `age` with a public key, because then no secret is needed on the Mac at backup time; that would be the next improvement and is listed in [gaps](gaps.md).

### Step 4: Turn on the service and prove the background job can reach the NAS

```sh
./brain service install
tail -f .brain/brain.log        # wait for one pass
./brain status
```

A job started by macOS in the background does not have the same privacy permissions as your terminal. On the first pass macOS may ask whether **python3** may access files on a network volume, or devices on your local network. Allow both. If the log says `backup failed` with a permission error and no prompt appeared, open System Settings → Privacy & Security → Files & Folders (and Local Network) and enable `python3` there.

The service runs on Apple's `/usr/bin/python3` because its path never changes, so these permissions survive upgrades.

Check again the next morning: `./brain status` should show today's date for both the archive and the second copy. This step is the one part of the chain that could not be tested from here; see [not verified](#not-verified-here).

### Step 5: Snapshots on the NAS

Archives are already versioned by name. Snapshots add something different: history that the `vaultbackup` user, and therefore anything running on the Mac, cannot change.

1. Install **Snapshot Replication** from Package Center.
2. Snapshots → select `vault-backup` → Settings → Schedule: daily.
3. Retention: the grandfather-father-son policy. A reasonable start: keep all for 7 days, dailies for a month, weeklies for three months, monthlies for a year.
4. If your model offers **immutable snapshots** (mostly Plus models and above, DSM 7.2 or later): enable with a protection period of 7 to 14 days. During that time nobody can delete them, not even an administrator with a stolen password.
5. Settings → Advanced → **Make snapshot visible**, so a read-only `#snapshot` folder appears in the share.

### Step 6: An offsite copy

Without this, a fire or burglary that takes Mac and NAS together takes `99-Private/` for good.

**Hyper Backup → + → Data backup task → select `vault-backup`.**

| Destination | Notes |
|---|---|
| Backblaze B2 (as S3 storage with a custom server URL) | first 10 GB free; this vault costs nothing |
| Synology C2 | most integrated; check current prices |
| A USB disk, unplugged after each run and kept elsewhere | simplest; a true offline copy |

Settings that matter:

- **Client-side encryption: on, at creation.** It cannot be enabled later, and its password cannot be changed or recovered. Store password and key file in your password manager, outside both the NAS and the vault.
- Rotation: Smart Recycle.
- Integrity check: scheduled, with **Check data** on.

If you encrypted on the Mac in step 3 the archives are encrypted twice here. That is harmless, and it means the offsite provider never sees even file names.

### Step 7: Time Machine as an extra layer

Worth having for the rest of the Mac (the Ollama models, your settings, the HomeLab checkout). Not to be relied on alone: it has a record of stopping quietly, especially to network shares.

1. A **separate** shared folder, for example `timemachine`, no recycle bin, no folder encryption, with its own user and a quota of two to three times the Mac's used space.
2. Control Panel → File Services → Advanced → **Enable Bonjour Time Machine broadcast via SMB**, pointing at that folder.
3. On the Mac: System Settings → General → Time Machine → add the disk, and turn on **Encrypt backups**.
4. Once a month, look at the date of the last backup.

Time Machine also captures `99-Private/` and Claude Code's session transcripts in `~/.claude/projects/`, which is why its own encryption should be on.

## Checking that it works

Nothing automatic can tell you a backup is good the way a restore can.

| When | What | How |
|---|---|---|
| Every archive | readable, complete, checksummed, copy verified | automatic |
| Weekly | every archive on the NAS re-read against its checksum | automatic; on demand `./brain backup --verify` |
| Monthly | bring one note back from a NAS snapshot | `#snapshot` in the share, or Snapshot Replication → Recovery → Browse |
| Quarterly, and after a macOS upgrade | a restore drill | `./brain restore --drill` |
| Yearly | pretend the NAS is gone | fetch the offsite copy onto another machine; find every password from outside the NAS |

The drill unpacks the newest archive into a temporary folder, counts files against the archive's own manifest, runs `git fsck` on the restored history, verifies the bundle, compares every file with the live vault, and cleans up:

```
archive   Notes-20261208-173536.tar.gz
made      2026-12-08T17:35:36 on Mac-mini
unpacked  251 files, 43 Markdown files
git       history intact, bundle verifies
vs today  61 identical, 0 changed since, 0 new since
DRILL PASSED: this backup can be restored
```

`./brain doctor` reminds you when the last drill is more than 90 days old. The intervals are convention; every source agrees you must test, none proves how often.

## Getting things back

### One note you deleted or broke

Fastest, for anything outside `99-Private/`:

```sh
git log --oneline -- "05-Notes/The note.md"         # find a good version
git checkout <commit> -- "05-Notes/The note.md"     # bring it back
```

For a private note, or uncommitted work:

```sh
./brain backup --list
./brain restore --to ~/Desktop/rescue                # newest archive, into a new empty folder
./brain restore Notes-20261201-090000.tar.gz --to ~/Desktop/rescue   # or a specific one
```

Then copy the file back from `~/Desktop/rescue/Notes/`. `restore` never writes into the live vault.

### The whole vault, on this Mac

```sh
./brain service uninstall                      # stop the jobs first
mv ~/Notes ~/Notes.broken  # keep the damaged copy until you are sure
cd ~ && tar -xzf "/Volumes/vault-backup/Notes/Notes-YYYYMMDD-HHMMSS.tar.gz"
make -C ~/code/HomeLab brain-vault   # re-creates the links to the engine if they are missing
cd ~/Notes && ./brain index && ./brain service install
```

### A new Mac, with nothing but the NAS

Every archive folder contains `README-RESTORE.txt` with these commands, so you do not need this page:

```sh
shasum -a 256 -c Notes-YYYYMMDD-HHMMSS.tar.gz.sha256
tar -xzf Notes-YYYYMMDD-HHMMSS.tar.gz
# encrypted archives:
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 -in Notes-….tar.gz.enc | tar -xz
```

Then follow [setup](setup.md#a-second-mac-or-a-new-one): clone HomeLab, run `make brain-vault` to link the engine into the restored folder, install Ollama, pull the two models, run `./brain index` and `./brain service install`. The archive contains the notes' git history.

### The NAS is dead

Nothing is lost while the Mac lives. Replace the NAS, redo steps 0 to 2, run `./brain backup --force`. If Mac and NAS are both gone, the notes come back only from the offsite copy (Hyper Backup Explorer for a USB or C2 repository; a B2 repository has to be downloaded first).

### The restored `.git` is damaged

Each archive carries the same history as a bundle:

```sh
git clone .backup-history.bundle recovered-history
```

## Not verified here

Honest limits of what was tested when this was built:

| Item | State |
|---|---|
| Archive, checksum, copy to a second folder, prune, restore, drill, encryption | tested on this Mac, including a by-hand restore with a different OpenSSL build, and covered by the automated tests |
| Copy to the real NAS share | **not tested**: the share and user do not exist yet |
| Mounting the share from the background service with `mount_url` | not tested; behaviour when the password is missing from the keychain is unknown |
| macOS privacy prompts for the background job | not tested; Apple documents no exact behaviour for this case |
| Reading the passphrase from the keychain inside the background job | works from a terminal on this Mac; one report describes it hanging on macOS 26. If it fails, the backup fails loudly and you are notified |
| Notifications | one was sent without error; whether it shows depends on Script Editor's notification permission |
| DSM menu paths | from Synology's documentation for DSM 7.2 to 7.4, not clicked through on your NAS |
| Whether Finder shows `#snapshot`, and Hyper Backup Explorer on macOS 27 | undocumented; try them in your first monthly check |

## Sources

- 3-2-1: [US-CERT, Data Backup Options (2012)](https://www.cisa.gov/sites/default/files/publications/data_backup_options.pdf); 3-2-1-1-0: [Veeam](https://www.veeam.com/blog/321-backup-rule.html)
- Git and sync services: [Git FAQ](https://git-scm.com/docs/gitfaq); bundles: [git-bundle](https://git-scm.com/docs/git-bundle)
- Obsidian: [Back up your files](https://obsidian.md/help/backup), [Sync your notes](https://obsidian.md/help/sync-notes)
- Synology: [security checklist](https://kb.synology.com/en-us/DSM/tutorial/How_to_add_extra_security_to_your_Synology_NAS), [shared folders](https://kb.synology.com/en-us/DSM/help/DSM/AdminCenter/file_share_create?version=7), [snapshots](https://kb.synology.com/en-us/DSM/help/SnapshotReplication/snapshots?version=7), [Hyper Backup settings](https://kb.synology.com/en-us/DSM/help/HyperBackup/data_backup_settings?version=7), [Time Machine](https://kb.synology.com/en-us/DSM/tutorial/How_to_back_up_files_from_Mac_to_Synology_NAS_with_Time_Machine), [advisory SA-24:20](https://www.synology.com/en-global/security/advisory/Synology_SA_24_20)
- 2026 ransomware campaign: [BleepingComputer](https://www.bleepingcomputer.com/news/security/synology-warns-customers-of-ongoing-c3rb3r-ransomware-attacks/)
- Backblaze B2 with Hyper Backup: [Backblaze docs](https://www.backblaze.com/docs/cloud-storage-integrate-synology-hyper-backup-with-backblaze-b2)
- Encryption: [OpenSSL enc](https://docs.openssl.org/3.5/man1/openssl-enc/), [OWASP password storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), [age](https://github.com/FiloSottile/age)
- Time Machine failing silently: [The Eclectic Light Company](https://eclecticlight.co/2026/01/15/how-time-machine-backups-can-fail-silently/)
- macOS privacy for background jobs: [Apple TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy)
