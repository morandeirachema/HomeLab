# Mac mini and second brain

## Mac mini (`mac-mini/`)

| File | Purpose |
|---|---|
| `Brewfile` | `git`, `age`, `sops`, `ollama`; casks `obsidian`, `claude`, `antigravity-ide` |
| `models.txt` | `qwen3.5:9b` (chat) and `nomic-embed-text` (embeddings) |
| `launchd/com.lab.ollama.plist` | Keeps `ollama serve` running, bound to `127.0.0.1:11434` (localhost only) |
| `bootstrap.sh` | Applies the Brewfile, loads the agent, pulls the models. Asks before each download |

Setup:

```bash
./mac-mini/bootstrap.sh
```

Notes:
- The plist uses `/opt/homebrew/bin/ollama`, the Apple silicon path. An Intel Mac would differ.
- Ollama has no authentication, so it listens on localhost only. Nothing on the LAN can reach it. Remote use goes through an SSH tunnel (see `mac-mini/README.md`).
- Qwen 3.5 9B at the default Q4 quant is about 6.6 GB and fits in 16 GB. Q8 is tight with long context. Benchmark on the machine; the figures come from third-party aggregators.
- `OLLAMA_KEEP_ALIVE=10m` unloads the model after 10 minutes idle.

Using the model from Obsidian: point the AI plugin (for example Smart Connections) at `http://127.0.0.1:11434`. Use the Qwen tag for chat and `nomic-embed-text` for embeddings.

## Obsidian vault (`vault/`)

PARA layout:

| Folder | Use |
|---|---|
| `00-inbox/` | Capture. Process weekly |
| `01-projects/` | Active projects, with an end date (the homelab goes here) |
| `02-areas/` | Ongoing responsibilities |
| `03-resources/` | Reference material. Attachments in `03-resources/attachments` |
| `04-archive/` | Finished or inactive |
| `templates/` | `note.md` and `daily.md` (Templater syntax) |

Settings in `vault/.obsidian/app.json`: new notes go to the inbox, links are wikilinks, and links update on rename. Workspace and cache files are git-ignored.

Plugins to install in Obsidian (not in code): Templates, Daily notes, Backlinks, Graph view; community Dataview, Templater, Smart Connections.

Sync: git to a private remote is the source of truth. Obsidian Sync is optional. Don't store secrets in the vault.

## AI subscriptions

Claude and Google Antigravity are used through their own apps and accounts. The Brewfile installs the desktop apps; you sign in. See [Not managed as code](Not-managed-as-code.md).
