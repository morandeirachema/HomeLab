# Engine reference

`./brain <command>` from the vault root. `./brain -h` and `./brain <command> -h` print the same in short form.

## Commands

### Everyday

| Command | What it does | Uses a model |
|---|---|---|
| `capture "text" [-t/--title "Title"]` | writes a note to `00-Inbox/`. Without `-t` the file is named by timestamp and gets a real title when filed. `capture -` reads standard input. Prints the path. | no |
| `search "query" [-k 8] [--json] [--private]` | hybrid keyword + meaning search. Prints path, heading, similarity and a 300-character excerpt. `--json` gives full text for scripts and agents. | embeddings (falls back to keywords) |
| `ask "question" [-k 8] [--private]` | Qwen answers from the top `k` pieces and cites notes as `[[Name]]`. | yes |
| `tasks [--due]` | every unchecked `- [ ]` outside `06-Archive/` and `99-Private/`, grouped by note. `--due` lists only tasks with `📅 YYYY-MM-DD` or `due:: YYYY-MM-DD`, soonest first, overdue marked. | no |
| `daily` | creates today's daily note from `Templates/Daily.md` if missing; prints its path. | no |

`--private` includes `99-Private/` in `search` and `ask`. It is for you at the terminal. Agents are told never to pass it.

### Inbox and filing

| Command | What it does |
|---|---|
| `inbox` | triages every inbox note that has no `triaged` key: Qwen proposes `title`, `type`, `tags`, `summary` and `suggested_folder`; search adds up to three `related` links. Existing tags are kept. The body is not changed. |
| `inbox --move` | triage, then move every triaged note to its `suggested_folder`. Timestamp-named captures are renamed to their title and links to the old name are rewritten. The helper keys (`title`, `suggested_folder`, `triaged`) are removed. |
| `mv "path/Note.md" <folder or new path>` | move or rename one note and rewrite every `[[link]]` to it (plain, with folder, alias or heading), also when only the folder changes. Refuses to overwrite or to leave the vault. |
| `eval [-n 20] [--search-only]` | measures the models on notes already filed, writing nothing. Triage: the `-n` newest filed notes are triaged again and the suggested folder compared with the one they are in. Search: each filed note with a `summary` is searched for by it and counted when it comes back in the top five. Run it before and after changing `chat_model` or `embed_model`. |

Qwen's reply is constrained by a JSON schema (fixed lists for type and folder) at temperature 0, and then checked again before anything is written: `type` must be one of note, idea, task, reference, meeting, journal, project, area; `folder` must be one of `filing_folders`; tags are forced to lowercase-kebab-case and capped at five. Anything else falls back to a safe default.

### Reviews

| Command | What it does |
|---|---|
| `digest [YYYY-MM-DD]` | writes the `AI digest` block into that day's note from: the daily note, up to 25 notes modified that day (first 1,500 characters each) and up to 30 open tasks. Ends with a **Recall** line naming `recall_notes` older evergreen notes, rotated daily. Skipped when nothing happened. Rerunning replaces the block. |
| `weekly` | writes the `AI draft` block into `01-Daily/Weekly/YYYY-Www.md` from the daily notes and up to 60 other notes changed in the seven days ending today (the loop uses the seven days ending on `weekly_day`). Creates the note with an empty `My review` section if missing. |
| `dashboard` | rewrites the block in `Home.md`: inbox count, open and overdue tasks, the date of the last backup archive and of the last copy on the destination, active projects, seven most recently changed notes. |
| `doctor [--json] [--limit N] [--private]` | health report, below. Problems in `99-Private/` are counted, not named: cloud agents run `doctor`, so nothing it prints names a private note or what one links to. `--private` names them, for you only. Exit code 1 when it lists broken links, duplicate names or possible secrets. |

`doctor` checks:

