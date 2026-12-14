---
type: note
tags: [meta, workflow]
created: 2026-12-08
---
# How this second brain works

Capture fast, let the local model sort, and use the big models for thinking.

1. **Capture** anything into `00-Inbox/` without deciding where it goes.
2. **Qwen 9B**, running locally through Ollama, works all day: it tags and summarises inbox notes, suggests a folder and related notes, keeps the search index fresh, writes an evening digest into the daily note and drafts the weekly review.
3. **Claude Code** or **Antigravity** file the inbox, distill sources into evergreen notes and run the weekly review, following the playbooks in `_brain/playbooks/`.
4. Anything in `99-Private/` is only ever seen by the local model.

The rules every agent follows are in `AGENTS.md`. See [[Home]].
