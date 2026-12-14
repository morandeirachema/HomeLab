# Architecture

## The idea

A second brain fails when filing costs more than capturing is worth. This one splits the work by what each model is good and cheap at:

- **Capture is free of decisions.** Everything lands in `00-Inbox/`.
- **The local model does the constant, boring work.** It runs all day at no cost and sees everything, including private notes, because nothing leaves the machine.
- **The cloud models do the thinking**, only when asked, and only on notes they are allowed to read.
- **Plain files are the interface.** Every agent reads and writes Markdown in the same folders under the same rules. There is no database to keep in step with the vault; the search index is a disposable cache.

## Parts

The vault is `~/Notes`. The rulebook, the playbooks, the entry points and the engine are links from it into HomeLab's `brain/` folder (`make brain-vault` makes them), so they change with a `git pull` there and are in neither the vault's git history nor its backups.

| Part | Files | What it is |
|---|---|---|
| Vault | `00-Inbox/` … `99-Private/`, `Home.md`, `Templates/` | your notes; the only thing that matters |
| Rulebook | `AGENTS.md` (imported by `CLAUDE.md`) | layout, conventions, hard rules for every agent |
| Playbooks | `_brain/playbooks/*.md` | step-by-step routines: capture, daily, inbox, weekly, ask, distill |
| Entry points | `.claude/commands/*.md`, `.agents/skills/*/SKILL.md` | one-paragraph wrappers that send Claude Code and Antigravity to the playbooks |
| Engine | `brain` (launcher), `_brain/brain.py`, `_brain/config.json`, linked from HomeLab's `brain/`; `brain.config.json` in the vault | one Python file, standard library only, talks to Ollama over HTTP |
| State | `.brain/` (gitignored) | `index.sqlite`, `state.json`, `held.json`, `paused`, `brain.log`, `run.lock`; safe to delete |
| Backups | `~/Library/Application Support/ObsidianIA/backups` and the NAS | verified archives of everything, including `99-Private/`; see [backup](backup.md) |
| Docs | `_brain/docs/`, linked into the vault; `README.md` and `reports/`, only in HomeLab's `brain/` | setup, how-to and reference; research behind the design |
| Tests | `_brain/tests/`, `.github/workflows/brain.yml` in HomeLab | engine and documentation tests, no Ollama needed; see [engine](engine.md#tests) |

## Who writes what

Three writers share one folder, so each has a lane.

| Writer | Writes | Never touches |
|---|---|---|
| Engine (Qwen) | frontmatter of inbox notes; the `brain:digest` block of daily notes; the `brain:weekly` block of weekly notes; the `brain:dashboard` block of `Home.md`; new daily notes; moves only on `inbox --move` or `mv` | the body of any note you wrote |
| Claude Code / Antigravity | anything the playbooks say: bodies, titles, links, new evergreen notes, filing | `99-Private/`, `.obsidian/`, `.brain/`, the marked blocks |
| You | everything | |

Marked blocks look like this and are rewritten whole each time:

```markdown
<!-- brain:digest:start -->
## AI digest
…
<!-- brain:digest:end -->
```

Text you write outside the markers is never changed by the engine. That is why the weekly note has a `## My review` section above the AI draft.

## Life of a note

```mermaid
flowchart TD
  A[Capture: Obsidian, ./brain capture, /capture] --> B[00-Inbox/note.md]
  B -->|after settle_minutes, next pass| C[Qwen triage]
  C --> D[frontmatter gains: type, tags, title, summary, suggested_folder, related, triaged]
  D --> E{who files it?}
  E -->|you trust the suggestion| F[./brain inbox --move]
  E -->|you want judgement| G[/inbox in Claude or Antigravity/]
  F --> H[02-Projects / 03-Areas / 04-Resources / 05-Notes]
  G --> H
  H --> I[indexed, searchable, linked, in the dashboard]
  I -->|finished or dead| J[06-Archive]
```

Triage adds metadata and nothing else. The note stays in the inbox until a human or a cloud agent decides, or until you run `inbox --move`. The background loop never moves notes.

## One pass of the loop

`./brain run` repeats this every `interval_minutes`. Each job is wrapped: one failing job is logged and the rest still run, and the health checks after the jobs are wrapped too, so nothing short of a crash of Python stops the loop. While `./brain pause` is in force a pass does nothing.

| # | Job | Model | Notes |
|---|---|---|---|
| 1 | daily | none | creates `01-Daily/YYYY-MM-DD.md` from `Templates/Daily.md` if missing |
| 2 | inbox | Qwen | triages notes not yet marked `triaged`, older than `settle_minutes` |
| 3 | index | embedding model | re-embeds notes whose modification time changed; drops deleted ones |
| 4 | digest | Qwen | once per day after `digest_hour`; every day of the last seven that has a daily note but no digest (the machine slept or was away) is caught up on the next pass |
| 5 | weekly | Qwen | once per week after `digest_hour` on `weekly_day`, covering the seven days ending that day; caught up later if missed |
| 6 | dashboard | none | rewrites the block in `Home.md` only if it changed |
| 7 | sync | none | `git add -A`, hold back likely secrets and attachments only private notes use, commit if needed; with a remote (this vault has none), `pull --rebase --autostash` and push if ahead |
| 8 | backup | none | every `backup.every_hours`: archive the vault to staging; every pass: copy to the NAS if reachable, verify, prune |

`state.json` records the last digest date, the last weekly id and the last pass, which is how once-a-day jobs stay once a day across restarts. It is written atomically; a damaged one is logged and treated as empty.

## Search

`./brain index` splits each note at headings into pieces of at most about 1,500 characters, embeds each piece with the note title and heading prepended, and stores text plus vector in SQLite.

`./brain search` ranks pieces two ways and merges them:

1. **Keyword**: BM25 over the piece text, title and heading. Works with Ollama off.
2. **Meaning**: cosine similarity between the query embedding and each stored vector.
3. **Merge**: reciprocal rank fusion of the two top-50 lists.

The printed `sim` is the cosine similarity, and its scale depends on the embedding model. With `qwen3-embedding:0.6b` (the model since 2026-12-13) off-topic queries score about 0.2, the right note for a question 0.5 to 0.8, and notes that link to each other 0.36 to 0.74 when one's body is the query; hence `related_min_similarity` 0.6. With the earlier `nomic-embed-text` unrelated notes scored 0.5 to 0.67, which is why it needed 0.72.

`./brain ask` is search plus one Qwen call that must answer from the retrieved pieces and cite them.

## Design decisions

| Decision | Why | Cost |
|---|---|---|
| One Python file, no dependencies | nothing to install or break; any agent can read the whole engine | no YAML library, so frontmatter is a subset (see below) |
| Brute-force vector search in SQLite | no vector database to run | slows as the vault grows; see [gaps](gaps.md) |
| Triage annotates, never files | a 9B model mis-files sometimes; a wrong tag is cheap, a lost note is not | one more step for you or an agent |
| Thinking mode off for Qwen | triage takes about 7 to 10 seconds a note instead of much longer | less careful answers from `ask` |
| Playbooks separate from entry points | one text serves Claude Code and Antigravity; no drift | one level of indirection |
| Git for history, with no remote | every note can be brought back to any earlier state, and nothing leaves the Mac | it is not a backup (same disk) and not sync; with a private remote it would sync too, and a conflict then leaves two copies to merge by hand |
| `99-Private/` outside git and outside cloud agents' reach | one obvious place for sensitive notes | enforced by rules and defaults, not by a sandbox; see [privacy](privacy.md) |

### Frontmatter subset

The engine reads and rewrites this much YAML: `key: scalar`, `key: [inline, list]`, and block lists (`key:` followed by `  - item` lines). If an inbox note's frontmatter has anything else (nested maps, `|` blocks), triage skips that note and logs it instead of risking damage. When the engine rewrites frontmatter, block lists become inline lists and comments are dropped.
