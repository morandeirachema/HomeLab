# Troubleshooting

Start with `./brain status`, then `tail -50 .brain/brain.log`.

| Symptom | Cause | Fix |
|---|---|---|
| `ollama  DOWN` | Ollama is not running | on the Mac mini, where HomeLab's launch agent runs it: `launchctl kickstart -k gui/$(id -u)/com.lab.ollama` (its errors are in `/tmp/com.lab.ollama.err.log`). Elsewhere open the Ollama app, or `ollama serve`. The loop retries every pass by itself. |
| `error: … is the engine's source in the HomeLab repo, not a notes folder` | `./brain` was run in `brain/` of the HomeLab checkout | run it in the notes folder (`cd ~/Notes`); `make brain-vault` creates or updates that folder |
| `./brain: No such file or directory`, or the links in the notes folder are broken | the HomeLab checkout was moved or deleted; the links hold its path | `make brain-vault` in the checkout's new place, then `./brain service install`, because the service's plist holds the old path too |
| `make brain-vault` prints `skip …: a real file or folder is there` | something that is not a link sits where a link belongs (a copied `AGENTS.md`, for example) | move it away and run `make brain-vault` again |
| An engine change pulled in HomeLab shows in the terminal but not in the background | the running loop keeps the code it started with | `./brain service install` again |
| `MISSING: ollama pull …` | model not downloaded | run the command shown |
| `ollama pull` stalls at a few percent or times out | Ollama's file storage (Cloudflare R2) is unreachable from this network; seen on 2026-12-13, likely the blocking of Cloudflare addresses during football matches (inferred) | retry later, the pull resumes; for the embedding model use the Hugging Face route in [setup](setup.md#2-ollama-and-the-two-models) |
| `zsh: command not found: …` after pasting setup commands | prose or comments were pasted along with the commands | harmless; paste only the command lines |
| `This server does not support embeddings` in the log | `embed_model` is set to a chat model | set it to an embedding model such as `qwen3-embedding:0.6b` |
| Search finds only exact words | embeddings unavailable when the notes were indexed | start Ollama, then `./brain index` (notes without vectors are retried) |
| Search results look unrelated after changing `embed_model` | the model's task prefixes are unknown to the engine, or Ollama pools it wrongly | check `EMBED_PREFIXES` in `brain.py` has a row for its family; if off-topic queries score as high as real matches, try another build |
| Triage suggests no `related` notes, or unrelated ones, after changing `embed_model` | `related_min_similarity` was tuned for the old model | re-tune it ([agents, changing models](agents.md#changing-models)) |
| `./brain eval` prints `no filed note has a summary to search by` | notes filed by hand or before triage carry no `summary` | expected in a young vault; compare models with your own questions as in [the model report](../../reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md#embedding-switch-measured) |
| Inbox note never gets triaged | still being edited, or its frontmatter is too complex | wait `settle_minutes` after the last edit; look for `skipped … frontmatter too complex` in the log and simplify the frontmatter |
| Inbox note shows `failed: model did not return JSON` | the model produced something unusable | it is retried next pass; if it repeats, the note is probably huge or odd, file it by hand |
| No digest tonight | nothing was touched and the daily note is empty, or the Mac slept through 21:00 | expected; a missed digest is written on the next pass the following day. Force one with `./brain digest` |
| Digest mentions notes you did not touch | a bulk edit or reorganisation committed that day, or files copied in that git does not track yet | committed notes are dated by their commits; see [gaps](gaps.md#digest-and-weekly) |
| `another brain run is active` | the service is already running the loop | use `./brain run --once` only with the service stopped, or just let the service work |
| A note named `… (conflict YYYY-MM-DD).md` appeared | the same file changed on two devices; sync kept both | merge what matters into the original, then `./brain mv` the copy to `06-Archive/` |
| `sync failed: git pull failed` (only with a remote; this vault has none) | the remote cannot be reached or refused the login | `./brain sync` to see git's message; fix the network or the credentials |
| `sync failed: git push failed` (only with a remote) | no network or expired credentials | `git push` by hand to see the real error. The loop never prompts for a password. |
| Service installed but nothing happens | it crashed at start, or it is paused | `./brain status` shows a pause (`./brain resume` ends it); otherwise `./brain service status`, then read `.brain/brain.log`; `./brain run --once` in a terminal shows the error directly |
| `state: … could not be read` in the log | a state file was damaged (a crash mid-write before atomic writes, a disk error) | nothing to do: it is treated as empty and rewritten; at worst a digest is written twice |
| `sync: held back …` in the log, or a notification "Not committed" | a new line looks like a token, key or password, or an attachment is used only by private notes | `./brain doctor` lists them. Remove the secret (and rotate it if it was ever pushed), or add `not-secret` to a line that is a false alarm; move private attachments into `99-Private/`. The rest of the vault keeps syncing |
| `held back N file(s) in 99-Private/ or .brain/` | the notes folder's `.gitignore` lacks the rules that keep them out of git, or git tracked them before the rules existed | `make brain-vault` in HomeLab adds the rules, and tells you how to untrack files git already holds. Nothing private was committed: sync held them back |
| Properties show as invalid in Obsidian | a value written before 2026-12-08 that starts with `*`, `-`, `@`, `!` or `%` | put double quotes around that value; the engine now quotes such values itself |
| macOS privacy prompts name `python3` | the service always runs on Apple's `/usr/bin/python3`, whatever Python you use in the terminal | allow it once; the grant survives upgrades of other Pythons |
| Config change has no effect | the service read the config at start | `./brain service install` again |
| `doctor` reports a broken link you just created by renaming | renamed outside Obsidian | `./brain mv` renames and fixes links; or fix the link by hand |
| Obsidian shows `AGENTS.md`, `_brain/` in search | ignore filters not applied | Settings → Files and links → Excluded files; `make brain-vault` copies these into `.obsidian/app.json` when it creates the folder |
| Antigravity does not list the skills | old version, or skills not reloaded | start a new conversation or reload skills; needs a version that reads `.agents/skills/` |
| Claude asks permission for every `./brain` call | no allow rule | add the optional settings in [agents](agents.md#permissions-that-enforce-the-rules) |

## Backup

| Symptom | Cause | Fix |
|---|---|---|
| `backup: no destination set` | `backup.destination` is empty | follow [backup, steps 1 and 2](backup.md#set-it-up) |
| `the destination cannot be reached now` although the NAS is on | the share is not mounted, or a leftover folder sits at `/Volumes/vault-backup` and the real mount became `vault-backup-1` | eject the share in Finder, check `/Volumes` is clean, reconnect with `Cmd K`; the engine refuses to write to a path that is not a real mount |
| Works in the terminal, `backup failed` with a permission error in `brain.log` | the background job lacks macOS privacy permission | System Settings → Privacy & Security → Files & Folders and Local Network → enable `python3`; then `launchctl kickstart -k gui/$(id -u)/com.obsidiania.brain` |
| `backup.encrypt is on but no passphrase is stored` | passphrase missing from the keychain, or the background job cannot read it | `./brain backup --set-passphrase`; if it works in the terminal but not in the service, see the row above and [not verified](backup.md#not-verified-here) |
| `could not decrypt … (wrong passphrase?)` | the keychain passphrase is not the one the archive was made with | use the one in your password manager: `BRAIN_BACKUP_PASS='…' ./brain restore --drill` |
| `DAMAGED` in `backup --verify`, or a notification about a failed checksum | the file on the NAS no longer matches what was written | delete that archive and its `.sha256` on the NAS; run `./brain backup --force`; run a data scrub on the NAS |
| Notification "the newest copy on the backup destination is N days old" | copies are not reaching the NAS | `./brain backup` in a terminal shows why |
| No notifications at all | macOS shows them as coming from Script Editor, which may not be allowed to notify | System Settings → Notifications → Script Editor; the log and `./brain status` always have the same information |
| Staging folder is large | big attachments, archived whole each time | lower `keep_local`, raise `every_hours`, or move large files out of the vault |

## Starting over

| Reset | Command | Loses |
|---|---|---|
| The search index | `./brain index --rebuild` | nothing |
| All engine state | stop the service, `rm -rf .brain`, start it | nothing; today's digest may be rewritten |
| The service | `./brain service uninstall` | nothing |
