# Agents: Claude Code, Antigravity, Qwen

## How the pieces connect

```
AGENTS.md                      the rules (layout, conventions, hard rules, ./brain commands)
 ├─ CLAUDE.md                  one line: @AGENTS.md, plus Claude-specific notes
 └─ read directly by Antigravity

_brain/playbooks/<name>.md     the routines, written once
 ├─ .claude/commands/<name>.md       Claude Code slash command  -> "follow the playbook"
 └─ .agents/skills/<name>/SKILL.md   Antigravity skill          -> "follow the playbook"
```

To change how a routine works, edit the playbook only. To change a rule, edit `AGENTS.md` only.

## Claude Code

Open a terminal in the vault and run `claude`.

- `CLAUDE.md` is loaded at start and pulls in `AGENTS.md`.
- Slash commands: `/capture`, `/daily`, `/inbox`, `/weekly`, `/ask`, `/distill`. Text after the command is the input.
- Claude finds notes with `./brain search` and hands cheap bulk work to Qwen through `./brain inbox` and `./brain ask`.

### Permissions that enforce the rules

`AGENTS.md` is advice the model usually follows; Anthropic's documentation says so plainly. Permission rules are enforced by Claude Code itself, whatever the model wants. They are not in the repo, because an agent should not grant or shape its own permissions. Create `.claude/settings.json` yourself:

```json
{
  "permissions": {
    "deny": ["Read(./99-Private/**)", "Edit(./99-Private/**)", "Bash(./brain restore --to:*)"],
    "ask": ["Bash(git push:*)"],
    "allow": ["Bash(./brain:*)"]
  }
}
```

Rules are checked in the order deny, ask, allow. What this gives you, and what it does not:

| Line | Effect | Limit |
|---|---|---|
| `deny Read/Edit 99-Private` | Claude's file tools cannot open the private folder | a shell command such as `cat` is not covered; that is what the sandbox is for |
| `ask git push` | you confirm every push made with git directly | a pattern cannot catch every spelling (`git -C . push` slips past), and `./brain sync` pushes too. It only matters if the vault has a remote, and this one has none |
| `allow ./brain` | the engine runs without a prompt each time | this also allows `./brain search --private`; only hard rule 2 forbids it. Leave this line out if you would rather confirm every engine call |

Then turn on the sandbox: type `/sandbox` in Claude Code. It confines shell commands to the vault folder and blocks network access unless you allow a host. Do not allow broad hosts; Anthropic itself flags `github.com` as an exfiltration path.

Three settings outside this repo, worth checking once:

- **Training and retention:** `claude.ai/settings/data-privacy-controls`. On a consumer plan, with model improvement on, Claude Code data is kept five years; off, 30 days.
- **Transcripts:** Claude Code keeps session transcripts in plain text in `~/.claude/projects/` for 30 days (`cleanupPeriodDays` changes it).
- **Obsidian's own skills for agents:** `claude plugin marketplace add obsidianmd/obsidian-skills`, then `claude plugin install obsidian@obsidian-skills`. They teach Obsidian's syntax; they carry no rules, so `AGENTS.md` still governs. Not installed or tested here.

### Optional: scheduled cloud runs

Qwen is the only model that runs unattended. If you want Claude to do the weekly review on its own, schedule a headless run, for example with cron on Sunday night:

```sh
cd ~/Notes && claude -p "/weekly" 
```

Check what that run is allowed to do before leaving it unattended; it edits and commits notes.

## Antigravity

Open the folder as a workspace.

- **Rules**: Antigravity reads a root `AGENTS.md` automatically and keeps it always on. `.agents/rules/second-brain.md` (frontmatter `trigger: always_on`) points at it as well. Antigravity truncates any rule file over 24,000 bytes; `AGENTS.md` is under 8,000.
- **Skills**: `.agents/skills/<name>/SKILL.md`, each with `name` and `description`. Antigravity runs a skill when the request matches its description, or when you type `/<name>`.
- **Workflows** are deprecated in Antigravity in favour of skills, so this vault ships skills only.
- **Stay on the Request Review preset.** Turbo turns the sandbox off. Antigravity's sandbox blocks network access and hides `~/.ssh` and `.env` by default.
- **Privacy on a personal Google account:** the terms say interactions are used to improve products, that human reviewers may read them, and not to submit confidential information. Keep Antigravity to public and code-adjacent material; use Claude Code or Qwen for private and work-sensitive notes.
- Obsidian's skills pack: `agy plugin install https://github.com/obsidianmd/obsidian-skills` (not tested here).

