# Second brain (Obsidian vault)

PARA layout, versioned in git. Open this folder as a vault in Obsidian.

| Folder | Use |
|---|---|
| `00-inbox/` | Quick capture. Process to other folders weekly |
| `01-projects/` | Active projects with an end date (includes the homelab) |
| `02-areas/` | Ongoing responsibilities (health, finances, work) |
| `03-resources/` | Reference material and topics |
| `04-archive/` | Finished or inactive items |
| `templates/` | Note templates (Templater or core Templates plugin) |

## Sync

- Git to a private remote is the source of truth. Commit daily.
- Obsidian Sync (paid, manual) is optional for phone access.
- Never commit secrets or API keys to the vault. Keep them in SOPS files in the infra repo.

## Plugins (install manually in Obsidian)

Core: Templates, Daily notes, Backlinks, Graph view.
Community (suggested): Dataview, Templater, Smart Connections (points at the Mac mini's Ollama).
