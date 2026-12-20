# Mac mini and second brain

## Mac mini (`mac-mini/`)

| File | Purpose |
|---|---|
| `Brewfile` | The second brain (`ollama`, `llama.cpp`; casks `obsidian`, `claude`, `antigravity-ide`, `lm-studio`), every CLI the lab's steps need (OpenTofu, Ansible, kubectl, Helm, Flux, SOPS, age, uv and others), and Tailscale, UTM and OrbStack. The full list: [Settings](Settings.md#mac-mini) |
| `models.txt` | the brain's two models: `qwen3.5:9b-q4_K_M` (chat) and `qwen3-embedding:0.6b` (embeddings) |
| `launchd/com.lab.ollama.plist` | Keeps `ollama serve` running, bound to `127.0.0.1:11434` (localhost only) |
| `bootstrap.sh` | Applies the Brewfile, loads the agent (stopping Homebrew's own `ollama` service if it runs), pulls the models, then runs `make brain-vault`. Asks before each download |
| `macos.sh` | Settings for an always-on server: firewall with stealth mode, security responses and XProtect installed automatically (macOS updates are downloaded and wait for you), no sleep, restart after power loss, key-only SSH, Touch ID for sudo. `--dry-run` shows the changes first |

Setup:

```bash
./mac-mini/bootstrap.sh
./mac-mini/macos.sh --dry-run   # then without --dry-run
```

Notes:
- The plist uses `/opt/homebrew/bin/ollama`, the Apple silicon path. An Intel Mac would differ. Ollama's output goes to `/tmp/com.lab.ollama.out.log` and `.err.log`.
- The Mac mini is also the lab's control node: `make`, OpenTofu, Ansible and the console UI run from here ([Labs](Labs.md), [Remote access](Remote-access.md)). Its address, `10.10.30.50`, is a DHCP reservation you make on the router.
- Ollama has no authentication, so it listens on localhost only. Nothing on the LAN can reach it. Remote use goes through an SSH tunnel (see `mac-mini/README.md`).
- Qwen 3.5 9B at Q4_K_M is about 6.6 GB and fits in 16 GB; the embedding model adds 639 MB. Why these two, with measurements: [Local model for a 16 GB Mac mini](../brain/reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md).
- `OLLAMA_KEEP_ALIVE=10m` unloads a model after 10 minutes idle. The brain asks for `2m` on each call (`keep_alive` in its config), so the Mac gets its memory back sooner.
- After a power cut the Mac restarts by itself (`macos.sh`), but Ollama and the brain's service are login agents: nothing runs, no triage and no backup, until someone logs in. With FileVault on, which the brain's privacy page recommends, macOS can't log in automatically, so this needs you to unlock it. Nothing alerts on it yet; an outside heartbeat (open item 22) would. After an outage, log in and check `./brain status` in `~/Notes`.
- If `ollama pull qwen3-embedding:0.6b` stalls, the brain's [setup](../brain/_brain/docs/setup.md#2-ollama-and-the-two-models) has the Hugging Face route.

## Second brain (`brain/`)

The engine, its rules, its playbooks and its docs are in [`brain/`](../brain/README.md). The notes are not in this repository: they live only on the Mac mini, in `~/Notes`, a git repository with no remote.

```mermaid
flowchart LR
  gh[("GitHub · public<br/>HomeLab: brain/ = engine,<br/>rules, playbooks, docs")]
  subgraph mac["Mac mini"]
    co["~/code/HomeLab<br/>checkout"]
    subgraph notes["~/Notes · its own git history, no remote: never pushed"]
      md["the notes<br/>00-Inbox … 99-Private"]
      links["links: brain, _brain/,<br/>AGENTS.md, .claude/commands, .agents/"]
      cfg["brain.config.json<br/>NAS share, encryption"]
    end
    svc["./brain run<br/>(launchd service)"]
    oll["Ollama · 127.0.0.1:11434<br/>Qwen 3.5 9B · Qwen3 embedding"]
    stage["staging archives<br/>~/Library/Application Support"]
  end
  nas[("NAS share<br/>verified archives")]
  cloud(["Claude Code · Antigravity<br/>when you call them"])

  gh -- "git pull" --> co
  co -- "make brain-vault" --> links
  links --> svc
  svc <--> oll
  svc -- "triage, index, digests,<br/>commits" --> md
  svc -- "every 6 h" --> stage --> nas
  cloud -. "read what they open,<br/>never 99-Private" .-> md

  classDef cExt fill:#EAEEF2,stroke:#57606A,color:#1F2328
  classDef cBrain fill:#FBE0EC,stroke:#BF3989,color:#1F2328
  classDef cSec fill:#FFF3BF,stroke:#BF8700,color:#1F2328
  class gh,co,stage,nas,cloud cExt
  class md,links,svc,oll cBrain
  class cfg cSec
```

```bash
make brain-vault      # creates ~/Notes, or updates its links; never overwrites a note
make brain-test       # the engine's tests, on Apple's python3 like its service
```

`make brain-vault` links the engine (`brain`, `_brain/`), the rulebook (`AGENTS.md`, `CLAUDE.md`) and the agents' entry points (`.claude/commands/`, `.agents/`) into `~/Notes`, so a `git pull` here updates them. It copies `Templates/`, `.obsidian/`, `Home.md` and `.gitignore` once from `brain/seed/`; after that they belong to the notes folder.

| | Where | On GitHub |
|---|---|---|
| Engine, rules, playbooks, docs | `brain/` in this repo | yes (public) |
| Notes, including `99-Private/` | `~/Notes` on the Mac mini | **never** |
| This Mac's settings (NAS share, encryption) | `~/Notes/brain.config.json` | never |
| Search index, logs | `~/Notes/.brain/` | never |
| Backups | staging on the Mac, then the NAS | never |

The engine refuses to run from `brain/` itself, so notes can't land in this repository. With no copy on GitHub, the NAS backup is the only copy of the notes off the Mac mini: set it up ([backup](../brain/_brain/docs/backup.md)), and put the NAS share in `brain.config.json`, not in the shipped `_brain/config.json`.

Daily use, the background service and the agents' permissions: [setup](../brain/_brain/docs/setup.md) and [how-to](../brain/_brain/docs/howto.md).

## AI subscriptions

Claude and Google Antigravity are used through their own apps and accounts. The Brewfile installs the desktop apps; you sign in. See [Not managed as code](Not-managed-as-code.md).