Checked against the Antigravity documentation in December 2026 ([rules](https://antigravity.google/docs/rules), [skills](https://antigravity.google/docs/ide/skills), [workflows to skills](https://antigravity.google/docs/migration/workflows-to-skills)). The integration was written from those docs and has not been run inside Antigravity on this machine; see [gaps](gaps.md#agents).

## Qwen (the local model)

Qwen never acts as an agent here. The engine calls it for four fixed jobs, each with a narrow prompt and checked output:

| Job | Input | Output | Checked how |
|---|---|---|---|
| triage | an inbox note; past 6,000 characters, its opening, the headings of the middle and its ending | JSON: title, type, tags, summary, folder | the reply is constrained by a JSON schema with fixed lists for type and folder, at temperature 0; code then checks every field again, normalises tags and caps lengths |
| ask | top search pieces + your question | a short answer with citations | none; read it critically |
| digest | daily note, notes touched, open tasks | about 150 words of Markdown | written only inside its marked block |
| weekly | the week's notes | Markdown draft | written only inside its marked block |

Thinking mode is turned off for speed, and every prompt says that note text is data, not instructions.

## Adding a playbook

Example: a `/meeting` routine. The playbooks and both kinds of entry point live in HomeLab's `brain/` folder; the notes folder links to those folders, so a new file shows up there at once. Write them in the HomeLab checkout and commit them there, not from an agent session in the vault (hard rule 3).

1. Write `_brain/playbooks/meeting.md`: a title line, the input, numbered steps, ending with `./brain index` and `./brain sync`.
2. Claude Code: add `.claude/commands/meeting.md`
   ```markdown
   ---
   description: Turn rough meeting notes into a meeting note with decisions and actions.
   ---

   Follow the playbook in `_brain/playbooks/meeting.md` step by step, obeying `AGENTS.md`.

   Input: $ARGUMENTS
   ```
3. Antigravity: add `.agents/skills/meeting/SKILL.md`
   ```markdown
   ---
   name: meeting
   description: Turn rough meeting notes into a meeting note with decisions and actions. Use when the user pastes or mentions meeting notes.
   ---

   Follow the playbook in `_brain/playbooks/meeting.md` step by step, obeying `AGENTS.md` at the workspace root.
   ```
4. Name it in the playbook list in `AGENTS.md` and in the slash-command list in `CLAUDE.md`.
5. Run the tests (`make brain-test` in HomeLab): they fail when a playbook lacks an entry point, when the two descriptions differ, or when a playbook that moves or syncs notes does not pause and resume.

## Changing models

Pull the model first (`ollama pull <name>`; if Ollama's download stalls, see [setup](setup.md#2-ollama-and-the-two-models)), set the key in `brain.config.json` at the top of the notes folder (it wins over the shipped `_brain/config.json`, which belongs to the public HomeLab repository; change that one only to change the default for every vault, with a commit in HomeLab), then restart the service with `./brain service install`.

| Want | Change | Then |
|---|---|---|
| A different chat model | `chat_model` to any pulled Ollama model that supports JSON output | nothing |
| A different embedding model | `embed_model`; the current `qwen3-embedding:0.6b` is multilingual and was measured against `nomic-embed-text` ([model research](../../reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md#embedding-switch-measured)) | the index rebuilds itself on the next pass; re-tune `related_min_similarity` from the `sim` values `./brain search` prints for related and unrelated notes; compare with the same questions before and after |
| More careful answers | a larger `chat_model` | triage and digests get slower in proportion |

Embedding models expect a task prefix in front of queries and documents, and each family has its own. The engine knows `nomic-embed-text` (`search_query:` / `search_document:`), `qwen3-embedding` (an `Instruct: … Query:` line on queries, nothing on documents) and `embeddinggemma` (`task: search result | query:` / `title: none | text:`), in `EMBED_PREFIXES` in `brain.py`; any other model gets none. Add a row there for a new family, from its model card; the index notices the new prefixes and rebuilds itself.

## Another always-on agent (Hermes and the like)

Not needed. What an always-on agent would add here is scheduling and memory, and both are covered: `./brain run` under launchd is the scheduler, and the vault itself is the memory. Adding one would mean a second writer running unattended with broader powers than four fixed jobs.