| Check | Meaning |
|---|---|
| Broken links | a `[[target]]` that matches no note name and no file name, or a `[[folder/Name]]` whose note has left that folder |
| Possible secrets | a line outside `99-Private/` that looks like a token, key or `password: …`; prints the place, never the value. Add `not-secret` to a line that is a false alarm |
| Private attachments | files in `Attachments/` (or anywhere outside `99-Private/`) that only private notes link to; move them into `99-Private/` |
| Conflict copies | `Name (conflict YYYY-MM-DD)` files that `sync` kept when two devices changed the same file; merge what matters into the original, then move the copy to `06-Archive/` |
| Duplicate note names | two notes with the same file name in different folders; `[[links]]` to them are ambiguous |
| Orphans | notes in the filing folders with no links out and none in |
| Missing frontmatter or type | notes in the filing folders without `type:` |
| Empty notes | under 20 characters of body besides headings |
| Stale inbox | in `00-Inbox/` longer than `stale_inbox_days` |
| Overdue tasks | open tasks whose date has passed |
| No next action | active projects with no open task. A project is a note with `type: project`, or an untyped note at the top of `02-Projects/`; a meeting or idea filed there is not one |
| Backup problems | no destination, stale or missing copy on the NAS, a damaged archive, no restore drill in 90 days, archives left unencrypted after `backup.encrypt` was turned on |
| Not indexed | notes missing from the index or without embeddings |
| Problems in `99-Private/` | how many broken links, duplicate names, conflict copies and unindexed notes the checks above found there; `--private` lists them in their own rows instead |

### Backup and restore

Full guide, including the NAS setup: [backup](backup.md).

