@AGENTS.md

## Claude Code

- Slash commands `/capture`, `/daily`, `/inbox`, `/weekly`, `/ask`, `/distill` each run the playbook of the same name in `_brain/playbooks/`.
- Search with `./brain search` first; open the notes it returns before answering from them.
- For cheap bulk work (tagging, one-line summaries) hand off to the local model with `./brain inbox` or `./brain ask` instead of doing it yourself.
