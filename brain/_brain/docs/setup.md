# Setup

Everything to install and configure, in order, with a way to check each step. Do it once per Mac. The [how-to](howto.md) starts where this page ends.

## What you need

| Thing | Why | Notes |
|---|---|---|
| A Mac with Apple silicon and 16 GB of memory or more | the chat model takes 6 to 8 GB while it works | the engine also runs on Linux, but `service` is macOS only ([gaps](gaps.md#sync-and-devices)) |
| Python 3.9 or newer, and git | the engine is one Python file with no dependencies | macOS ships both (`/usr/bin/python3`, `/usr/bin/git`) |
| The HomeLab repository, cloned to `~/code/HomeLab` | the engine, its rules and docs, linked into the notes folder | public; the notes never go there |
| [Ollama](https://ollama.com) | runs the local models | about 7.3 GB for the two models |
| [Obsidian](https://obsidian.md) | reading and writing notes | optional for the engine, central for you |
| Claude Code, Antigravity | the on-demand agents | optional; either one, or both |
| A NAS or second disk | the backup copy | strongly advised; see [backup](backup.md) |

## 1. Get the vault

```sh
mkdir -p ~/code && cd ~/code
git clone https://github.com/morandeirachema/HomeLab.git
cd HomeLab && make brain-vault      # creates ~/Notes, links the engine in, git init with no remote
cd ~/Notes
```

`make brain-vault` links `brain`, `_brain/`, `AGENTS.md`, `CLAUDE.md`, `.claude/commands/` and `.agents/` from HomeLab's `brain/` folder, so a `git pull` in HomeLab updates the engine. It copies `Templates/`, `.obsidian/`, `Home.md`, `.gitignore` and a first note (`05-Notes/How this second brain works.md`) once; after that they are the notes folder's own, and a later change to them in HomeLab does not reach an existing folder. Run it again at any time: it never overwrites a note, and it refuses a folder inside the HomeLab checkout. Run it again if the checkout moves, because the links hold its path. Another place: `make brain-vault NOTES=~/somewhere`.

The folder name matters: backup archives are named after it (`Notes-YYYYMMDD-HHMMSS.tar.gz`), and every path in these docs assumes `~/Notes`. If you choose another place, change the paths in the shell shortcuts (step 4) to match.

The notes folder is a git repository with no remote: the history stays on this Mac and in the backup archives, never on GitHub. On a new Mac, bring the notes back from a backup ([backup, getting things back](backup.md#getting-things-back)).

## 2. Ollama and the two models

On the Mac mini, HomeLab's `mac-mini/bootstrap.sh` installs Ollama, keeps it running on localhost and pulls both models (`mac-mini/models.txt`). Elsewhere, install Ollama (from the website, or `brew install ollama`) and start it. Then:

```sh
ollama pull qwen3.5:9b-q4_K_M      # chat: triage, ask, digest, weekly (6.6 GB)
ollama pull qwen3-embedding:0.6b   # search vectors (639 MB)
```

Paste the commands only, not the comments or prose around them: zsh tries to run every line it is given.

**If a download stalls** at a few percent or times out: Ollama serves its files from Cloudflare storage, which some Spanish networks block during football matches (inferred from a test on 2026-12-13; see [the model report](../../reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md#what-was-measured-here)). Retry later; an interrupted pull resumes. For the embedding model there is a tested way around it: take Qwen's own build from Hugging Face and give it the name the engine expects, so the right task prefixes are used.

```sh
ollama pull hf.co/Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0
ollama cp hf.co/Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0 qwen3-embedding:0.6b
```

The chat model has no tested route of that kind.

**Optional, to be sure nothing goes to Ollama's cloud:** its cloud features are on by default. For the Mac app, environment variables are set with `launchctl`, then the app is restarted:

```sh
launchctl setenv OLLAMA_NO_CLOUD 1
```

The models are named in [`_brain/config.json`](../config.json); to use others, see [agents, changing models](agents.md#changing-models).

## 3. Check the engine

```sh
./brain status
./brain index
./brain search "second brain"
```

`status` should print `ok` beside both models. If it says `MISSING`, it prints the `ollama pull` to run. `index` embeds every note (seconds for a small vault). `search` should return notes with a `sim` value.

## 4. Shell shortcuts

Add to `~/.zshrc`, then open a new terminal:

```sh
alias brain="$HOME/Notes/brain"
cap() { "$HOME/Notes/brain" capture -- "$*"; }   # cap any text, no quotes needed
```

From now on `brain …` works from any folder, and `cap something I just thought of` drops a note in the inbox.

## 5. Obsidian

Install it (`brew install --cask obsidian`, or from the website), then *Open folder as vault* and pick `~/Notes`.

Already set in `.obsidian/`, nothing to do:

| Setting | Value |
|---|---|
| New notes | `00-Inbox/` |
| Attachments | `Attachments/` |
| Daily notes | `01-Daily/YYYY-MM-DD`, from `Templates/Daily` |
| Templates | `Templates/` |
| Update links on rename | on |
| Excluded from search | `_brain/`, `.agents/`, `AGENTS.md`, `CLAUDE.md`, `README.md`, `reports/`, `research_notes/` |

Do yourself:

- Pin `Home` (right-click its tab → *Pin*), or bookmark it.
- Leave community plugins off unless you need one: each can read every note and reach the internet. If you want recurring tasks, the Tasks plugin reads the same `📅` dates.
- Optional: the Obsidian Web Clipper, with `00-Inbox` as its folder; triage picks clippings up like any capture.

Check: `Cmd N` creates a note in `00-Inbox/`, and *Open today's daily note* creates one in `01-Daily/` with Focus, Log and Inbox headings.

## 6. Git, with no remote

The loop commits every ten minutes into the notes folder's own history. It pulls and pushes only when the repository has a remote, and this one has none, so there are no credentials to set up and nothing leaves the Mac.

Check: `git -C ~/Notes remote` prints nothing, and `git -C ~/Notes log --oneline -3` shows `vault: auto-sync` commits once the service runs. To stop automatic commits, set `"git_sync": false` in `brain.config.json` and run `./brain sync` when you choose.

Machine-specific settings (the NAS share, encryption) go in `brain.config.json` at the top of the notes folder, never in `_brain/config.json`: that file is in the public HomeLab repository.

## 7. The background service

```sh
./brain service install      # a launchd agent: runs at login, restarted if it stops
./brain service status
tail -f .brain/brain.log     # watch one pass; Ctrl C to leave
```

The service runs on Apple's `/usr/bin/python3`, whatever Python your terminal uses, because macOS ties privacy permissions to the binary's path. On the first passes macOS may ask whether `python3` may use the network volume or devices on the local network: allow both, or backups to the NAS fail.

What it then does, and when: [architecture, one pass of the loop](architecture.md#one-pass-of-the-loop). After any change to `brain.config.json` or `config.json`, run `./brain service install` again: the service reads the file only at start. The same after a `git pull` in HomeLab that changes the engine: the running loop keeps the code it started with.

## 8. The agents

**Claude Code**: run `claude` in the vault folder. `CLAUDE.md` loads the rules and the slash commands work at once. Then, by hand, because an agent should not write its own permissions:

1. Create `.claude/settings.json` with the deny rules for `99-Private/` ([agents, permissions](agents.md#permissions-that-enforce-the-rules)).
2. Type `/sandbox` in Claude Code to confine shell commands to the vault.
3. Check your data setting at `claude.ai/settings/data-privacy-controls`.

**Antigravity**: open the folder as a workspace and stay on the Request Review preset. Its rules and skills are already in `.agents/` ([agents, Antigravity](agents.md#antigravity)).

## 9. Backup

Follow [backup, steps 0 to 4](backup.md#set-it-up): harden the NAS, create a share and a user, point `backup.destination` at it, decide on encryption, and prove the service can reach it. About 40 minutes. Until then every copy of `99-Private/` is on this Mac.

## Checklist

| Step | Done when | This Mac, 2026-12-14 |
|---|---|---|
| 1. Vault | `~/Notes` exists, its links resolve and `git status` is clean | done (moved from the old ObsidianIA repository, 2026-12-14) |
| 2. Models | `ollama list` shows both | done (the embedding model through Hugging Face) |
| 3. Engine | `./brain status` says `ok` twice; `./brain search` returns `sim` values | done |
| 4. Shortcuts | `brain status` works from your home folder | not checked |
| 5. Obsidian | `Cmd N` lands in `00-Inbox/` | **not done**: Obsidian is not installed |
| 6. Git | `git -C ~/Notes remote` prints nothing | done |
| 7. Service | `./brain service status` says running; the log shows a pass | **not done** |
| 8. Claude Code | `.claude/settings.json` has the deny rules; `/sandbox` on | **not done** |
| 8. Antigravity | `/inbox` runs the skill | not installed |
| 9. Backup | `./brain status` shows today's date for the NAS copy | **not done**: archives are in staging only, the newest from 2026-12-08 |

Update the last column when you finish a step; `./brain status` and `./brain doctor` show most of it live.

## A second Mac, or a new one

1. Clone HomeLab, then restore the notes folder from the newest archive ([backup](backup.md#a-new-mac-with-nothing-but-the-nas)); if archives are encrypted you need the passphrase from your password manager, then `./brain backup --set-passphrase` to put it in the new keychain.
2. `make brain-vault` in HomeLab links the engine into the restored folder; then steps 2 to 4. The search index is not in the archive; `./brain index` builds it.
3. Steps 5 to 9. `.claude/settings.json` is the notes folder's own file, so it comes back with the archive: check that the deny rules are still in it. `brain.config.json` comes back too.
4. Run the service on one Mac only. Two loops on two Macs both triage and both write digests; sync copes, but expect conflict copies (inferred).

## Taking it out again

`./brain service uninstall` removes the launchd agent. What else sits outside the vault: the staging folder (`~/Library/Application Support/ObsidianIA/backups`, which holds archives: keep it until you have a copy elsewhere), the backup passphrase in the login keychain if you set one (item `obsidiania-backup`), the shell shortcuts from step 4, and the HomeLab checkout the links point into. `ollama rm <model>` frees the models' disk space. The vault itself is plain Markdown and needs nothing to open.
