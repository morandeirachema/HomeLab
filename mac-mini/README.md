# Mac mini — local AI host and lab control node

Runs the second brain's local side: Obsidian, Ollama with Qwen 3.5 9B, the Claude desktop app, and Antigravity IDE. It's also the lab's control node: the Brewfile installs everything `make`, OpenTofu, Ansible and Flux need, and `make tui` runs the console UI from here (see [Labs](../docs/Labs.md)).

## Files

| File | Purpose |
|---|---|
| `Brewfile` | Packages and apps (`brew bundle`) |
| `models.txt` | Ollama models to pull |
| `launchd/com.lab.ollama.plist` | Keeps `ollama serve` running on `127.0.0.1:11434` (localhost only) |
| `bootstrap.sh` | Applies all of the above. Asks before each download |
| `macos.sh` | macOS settings for an always-on lab server: firewall and stealth mode, automatic security updates (macOS upgrades wait for you), no sleep and restart after power loss, key-only SSH, Touch ID for sudo. `--dry-run` shows the changes. From the Lab repo's `mac/macos.sh`, Mac mini part only |

## Network

Mac mini on VLAN 30 (services), `10.10.30.50`. Ollama listens on `127.0.0.1:11434` only, so nothing on the LAN can reach it. Obsidian runs on the same Mac and uses localhost. From another machine, open an SSH tunnel: `ssh -N -L 11434:127.0.0.1:11434 <user>@10.10.30.50`, then point the plugin at `http://127.0.0.1:11434`.

## Apply

```bash
./mac-mini/bootstrap.sh
./mac-mini/macos.sh --dry-run   # then without --dry-run
```

Then open `vault/` in Obsidian. Sign in to Claude and Antigravity manually (see `docs/subscriptions.md`).

## Using the local model

Point Obsidian AI plugins (for example Smart Connections or Copilot) at `http://127.0.0.1:11434`. Use `nomic-embed-text` for embeddings and the Qwen tag for chat.
