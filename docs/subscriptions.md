# Subscriptions (manual, not IaC)

These can't be managed as code. Record the plan and the owner here, not the credentials.

| Service | Where it's used | Setup |
|---|---|---|
| Claude (Pro/Max) | Mac mini desktop app, Claude Code on the laptop | Sign in once per device |
| Google Antigravity | Mac mini (and laptop, if used) | Installed by the Brewfile (`antigravity-ide` cask); sign in with the Google account |
| Obsidian Sync (optional) | Phone and laptop access to the vault | Enable in Obsidian settings |

Rules for this setup:

- Don't put account emails, tokens or API keys in this repo. Use SOPS for secrets that code needs.
- Local model (Qwen via Ollama) does not need a subscription. It runs free on the Mac mini.