| Command | What it does |
|---|---|
| `backup` | writes `<vault folder>-YYYYMMDD-HHMMSS.tar.gz` (here `Notes-…`) (every note, `99-Private/`, `.git`, a `git bundle` of the history, `.obsidian`, `brain.config.json`; not `.brain/`, and not links that leave the vault, such as the engine's: `make brain-vault` restores those) to the staging folder, reads it back to check it, writes a `.sha256` beside it, then copies it to `backup.destination` if that can be reached and verifies the copy against the checksum. Skips the archive when nothing changed. Applies retention in both places. Only one backup runs at a time. |
| `backup --force` | archive even if nothing changed |
| `backup --list` | archives in staging and on the destination, with sizes |
| `backup --verify` | re-hash every archive against its checksum and open the newest; exit code 1 if any is damaged |
| `backup --set-passphrase` | store the encryption passphrase in the macOS login keychain (needed once, only with `"encrypt": true`) |
| `restore --drill` | unpack the newest archive into a temporary folder, check the file count against its manifest, run `git fsck` on the restored history, compare every file with the live vault, report, clean up. Exit code 1 if it fails. |
| `restore [ARCHIVE] --to DIR` | unpack an archive (default: newest) into a new, empty folder. Refuses to write into the live vault or a non-empty folder. |

Staging is `~/Library/Application Support/ObsidianIA/backups` on macOS: outside the vault, so deleting the vault does not delete its archives. Archives are plain `tar.gz`; they can be restored with `tar` alone, and `README-RESTORE.txt` on the destination says how. The engine remembers every folder name it has archived under, so renaming the vault folder does not orphan the older archives on this Mac.

### Plumbing

| Command | What it does |
|---|---|
| `status` | vault path, whether Ollama answers and both models are pulled, index size, inbox count, service state (and a pause, if one is on), the backup dates with any backup problem, last pass / digest / weekly. |
| `index [--rebuild]` | embeds new and changed notes, forgets deleted ones. `--rebuild` starts over. A change of `embed_model`, of its task prefixes, or of the build Ollama holds under that name (a new `ollama pull` or `ollama cp`) triggers a rebuild by itself. |
| `sync` | `git add -A`; holds back (leaves uncommitted) anything in `99-Private/` (but its `.gitkeep`) or `.brain/`, whatever the `.gitignore` says, any file whose new lines look like a secret, and any attachment only private notes use; prints and logs what it held back, never naming a private file, and notifies you once; commits as `vault: auto-sync <time>` if anything else changed. It stops there when the vault has no git remote, which is how `make brain-vault` sets it up. With a remote: `git pull --rebase --autostash`; push if ahead. When the rebase stops on a conflict it is aborted and the remote is merged instead: a file both devices changed keeps this machine's version in place and the other one beside it as `Name (conflict YYYY-MM-DD).md`, you are notified, and `doctor` lists the copies. A pull that fails for another reason (network, authentication) is an error. |
| `pause [--hours 2]` / `resume` | stop the background loop for a while (it ends by itself), for a reorganisation that must not be committed halfway; `status` shows it |
| `run [--once]` | the loop described in [architecture](architecture.md#one-pass-of-the-loop). Only one can run per vault. `--once` does a single pass. |
| `service install` | writes `~/Library/LaunchAgents/com.obsidiania.brain.plist` and starts it: runs at login, restarted if it exits, output to `.brain/brain.log`. Run it again to restart the loop: after a config change, and after a `git pull` in HomeLab that changes the engine, because the running loop keeps the code and the config it started with. The plist holds the path of the HomeLab checkout, so run it again if the checkout moves too. |
| `service uninstall` / `status` / `plist` | stop and remove / show state / print the plist without installing. |

## Configuration: `_brain/config.json`

Missing keys fall back to these defaults, and the shipped `config.json` holds the same values (a test keeps the two equal), so this table is also what a vault runs with until it overrides a key. `_brain/config.json` is in the public HomeLab repository, so this Mac's own values go in `brain.config.json` at the top of the notes folder: any key there wins over the shipped file, and inside `backup` key by key. `backup.destination` and `backup.mount_url` are empty until you fill them in there; `backup.staging` is left out. The running service reads the file at start; restart it after a change (`./brain service install` again).

| Key | Default | Meaning |
|---|---|---|
| `ollama_url` | `http://localhost:11434` | where Ollama listens |
| `chat_model` | `qwen3.5:9b-q4_K_M` | model for triage, ask, digest, weekly |
| `embed_model` | `qwen3-embedding:0.6b` | model for search vectors (multilingual, 1,024 dimensions); changing it, or its task prefixes in `EMBED_PREFIXES`, rebuilds the index. Before 2026-12-13 the default was `nomic-embed-text` |
| `num_ctx` | `16384` | context window requested from Ollama, in tokens; digests send up to 40,000 characters |
| `keep_alive` | `2m` | how long Ollama keeps a model loaded after a call (Ollama's own default is 5 minutes); `0` frees the memory at once, `-1` keeps it loaded |
| `interval_minutes` | `10` | pause between passes of the loop |
| `settle_minutes` | `2` | the loop leaves inbox notes alone until they have been unmodified this long |
| `digest_hour` | `21` | hour (0 to 23) after which the digest and the weekly draft are written |
| `weekly_day` | `6` | review day, Monday = 0 … Sunday = 6; the draft covers the seven days ending on it |
| `git_sync` | `true` | whether the loop commits (and, if the vault has a remote, pulls and pushes) |
| `related_min_similarity` | `0.6` | cosine similarity a note needs to be listed as `related`; it depends on the embedding model (about 0.72 for `nomic-embed-text`), so re-tune it when you change `embed_model` ([how it was set](../../reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md#embedding-switch-measured)) |
| `stale_inbox_days` | `7` | age at which `doctor` reports an inbox note |
| `log_max_mb` | `5` | `brain.log` is cut back to its last 200 KB above this size |
| `recall_notes` | `2` | how many older notes from `05-Notes/` the digest asks you to recall from memory; 0 turns it off |
| `recall_min_days` | `14` | a note must be untouched this long to be offered for recall |
| `index_private` | `true` | `false` keeps `99-Private/` out of `.brain/index.sqlite`, so its text is not stored there unencrypted; `search --private` and `ask --private` then find nothing private |
| `filing_folders` | the four below | folders triage may suggest and `doctor` inspects |
| `backup.enabled` | `true` | whether the loop makes archives at all |
| `backup.destination` | `""` | folder on a second disk, for example `/Volumes/vault-backup/Notes`; empty means archives stay in staging only |
| `backup.mount_url` | `""` | optional `smb://user@nas.local/share`; mounted (with the password saved in the keychain) when the destination is missing and the NAS answers |
| `backup.staging` | `""` | where archives are first written; empty uses the default outside the vault |
| `backup.every_hours` | `6` | minimum time between archives made by the loop |
| `backup.keep_local` | `3` | archives kept in staging |
| `backup.keep_daily` / `keep_weekly` / `keep_monthly` | `7` / `4` / `12` | on the destination: the newest archive of each of the last N days, weeks and months |
| `backup.encrypt` | `false` | encrypt archives with AES-256 before they leave staging; needs `backup --set-passphrase`. While it is on, no unencrypted archive is copied to the destination, and the next backup makes an encrypted one even if nothing changed |
| `backup.warn_days` | `3` | notify when the newest copy on the destination is older than this |
| `backup.drill_days` | `90` | `doctor` reminds you when the last restore drill is older than this |
| `backup.verify_days` | `7` | how often every archive on the destination is re-read against its checksum |

The vault is the folder the engine is called through: `~/Notes/brain` runs `~/Notes/_brain/brain.py`, a link into the HomeLab checkout, and the vault is `~/Notes`. Run from the checkout itself (`brain/` in HomeLab), the engine refuses, so notes never land in the infrastructure repository. `BRAIN_VAULT=/some/path ./brain …` points it at another vault; the service sets it, and the tests use it.

## Files the engine keeps in `.brain/`

| File | Holds | If deleted |
|---|---|---|
| `index.sqlite` | text pieces and vectors, including pieces of `99-Private/` notes | rebuilt by the next `index` |
| `state.json` | last pass, last digest date, last weekly id. Written atomically; a damaged one is logged and treated as empty | today's digest may be written again |
| `held.json` | files the last sync held back | the notification may repeat |
| `paused` | end time of a pause | the pause ends |
| `brain.log` | output of the service | nothing lost |
| `run.lock` | single-instance lock | recreated |

The backup keeps its own state beside the archives in staging, not here: `state.json` (the last archive, copy, verification and drill, and every folder name archived under) and `backup.lock`. Deleting `.brain/` does not touch them.

## Measured on this machine

Apple M4 Mac mini, 16 GB, `qwen3.5:9b-q4_K_M` (6.6 GB) with thinking off, `qwen3-embedding:0.6b`:

| Operation | Time |
|---|---|
| First call after idle (model load) | about 15 s |
| Triage of one note, model warm | 7 to 10 s |
| Daily digest | about 15 s |
| Weekly draft | about 25 s |
| Index of a changed note | under 1 s |
| Full index rebuild, 11 notes (28 pieces) | about 3 s |
| Backup of this vault (about 230 files, 280 KB archive) | under 1 s |
| Restore drill | about 1 s |
| Test suite | about 2 s |

Ollama unloads the model after its idle timeout, so a quiet pass costs nothing: no model call is made when there is nothing new.

## Tests

```sh
python3 -m unittest discover -s _brain/tests -v
```

Run it from the notes folder or from `brain/` in HomeLab; `make brain-test` in HomeLab runs the same on Apple's `python3`. The tests never touch the real vault: they point `BRAIN_VAULT` at a temporary folder.

`test_brain.py` runs against a temporary vault with the model stubbed, and covers property quoting and round trips, damaged state files, missed-digest catch-up, the weekly window, renamed vaults, concurrent backups, folder-qualified links, the secret and private-attachment guards, the private folder kept out of git, out of `doctor`'s output and off the destination in clear text, pause, backup (archive contents, retention, verified copy, damaged archives, restore, drill, encryption, alerts), frontmatter round trips, chunking, link parsing and rewriting, capture, tasks, keyword search and private filtering, doctor, dashboard, triage sanitising, settle time, error isolation, the job schedule (including catch-up), the launchd plist, every command as typed (arguments, output, exit codes, usage errors), the digest and weekly with a stubbed model, the model call's request and reply checks, `backup --list` and `--verify`, and that index connections are closed.

`test_docs.py` keeps the documentation in step with the engine: every relative link and heading anchor resolves; every command and option is in this reference; every command an agent may use is in `AGENTS.md`; every config key is documented and the shipped `config.json` has no unknown keys; every playbook has both entry points with the same description and is named in `AGENTS.md` and `CLAUDE.md`; playbooks that move or sync notes pause first; and no doc hard-codes a test count. A failure names the file to fix.

CI runs both with warnings as errors (`python -W error`) on Python 3.12 and the latest 3.x, and on a macOS runner's `/usr/bin/python3`, the interpreter the service uses; it also runs `shellcheck` on the `brain` launcher and `link-vault.sh`, and a smoke test: `link-vault.sh` builds a notes folder twice (the second run must change nothing), the folder has no git remote, the engine runs through the links, and it refuses to run from the checkout. The workflow is `.github/workflows/brain.yml` in HomeLab and runs when anything under `brain/` changes. The notes are in no repository CI can see.

Line coverage, with nothing to install:

```sh
python3 -m trace --count --missing --summary -C /tmp/brain-cov --ignore-dir="$(python3 -c 'import sys; print(sys.prefix)')" \
  --module unittest discover -s _brain/tests | grep brain.py
```
