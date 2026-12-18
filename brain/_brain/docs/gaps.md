# Gaps

An audit of the first version, on 2026-12-08, extended the same day after the [research](../../reports/Obsidian%20second%20brain%20and%20NAS%20backup.md), a second audit the same evening (rows 31 to 45), a quality pass on 2026-12-09 (rows 46 to 53), a code review on 2026-12-13 (rows 54 to 66), a documentation and setup audit the same evening (rows 67 onwards, the playbooks and rulebook from row 75), and the move into the HomeLab repository on 2026-12-14 with a documentation audit after it (rows 81 onwards). A code audit of the whole HomeLab repository on 2026-12-17 found the private-folder leaks fixed in rows 89 to 92, and the open gaps below marked *(2026-12-17)*. Its list for the rest of the lab is in [HomeLab's gaps](../../../docs/Gaps-and-open-items.md#open). First what was found and fixed, then what is still open.

Rows before 81 describe the vault as it was then: one private GitHub repository named `ObsidianIA` that held the engine and the notes and pushed every ten minutes. Where they say a note "reached GitHub", that was true at the time. Row 81 is what changed it.

## Found and fixed

| # | Gap | Why it mattered | Fix |
|---|---|---|---|
| 1 | `./brain ask` read `99-Private/` by default | a cloud agent running `ask` would have received private text | private notes need `--private` in both `ask` and `search`; agents are forbidden to pass it; tested |
| 2 | A digest missed while the Mac slept was never written | most laptops are closed at 21:00 | yesterday's digest and a missed weekly draft are caught up on the next pass |
| 3 | Sync only pulled when there was something to push | notes from another device never arrived on a quiet machine | every pass pulls |
| 4 | Filing a timestamped capture renamed it and broke links to it | the digest links to captures by their timestamp name | `relink` rewrites links on rename; new `./brain mv` for agents and for you |
| 5 | No way to see broken links, orphans or duplicate names | the rulebook demanded link hygiene with nothing to check it | `./brain doctor` |
| 6 | Triage could rewrite a note while you were typing it | lost keystrokes in Obsidian | `settle_minutes`, plus a check that the file did not change during the model call |
| 7 | One note that made the model fail blocked the rest of the inbox, every pass | a single odd capture stalled everything | errors are handled per note |
| 8 | Two loops could run at once (service plus a manual `run`) | double triage, git races | single-instance lock |
| 9 | Changing `embed_model` silently broke semantic search | vectors of another size were skipped without a word | the index records its model and rebuilds on change; `index --rebuild` |
| 10 | Model output was trusted for free-text fields | a long or multi-line title or summary would corrupt frontmatter | whitespace collapsed, length capped, tags type-checked |
| 11 | No rule about instructions hidden in note text | clipped web pages can address the agent | hard rule 8, and every Qwen prompt says note text is data |
| 12 | An empty day still produced a digest | a 9B model fills silence with invention | digest and weekly are skipped when nothing happened |
| 13 | `brain.log` grew without limit | a service that runs for months | trimmed above `log_max_mb` |
| 14 | Writes were not atomic | a crash mid-write could truncate a note | temporary file then rename |
| 15 | No tests | every change was verified by hand | 25 unit tests, CI on Python 3.12 and latest |
| 16 | Antigravity entry points were workflows | workflows are deprecated there; skills replace them | moved to `.agents/skills/` |
| 17 | `Home.md` was static | no view of projects, tasks or the inbox | generated dashboard block |
| 18 | Tasks had no dates | nothing could be overdue | `📅` and `due::` dates, `tasks --due`, overdue first in the digest |
| 19 | git could hang waiting for a password in the background | a stuck loop | prompts disabled, 3-minute timeout |
| 20 | The launchd plist was built by string formatting | a vault path with `&` or `<` would break it | built with `plistlib`; lint-checked |
| 21 | `99-Private/` existed on one disk only | it is not in git, so GitHub never had it | `./brain backup`: verified archives of everything, to staging and to the NAS; see [backup](backup.md) |
| 22 | No way to know a backup would restore | untested backups fail when needed | `./brain restore --drill`, weekly re-verification, `doctor` reminder every 90 days |
| 23 | Failures were visible only in the log | silent failure is how backups die | notifications when the NAS copy is stale, an archive is damaged, or sync fails for an hour; backup date on the dashboard |
| 24 | Copying a live `.git` can catch it mid-commit | the copy could be inconsistent | every archive also carries a `git bundle`; the drill runs `git fsck` and verifies the bundle |
| 25 | Triage asked for JSON but did not constrain it | small models invent categories | JSON schema with fixed lists, temperature 0 |
| 26 | Nothing checked that projects can move | a project with no next action is stalled | `doctor` lists active projects without an open task |
| 27 | Old notes were never seen again | the one practice with strong evidence is retrieval | the digest names two older notes to recall from memory |
| 28 | The service ran on Homebrew's Python | macOS privacy grants are tied to the binary path and break on upgrade | the service uses `/usr/bin/python3` |
| 29 | The weekly playbook had the agent write your review | writing it yourself is where the benefit is | the agent asks, you answer, it records |
| 30 | Agent-written notes looked like yours | you could not tell what you had actually thought through | `origin: agent`, removed only by you; agents must propose before restructuring |
| 31 | Properties were written unquoted when they began with `*`, `- `, `@`, `!`, `%` and other YAML indicators | a model summary such as `**Bold** …` made the whole note's properties unreadable in Obsidian | anything that is not plain text is written double-quoted; reserved words like `yes` too |
| 32 | Quoted values were read back without decoding their escapes | backslashes doubled on every rewrite (triage, then filing) | double-quoted values are decoded, single-quoted `''` handled |
| 33 | A list of two or more quoted items was misread from the second item on | `related: ["[[A]]", "[[B]]"]`, as triage writes it, came back garbled when the note was filed | list items may follow `, ` with a space |
| 34 | Every note at the top of `02-Projects/` counted as a project | a meeting or idea filed there appeared on the dashboard and as a stalled project; triage could not choose `project` or `area` | a project is `type: project` or an untyped note there; triage may use all eight types |
| 35 | State files were written in place, and the health checks after the jobs ran outside the error guard | a half-written `state.json` crashed every pass under launchd, including the check that would have alerted you | atomic writes; a damaged file is logged and treated as empty; checks, schedule and saving are guarded |
| 36 | A missed digest was caught up for yesterday only | a laptop closed for a weekend lost those days | every day of the last seven with a daily note is caught up |
| 37 | The weekly draft covered the calendar week of the review day | with `weekly_day` other than Sunday it reviewed a week that had barely begun | it covers the seven days ending on the review day |
| 38 | Archives were recognised by the vault's current folder name | renaming or restoring the folder under another name orphaned every older archive: no retention, listing, drill or copy | every name archived under is remembered; the drill finds the vault folder inside the archive |
| 39 | Two backups could run at once, and each removed every unfinished file in staging | a manual backup during the service's could destroy the other's archive in progress | a lock; each removes only its own leftovers, and others' after a day |
| 40 | Moving a note to another folder without renaming it rewrote no links | `[[05-Notes/Name]]` broke, and `doctor` could not see it | `mv` and filing always rewrite; `doctor` checks links written with a folder |
| 41 | Nothing enforced the no-secrets rule before the automatic push | a token typed into a note reached GitHub within ten minutes | sync holds back files whose new lines look like keys, tokens or `password: …` and notifies you; `doctor` lists them |
| 42 | A picture pasted into a private note was saved in `Attachments/` and pushed | private images reached GitHub | sync holds back files that only private notes link to; `doctor` lists them |
| 43 | No way to stop the loop during a reorganisation | it committed and pushed half-finished batches | `./brain pause` / `resume`, used by the playbooks |
| 44 | CI did not run the Python the service runs | the service uses Apple's 3.9; CI tested 3.12 and newer | a job on a macOS runner's `/usr/bin/python3` |
| 45 | The docs used the repo name as the folder name | shell aliases, restore steps and the cron example pointed at `~/Notes`; archives are named after the folder, `ObsidianAI` | paths and archive names corrected; one outdated troubleshooting row replaced |
| 46 | `./brain status` called `launchctl` unconditionally | on Linux, or any machine without launchd, `status` crashed with a traceback; CI never ran it | the service state is read only on macOS and a missing `launchctl` means "not installed"; tested |
| 47 | Connections to the search index were never closed | they were left to the garbage collector; Python 3.15 warns, and an error mid-index kept one open in the all-day loop | every use closes its connection; a test fails on any `ResourceWarning` |
| 48 | `./brain digest` with a malformed date printed a traceback | a typo looked like a crash | the date is checked by the argument parser: a one-line usage error, exit code 2 |
| 49 | Nothing checked the docs against the engine | `--title` was undocumented and `architecture.md` claimed 42 tests when there were 56 | `test_docs.py`: links and anchors, every command, option and config key, playbook entry points, the rulebook's command table; CI runs it when docs change |
| 50 | About a quarter of the engine had no test, mostly the command line | `status`, `doctor` output and exit codes, `digest`, `ask`, `chat` and `backup --verify` could break unseen | tests for every command as typed, usage errors, the model call and the reviews; line coverage from 75 % to 88 % |
| 51 | CI ignored warnings and ran only when `_brain/` changed | a deprecation, or a broken link in `README.md` or `AGENTS.md`, went unnoticed | tests run with `-W error`; CI also watches the rulebook, README and entry points, runs `shellcheck` on the launcher, and has read-only permissions |
| 52 | Triage chose folders from one-line descriptions | a 9B model filed by topic rather than by use | the prompt and the inbox playbook decide by when the note will be used; a general topic is a resource, concrete work on it a project |
| 53 | The weekly review checked structure only | contradictions between notes and claims a newer source superseded stayed invisible | a content check in the weekly playbook; the agent proposes each fix and waits for a yes |
| 54 | Frontmatter with Windows line endings was not recognised | triage put a second frontmatter on top of a clipped note | `\r\n` is read and the rewrite saves `\n`; the closing `---` must stand alone on its line |
| 55 | "Changed that day" meant file modification time | after a clone or a pull every note looked new; a late digest or weekly missed notes edited that day and again afterwards; a digest written into yesterday's note counted it as touched today | committed notes are dated by their commits' author dates, uncommitted ones by modification time; daily notes are read by their date, and only when they hold more than the template |
| 56 | A failed catch-up digest was skipped for good when a later day succeeded | the cursor moved past the failed day | later digests wait until the failed day is written |
| 57 | A sync conflict stopped sync until fixed by hand | one note edited on two devices halted every push | the remote is merged; the other device's version is kept beside the file as a conflict copy; `doctor` lists copies |
| 58 | Triage read only the first 6,000 characters | a long clipping was judged by its opening | the opening, the headings of the middle and the ending |
| 59 | `99-Private/` text was always in the index | stored unencrypted in `.brain/index.sqlite` | `"index_private": false` keeps it out |
| 60 | Every embedding model got nomic's task prefixes | other models' vectors were computed for the wrong task | prefixes per model family (`EMBED_PREFIXES`); [model research](../../reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md) |
| 61 | A loaded model held 7 to 8 GB for Ollama's default five minutes after each pass | less memory for the apps on a 16 GB Mac | `keep_alive` (default `2m`) on every call |
| 62 | Changing an embedding model's task prefixes did not rebuild the index | old and new vectors mixed, skewing ranking and `related` | the index records the prefixes and rebuilds when they change; indexes from before count as nomic's |
| 63 | Search on the service's Python 3.9 took 1.6 s at 15,000 chunks | triage searches once per note for related notes | the dot product runs in C and BM25 counts only the query's words: 0.6 s, same results on 50 test queries |
| 64 | `mv` left the search index on the old path until the next pass | `ask` cited a note that no longer existed, and the moved note could not be found | `mv` carries the index over to the new path; search leaves out any note that is gone |
| 65 | The digest saw every task's date but not today's | it called a task due next week overdue | the material names today and marks each task overdue or not yet due, overdue first |
| 66 | `backup --verify` counted one damaged archive twice | a bad checksum and an unreadable file read as two failures | counted once per archive |
| 67 | The embedding model was English-centred | Spanish notes ranked below English ones; off-topic queries scored almost as high as real matches | `qwen3-embedding:0.6b`, taken from Hugging Face when Ollama's storage was blocked; right note first for 9 of 10 questions instead of 6; `related_min_similarity` re-tuned to 0.6 ([measured](../../reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md#embedding-switch-measured)) |
| 68 | The docs named the vault folder `ObsidianAI`; row 45 had "corrected" them the wrong way | the folder and the archives are `ObsidianIA`: the shell aliases, the cron example and every restore command pointed at nothing | `ObsidianIA` everywhere; a test checks every `~/code/…` path and archive name in the docs |
| 69 | Setup was spread over the README, the how-to, agents and backup, and the README still pulled the old embedding model | a new Mac would have pulled the wrong model; nothing said which steps were still undone on this Mac | [setup](setup.md): every step with a check, and a checklist of this Mac's state; a test makes the README and setup pull the models in `config.json` |
| 70 | `usage.md` repeated the how-to and the conventions in `AGENTS.md` | three copies of the same facts drift apart | merged into the [how-to](howto.md); conventions point at `AGENTS.md`; the README groups the docs into start here, reference and background |
| 71 | The engine's defaults differed from the shipped config (`nomic-embed-text` and 0.72 against `qwen3-embedding:0.6b` and 0.6) | the engine reference showed values the vault did not run with | the defaults follow the config; a test compares the reference's default column with `brain.py` |
| 72 | Another build pulled under the same model name went unnoticed | after the Hugging Face `ollama cp`, a later `ollama pull qwen3-embedding:0.6b` would replace the files and mix vectors of two builds in one index | the index records the model's digest and rebuilds when it changes; tested |
| 73 | A test count survived in `backup.md` ("56 automated tests") | the stale-count test caught "N tests" and "N unit tests" only | it catches any word in between |
| 74 | Two tests printed to the test output | noise in every CI log hides real messages | their output is captured and checked |
| 75 | The weekly playbook ran the whole inbox playbook, whose last step resumes the loop | the weekly review's pause ended halfway, so the loop could commit and push the clean-up half done | the weekly runs the inbox playbook's steps 1 to 3 and resumes once, at the end |
| 76 | The capture playbook wrote a dated task twice, as a capture and in the daily note | every such task showed twice in `./brain tasks`, the dashboard and the digest | a bare task goes only into the note it belongs to, or today's daily note |
| 77 | Nothing stopped an agent capturing a secret or a sensitive note into the inbox | the inbox is pushed to GitHub within minutes | the capture playbook refuses secrets (hard rule 9) and sends sensitive text to `99-Private/`, created by the user |
| 78 | Filing could drop the `summary` triage wrote | `./brain eval` searches for filed notes by their summary, and had nothing to measure (row 67's test was done by hand for this reason) | `AGENTS.md` and the inbox playbook say which triage keys to drop and to keep `summary` |
| 79 | `ask` saved answers and `distill` saved web pages without the safeguards the rules ask for | an answer saved as a note had no `origin: agent`; a fetched page could carry instructions | `ask` marks saved notes `origin: agent`; `distill` treats fetched text as data (hard rule 8) |
| 80 | `AGENTS.md` left out `Attachments/` and `reports/`, and did not point at the setup guide | agents had no rule for where private attachments go, and might treat reports as notes | both folders are in its layout table; it links `setup.md` |
| 81 | Engine and notes shared one repository, and every note outside `99-Private/` was pushed to GitHub | the notes could not stay private once the engine's repository became public | the engine, rules, playbooks, docs and tests are in HomeLab's `brain/`; the notes are in `~/Notes`, a git repository with no remote; `make brain-vault` links the engine in; the engine refuses to run from the checkout; this Mac's settings go in `brain.config.json`, over the shipped `config.json` |
| 82 | With the engine linked in, every archive held links that a restore refuses | every restore drill failed | archives leave out links that point outside the vault; `make brain-vault` puts them back; found by a real backup and drill on `~/Notes`, covered by a test |
| 83 | `link-vault.sh` compared the path as typed with the checkout | a symlink into the checkout passed as a notes folder | it compares real paths |
| 84 | The capture playbook still said the inbox "is pushed to GitHub within minutes", and four open gaps below assumed a remote (phone capture through git, drafts on GitHub, GitHub as the offsite copy, two Macs syncing) | agents and readers were told notes leave the Mac when they do not, and that an offsite copy exists when none does | the playbook names what is true (git history, backups, cloud agents); the open gaps are rewritten for a vault with no remote |
| 85 | The how-to and the agents page said to change settings in `_brain/config.json` | that file is a link into the public HomeLab repository: an edit there changes the checkout, shows up in `git status`, and hard rule 3 forbids agents to make it | both point at `brain.config.json` in the notes folder |
| 86 | Nothing said that a pulled engine update needs a restart | the background loop keeps the code it started with, so a fix pulled in HomeLab ran in the terminal and not in the service | setup, the engine reference and troubleshooting say to run `./brain service install` again after a pull; still manual, see below |
| 87 | Setup said `.claude/settings.json` "is not in the repo" and must be written again on a new Mac | it is the notes folder's own file now, in its git history and in every archive, so a restore brings it back | corrected; the engine reference also describes what CI runs today (`link-vault.sh` under `shellcheck`, a smoke test of a linked notes folder), `sync` and `git_sync` without a remote, and the backup line in `status` and on the dashboard |
| 88 | The research report on backups described GitHub as the offsite copy of the committed history | a reader would count a copy that no longer exists | a dated note at its top; the report itself is left as written |
| 89 | Backups copied unencrypted archives to the NAS after encryption was turned on, and the guide's first copy (step 2.4) came before the encryption decision (step 3) (found 2026-12-17) | `99-Private/` reached the share, its snapshots and the offsite copy in clear text, and retention kept those archives for up to a year | with `encrypt` on, no unencrypted archive is copied; the next backup makes an encrypted one; `doctor` and `status` count the unencrypted ones left; step 2.4 sends you to step 3 first; tested |
| 90 | `doctor` listed `99-Private/` paths and the link targets inside private notes (found 2026-12-17) | cloud agents run it (hard rule 7, the playbooks) and fix what it lists | problems there are counted, not named; `doctor --private` names them, and hard rule 2 forbids agents that flag; tested |
| 91 | A notes folder with its own `.gitignore` could commit `99-Private/` and `.brain/` (found 2026-12-17) | seed files are copied only when missing, so the rules never arrived, and `git add -A` took private notes and the index into the history | sync never commits a file in either, whatever the `.gitignore` says, and never names one; `make brain-vault` adds missing rules and says how to untrack files git already holds; tested |
| 92 | `./brain sync` printed what it held back only after the push step, which a notes folder without a remote never reaches | nothing told you, or an agent running `sync`, that a file was left uncommitted | it prints right after the commit |
| 93 | A backup that kept failing raised no alert while no destination was set (found 2026-12-18) | `status` and the dashboard kept the last good date; a full disk or a missing keychain item went unnoticed | two backup intervals without a completed run is an alert, destination or not; tested |
| 94 | No test tied `mac-mini/models.txt` to the configured models, and the brain's CI ignored files outside `brain/` that its tests read (found 2026-12-18) | after a model change, bootstrap pulled the old models with CI green | a test compares `models.txt` with `chat_model` and `embed_model`; the workflow runs when it or `docs/Gaps-and-open-items.md` changes |

## Still open

Ordered by how likely each is to bite.

### Not verified here

| Gap | Detail | To close it |
|---|---|---|
| **The NAS copy does not exist yet** | the engine is ready; the share and user on the NAS are yours to create, and the password has to be typed by you | [backup, steps 0 to 4](backup.md#set-it-up), about 40 minutes |
| The background job's access to the NAS is unproven | macOS privacy prompts, mounting from the service and reading the keychain inside it could not be tested without the share | step 4 of the backup guide is the test; check `./brain status` the next morning |
| **`service install` has not been run on this machine** | the plist passes `plutil -lint` and a test, and the loop was run in the foreground, but the launchd job was never started. Until it is, nothing happens by itself: `status` says the last pass, digest and weekly were *never*, and the newest backup archive is from 2026-12-08 | [setup, step 7](setup.md#7-the-background-service); then `./brain service status` and `.brain/brain.log` after ten minutes |
| <a id="agents"></a>Antigravity integration is untested | written from the Antigravity docs; Antigravity is not installed here | open the folder there, type `/inbox`, confirm the skill loads and follows the playbook |
| Obsidian is not installed on this Mac | so the `.obsidian/*.json` settings, written by hand, are untested | open the vault, check new notes land in `00-Inbox/` and *Open today's daily note* uses the template |
| Triage quality is measured against your own filing only | `./brain eval` compares suggested folders with where you filed notes, and searches each note by its summary; a summary written by the model is an easy query, so the search figure flatters every model alike | compare models by the change in the figures, not their level |
| `./brain eval` has nothing to measure in this vault yet | no filed note carries a `summary` (they were filed by hand or by agents), and only one note sits in a filing folder; the embedding switch was judged with ten questions written by hand instead | keep `summary` when filing (the inbox playbook does); for a truer test, a file of real questions with the note that should answer each, read by `eval` |

### Search

| Gap | Detail | To close it |
|---|---|---|
| Search compares against every vector in Python | measured on 2026-12-13 with 768-dimension vectors: 0.2 s at 6,000 chunks and 0.6 s at 15,000 (about 5,000 notes), on Apple's Python 3.9 and on Homebrew's; it grows in proportion. The current model's vectors have 1,024 dimensions, so expect about a third more (inferred) | move to `sqlite-vec` when a search takes more than a second |
| Only Markdown is indexed | PDFs, images and audio in `Attachments/` are invisible to search and triage | extract text on capture; the Qwen build here has vision, so image notes are feasible |
| `related` uses one global threshold | 0.6 was set on 2026-12-13 from 11 notes that share one topic | redo the linked-against-unlinked count in [the model report](../../reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md#embedding-switch-measured) when the vault has about a hundred notes |

### <a id="capture"></a>Capture

| Gap | Detail | To close it |
|---|---|---|
| No phone capture | captures happen on the Mac only. The vault has no git remote now, so the old idea of a git client on the phone would need a private remote first, which puts every note outside `99-Private/` on someone else's server | a way that keeps notes at home is not designed yet: a share on the NAS that the Mac empties into `00-Inbox/`, or Obsidian Sync with its end-to-end encryption |
| No web clipper, email or voice path | sources have to be pasted | the Obsidian Web Clipper can target `00-Inbox/`; triage will pick the notes up |
| Triage samples long notes | past 6,000 characters it reads the opening, the middle's headings and the ending, not every paragraph | summarise in sections first, at one model call per section |

### <a id="digest-and-weekly"></a>Digest and weekly

| Gap | Detail | To close it |
|---|---|---|
| A bulk edit dates every note it touches | a reorganisation committed today makes the notes it changed "touched today" | run `./brain pause` during the change; the digest is advisory |
| Digests can repeat instructions found in notes | shown in testing ([privacy](privacy.md#note-text-is-untrusted-input)) | no full fix with a small model; keep digests advisory |
| A pause starts at the next pass *(2026-12-17)* | the loop checks for a pause before a pass, not between its jobs, so a pass already running when you type `./brain pause` still triages and commits | after pausing, wait until `./brain status` shows the pass has ended |
| A pass that crosses midnight writes the wrong day's digest *(2026-12-17)* | tonight's digest job records the scheduled day as done, but `do_digest` is called without a date and writes into the note for the day it runs | pass the day, as the catch-up jobs do |
| Notifications are best effort | sent for stale backups, damaged archives and an hour of failed sync; macOS may not show them from a background job | check `Home.md` or `./brain status`; consider a mail or chat webhook |

### Sync and devices

| Gap | Detail | To close it |
|---|---|---|
| Conflict copies need a human (only with a remote; this vault has none) | sync keeps both versions and goes on, but merging the two is yours to do | `doctor` lists them; a merge of non-overlapping lines is done by git already |
| Attachments go into plain git | large files bloat the vault's history for good, and with it the `git bundle` inside every archive | keep big files out of the vault, or add `Attachments/` to its `.gitignore` (the archives still hold them) |
| The service is macOS only | `service` writes a launchd agent | a systemd user unit running `brain run` on Linux |
| The notes live on one Mac | with no remote there is nothing to sync through: a second Mac gets a copy from a backup archive, and the two then drift apart. With a remote, the lock is per folder, so two Macs would both triage the same captures and both write digests, leaving conflict copies (inferred) | use one Mac for the notes ([setup](setup.md#a-second-mac-or-a-new-one)); syncing them is undecided |
| Every sync is one commit named `auto-sync` | history is a timeline, not a story | acceptable; agents make their own commits through `sync` too |

### Privacy

| Gap | Detail | To close it |
|---|---|---|
| The secret check is a pattern match | it catches common token and key shapes and `password: …`, not every secret; the loose pattern applies to notes only. Missed *(2026-12-17)*: a name joined with `_` (`DB_PASSWORD=…`, `client_secret: …`), `**Password:** …`, a password in a table cell, recovery codes; and a staged file whose name holds a quote skips the check | keep secrets in a password manager; widen the pattern |
| Three privacy claims rest on code, not tests *(2026-12-17)* | digests, weekly drafts and the dashboard never read `99-Private/`, but no test puts a private note in their way ([privacy](privacy.md) said "covered by tests" until row 90's change; it now names what is tested) | add a private note to the digest, weekly and dashboard tests |
| The private folder is protected from cloud agents by instruction only | no `.claude/settings.json` ships with the repo; a file-tool deny does not stop a shell `cat`; Antigravity's sandbox was not tested | add the optional settings in [agents](agents.md#permissions-that-enforce-the-rules); keep truly sensitive material out of any folder an agent works in |
| Private text sits unencrypted in `.brain/index.sqlite` | needed for `ask --private` | FileVault; or `"index_private": false` |
| Frequent commits include drafts | anything typed outside `99-Private/` is in the vault's git history, and so in every backup archive, within minutes; it would be on a remote as fast if one were added | `"git_sync": false` and commit by hand with `./brain sync` |
| The unattended service runs whatever the HomeLab checkout holds | the engine reads every note, `99-Private/` included, and it comes from a public repository; a `git pull` changes what runs over the notes | pull only commits you have read; protect `main` in HomeLab (its own open items) |

### Backup

| Gap | Detail | To close it |
|---|---|---|
| Vaults share one staging folder *(2026-12-17)* | without `backup.staging`, every vault uses the same folder and state, and `archives()` matches every vault name that state ever recorded; a second vault (`BRAIN_VAULT=…`) can delete the first one's archives in retention, and its restore drill can pass on the other's archive | one staging folder per vault, or match the vault's own name only |
| No offsite copy of any note | no note is on GitHub now, so until the NAS share exists every note is on one disk, and after that in one home | the NAS copy first ([backup, steps 0 to 4](backup.md#set-it-up)), then Hyper Backup from the NAS ([step 6](backup.md#step-6-an-offsite-copy)) |
| Encryption is off by default, and uses a passphrase | it needs a passphrase only you can choose; the mode (AES-CBC via `openssl`) has no built-in tamper detection | turn it on in step 3; the stronger design is `age` with a public key, so no secret is needed at backup time |
| Every archive is a full copy | fine for a text vault (under 1 MB now); wasteful with gigabytes of attachments | move to a deduplicating tool, or keep large files out of the vault |
| Staging keeps 3 archives | if the NAS is unreachable for weeks, older days never reach it | raise `keep_local` |
| No Time Machine on this Mac | nothing backs up the rest of the machine | [backup, step 7](backup.md#step-7-time-machine-as-an-extra-layer) |

### Engine limits

| Gap | Detail | To close it |
|---|---|---|
| **`inbox --move` can re-point links** *(2026-12-17)* | a filed note whose name is taken becomes `Name 2`, and `relink` then rewrites every `[[Name]]` in the vault to it, links to the note that already had the name included; `doctor` sees nothing wrong afterwards | on a clash, leave the note in the inbox and report it |
| A typo in `brain.config.json` stops everything *(2026-12-17)* | the config is read when the engine starts, so a JSON error crashes it; launchd restarts it every minute, and the notifications live in the loop, so nothing says so | catch the error, run on the shipped config and notify; meanwhile, run `./brain status` after editing the file |
| Frontmatter support is a YAML subset | notes with nested maps or block scalars are skipped by triage; rewritten frontmatter loses comments | accept, or add a YAML dependency |
| Link rewriting matches by note name | two notes with the same name cannot be told apart, which is why `doctor` fails on duplicates | keep names unique |
| Notes made from a template outside the inbox get no tags | a project started from the Project template in `02-Projects/` is never triaged, so `tags` stays empty | add tags by hand, or start it in the inbox |
| No recurring tasks, no completion dates | tasks are plain checkboxes with an optional date | the Obsidian Tasks plugin reads the same `📅` format and adds both |
| Cloud agents run only when you start them | nothing schedules Claude or Antigravity | a scheduled headless run ([agents](agents.md#optional-scheduled-cloud-runs)) |
| A pulled engine update waits for a restart | the loop keeps the code it started with; nothing notices that `brain.py` changed under it | `./brain service install` after a pull; or have the loop compare the file's modification time each pass and exit, so launchd restarts it |
| `README.md` and `reports/` are not linked into the notes folder | several pages in `_brain/docs/` link to the reports; in the HomeLab checkout and on GitHub those links work, but followed inside `~/Notes` (in Obsidian, or by an agent working there) they lead nowhere | read the docs in the checkout or on GitHub; or have `link-vault.sh` link `reports/` too (the engine and Obsidian's filters already skip a folder of that name) |
| Seed files are copied once | a later change to `seed/` (a template, an Obsidian setting, the `.gitignore`) does not reach a notes folder that already has the file | copy the change by hand, comparing the file with the one in HomeLab's `brain/seed/` |
| Names from before the merge are still in the code | the launchd label `com.obsidiania.brain`, the staging folder `…/ObsidianIA/backups`, the keychain item `obsidiania-backup`, the notification title and the `--help` text say ObsidianIA; the engine also still skips `reports/`, `research_notes/`, `.github/` and a root `README.md`, which a notes folder no longer has | harmless; a rename needs a migration on this Mac (reinstall the service, move staging, store the passphrase again), so it waits for a reason |
