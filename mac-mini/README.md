# Mac mini — local AI host and lab control node

Runs the second brain ([`brain/`](../brain/README.md)): Obsidian, Ollama with Qwen 3.5 9B and the Qwen3 embedding model, the brain's background service, the Claude desktop app, and Antigravity IDE. The notes live here only, in `~/Notes`. It's also the lab's control node: the Brewfile installs everything `make`, OpenTofu, Ansible and Flux need, and `make tui` runs the console UI from here (see [Labs](../docs/Labs.md)).

## Files

| File | Purpose |
|---|---|
| `Brewfile` | Packages and apps (`brew bundle`) |
| `models.txt` | Ollama models to pull: the brain's chat and embedding models |
| `launchd/com.lab.ollama.plist` | Keeps `ollama serve` running on `127.0.0.1:11434` (localhost only). Replaces Homebrew's `ollama` service, which `bootstrap.sh` stops |
| `bootstrap.sh` | Applies all of the above, then `make brain-vault`. Asks before each download |
| `macos.sh` | macOS settings for an always-on lab server: firewall and stealth mode, Rapid Security Responses and XProtect installed automatically (macOS updates and upgrades are downloaded and wait for you), no sleep and restart after power loss, key-only SSH, Touch ID for sudo. `--dry-run` shows the changes |

## Network

Mac mini on VLAN 30 (services), `10.10.30.50`. Ollama listens on `127.0.0.1:11434` only, so nothing on the LAN can reach it. Obsidian runs on the same Mac and uses localhost. From another machine, open an SSH tunnel: `ssh -N -L 11434:127.0.0.1:11434 <user>@10.10.30.50`, then point the client at `http://127.0.0.1:11434`.

## Apply

```bash
./mac-mini/bootstrap.sh
./mac-mini/macos.sh --dry-run   # then without --dry-run
```

Then open `~/Notes` in Obsidian and finish the brain's [setup](../brain/_brain/docs/setup.md) from step 3: the background service, the agents' permissions and the NAS backup. Sign in to Claude and Antigravity manually ([Not managed as code](../docs/Not-managed-as-code.md)).

## Using the local model

The brain's engine (`./brain` in `~/Notes`) uses both models: it sorts the inbox, keeps the search index and writes the digests. No Obsidian AI plugin is needed.
