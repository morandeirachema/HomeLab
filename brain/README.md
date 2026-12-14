# Second brain

[![brain](https://github.com/morandeirachema/HomeLab/actions/workflows/brain.yml/badge.svg)](https://github.com/morandeirachema/HomeLab/actions/workflows/brain.yml)

An Obsidian second brain worked by three AIs. You capture; a local model sorts and summarises all day; the big models think when you ask them to.

This folder is the engine, its rules and its docs: code, never notes. The notes live in their own folder on the Mac mini (`~/Notes`), a git repository with no remote, so they never reach GitHub. `make brain-vault` creates that folder and links the engine into it from here; a `git pull` in HomeLab updates it.

| | Role | When | Where it runs |
|---|---|---|---|
| **Qwen on Ollama** | sorts the inbox, keeps the search index, writes the evening digest and the weekly draft, syncs git, makes verified backups | all day, in the background | your Mac, offline |
| **Claude Code** | files notes, distills sources, runs reviews, answers hard questions | when you call it from the terminal | cloud |
| **Antigravity** | the same routines, from the IDE | when you open the folder there | cloud |

All three share one rulebook ([AGENTS.md](AGENTS.md)) and one set of routines ([_brain/playbooks/](_brain/playbooks)).

```mermaid
flowchart LR
  you([You]) -->|capture| inbox[00-Inbox]
  subgraph mac [Your Mac, all day]
    brain[./brain run] <--> qwen[Qwen on Ollama]
    brain <--> idx[(search index)]
  end
  inbox --> brain
  brain -->|tags, summary, folder, related| inbox
  brain -->|digest, weekly draft, dashboard| notes[Vault notes]
  brain -->|commit| git[(git history, this Mac only)]
  brain -->|verified archives| nas[(NAS)]
  claude[Claude Code] -->|playbooks| notes
  anti[Antigravity] -->|playbooks| notes
  claude -->|./brain search| idx
  anti -->|./brain search| idx

  classDef cHand fill:#FFFFFF,stroke:#57606A,color:#1F2328,stroke-dasharray:4 3
  classDef cBrain fill:#FBE0EC,stroke:#BF3989,color:#1F2328
  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  class you cHand
  class inbox,brain,qwen,idx,notes cBrain
  class git,nas,claude,anti cExt
```

## Quick start

```sh
make brain-vault                                                   # in HomeLab: creates ~/Notes and links the engine in
cd ~/Notes
ollama pull qwen3.5:9b-q4_K_M && ollama pull qwen3-embedding:0.6b   # about 7.3 GB (mac-mini/bootstrap.sh pulls both)
./brain status                                                     # both models ok
./brain capture "Idea: graph blocked connections per VLAN from the nftables logs"
./brain inbox                                                      # Qwen adds tags, a summary, a folder
./brain ask "what ideas do I have about nftables?"
./brain service install                                            # the all-day jobs
```

Needs Python 3.9+ and git; the engine has no other dependencies. The full setup, with Obsidian, agent permissions, the NAS and a checklist of what is done on this Mac: **[setup](_brain/docs/setup.md)**.

## Documentation

| Start here | |
|---|---|
| **[Setup](_brain/docs/setup.md)** | install and configure everything, step by step, with checks |
| **[How-to](_brain/docs/howto.md)** | learn every tool in 30 minutes, then the daily and weekly rhythm, recipes for work and private life, a cheat sheet |
| **[Best practices](_brain/docs/best-practices.md)** | where to spend effort, with each tip labelled evidence, documented, convention or judgement |

| Reference | |
|---|---|
| [Engine](_brain/docs/engine.md) | every `./brain` command, option and config key; files in `.brain/`; tests |
| [Architecture](_brain/docs/architecture.md) | the parts, who writes what, the loop, search, design decisions |
| [Agents](_brain/docs/agents.md) | how Claude Code, Antigravity and Qwen are wired in; permissions; adding a playbook; changing models |
| [Backup and restore](_brain/docs/backup.md) | the 3-2-1 design, Synology NAS setup, restore procedures, drills |
| [Privacy and safety](_brain/docs/privacy.md) | what leaves the machine, the private folder, untrusted note text |
| [Troubleshooting](_brain/docs/troubleshooting.md) | symptoms and fixes |
| [Gaps](_brain/docs/gaps.md) | what was found and fixed, what is still open |

| Background | |
|---|---|
| [Second brain and NAS backup](reports/Obsidian%20second%20brain%20and%20NAS%20backup.md) | the research behind the best practices and the backup design, with sources |
| [Local model for a 16 GB Mac mini](reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md) | why these two models, and the measured switch of embedding model |

## Layout

The notes folder (`~/Notes`):

```
00-Inbox/      new captures          04-Resources/  reference material
01-Daily/      daily + weekly notes  05-Notes/      evergreen notes
02-Projects/   work with an end      06-Archive/    finished things
03-Areas/      ongoing duties        99-Private/    local model only, not in git
Templates/     note templates        Attachments/   pasted files
Home.md        start page with a generated dashboard
brain.config.json  this Mac's settings (NAS share, encryption); optional
```

Linked in from this folder, so they are HomeLab's and change with it: `brain`, `_brain/`, `AGENTS.md`, `CLAUDE.md`, `.claude/commands/`, `.agents/rules/`, `.agents/skills/`. Copied once from `seed/`, then the notes folder's own: `Templates/`, `.obsidian/`, `Home.md`, `.gitignore` and the first note, `05-Notes/How this second brain works.md`.

This folder (`brain/` in HomeLab):

```
AGENTS.md      the rules every agent follows (CLAUDE.md imports it)
_brain/        engine (brain.py), config.json, playbooks/, docs/, tests/
reports/       research behind the design
seed/          first contents of a new notes folder
link-vault.sh  what make brain-vault runs
.claude/       Claude Code slash commands      .agents/  Antigravity rule and skills
```

## Working on the engine

```sh
make brain-test                                    # from HomeLab: Apple's python3, like the service
python3 -m unittest discover -s _brain/tests -v    # from brain/; about 3 s, no Ollama needed
```

The tests cover the engine and keep the docs in step with it: a new command, option or config key fails the suite until it is documented in the [engine reference](_brain/docs/engine.md). CI (`.github/workflows/brain.yml` in HomeLab) runs them on every change under `brain/`, including on Apple's Python 3.9, which the service uses. Run the engine itself from the notes folder: from here it refuses, so notes never land in HomeLab.
