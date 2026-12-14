# How to use your second brain

A hands-on course. Part 1 takes 30 minutes and teaches every tool by using it. Parts 2 to 5 are the routines and recipes that make it pay off, for work and for private life. The last page is a cheat sheet.

Install and configure first: [setup](setup.md). This guide assumes steps 1 to 4 there are done, so `brain` and `cap` work in any terminal.

**The whole idea in three lines**

1. You write things down the moment they occur to you, without organising.
2. A local model (Qwen) organises, indexes and summarises all day, for free and offline.
3. You call a big model (Claude Code or Antigravity) when something needs thinking.

Your job is step 1 and ten minutes of review a day. The rest is machinery.

---

## Part 1: Learn the tools in 30 minutes

Do these in order. Start with `brain status`: you want `ok` next to both models.

### Lesson 1: Capture (3 min)

Capture three real things from your head right now. One work idea, one thing you read, one task.

```sh
cap Idea: graph blocked connections per VLAN from the nftables logs in Loki
brain capture "Retrieving a memory strengthens it more than rereading. From Make It Stick, ch. 2." -t "Retrieval practice"
cap "- [ ] renew the homelab domain 📅 2026-12-20"
```

Each prints the path of a new note in `00-Inbox/`. Notice what you did not do: pick a folder, add tags, think of a title.

Every way in ends in the same place:

| From | How | Lands as |
|---|---|---|
| Obsidian | new note (`Cmd N`) | `00-Inbox/<your title>.md` |
| Terminal | `cap text` or `brain capture "text"` | `00-Inbox/2026-12-08 141325.md` |
| Terminal, with title | `brain capture "text" -t "Retrieval practice"` | `00-Inbox/Retrieval practice.md` |
| A pipe | `pbpaste \| brain capture - -t "Clipboard"` | same |
| Claude Code or Antigravity | `/capture the thing to remember`, or "note this: …" | same, through the capture playbook |
| Phone | not built yet; see [gaps](gaps.md#capture) | |

Write the way you think. Tags and folders are triage's job.

### Lesson 2: Let Qwen sort (3 min)

```sh
brain inbox
```

About ten seconds per note. Open one of the notes in Obsidian and look at its properties. A capture like this:

```markdown
---
type: note
tags: []
created: 2026-12-08
---
Idea: use the nftables gateway logs in Loki to build a Grafana panel that shows
blocked connections per VLAN. Could reuse the Prometheus alert rules from the k3s cluster.
```

comes back like this (real output from Qwen 9B):

```markdown
---
type: idea
tags: [networking, grafana, nftables, monitoring]
created: 2026-12-08
title: Grafana Panel for Blocked Connections per VLAN
summary: "Propose building a Grafana panel using nftables gateway logs in Loki to visualize blocked connections by VLAN, potentially reusing existing k3s Prometheus alert rules."
suggested_folder: 05-Notes
related: []
triaged: 2026-12-08
---
Idea: use the nftables gateway logs in Loki …   (body untouched)
```

Your text is never changed. Notes in Spanish get Spanish titles and summaries, most of the time: the model is told to keep the note's language, and once gave a Spanish capture an English title.

When the service is on (Lesson 8) this happens by itself within ten minutes of a capture.

### Lesson 3: File (3 min)

Accept Qwen's suggestions as they are:

```sh
brain inbox --move
```

The notes move to their folders; the timestamp-named one gets a real title. If you disagree with a suggestion, edit `suggested_folder` in the note's properties first.

Two ways to file, pick per batch:

| | `brain inbox --move` | `/inbox` in Claude Code or Antigravity (Lesson 7) |
|---|---|---|
| Who decides | Qwen's suggestion, as is | a stronger model reads each note |
| Speed | instant | a minute or two |
| Also does | renames timestamped captures to their title, fixes links | rewrites the text (original kept under `## Raw`), weaves in `[[links]]`, links back from an existing note, pulls tasks out |
| Good for | quick thoughts, obvious notes | anything you will want to find and build on |

Where things go is decided by when you will use them, not by topic:

| If it is… | It goes in | Example |
|---|---|---|
| needed now, for work with a goal and an end | `02-Projects/` | `Grafana firewall panel.md` |
| a responsibility with no end | `03-Areas/` | `Homelab.md` |
| someone else's material, for a day you cannot date | `04-Resources/` | an article, a book, a how-to |
| your own idea, one per note | `05-Notes/` | `Retrieving a memory strengthens it more than rereading.md` |
| done, dropped, or never going to be used | `06-Archive/` | nothing is deleted |
| sensitive | `99-Private/`, created there directly | see Part 5 |

One topic can live in two places: "RAG systems" in general is a resource; "build a RAG system at work" is a project whose note links to it. The full note conventions (frontmatter, names, links, tasks) are in [AGENTS.md](../../AGENTS.md#note-conventions); they apply to you as much as to the agents.

### Lesson 4: Find (3 min)

```sh
brain search "firewall dashboards"          # finds the nftables idea without sharing a word with it
brain ask "what did I note about memory and rereading?"
```

`search` returns notes; `ask` returns a short answer with `[[citations]]`, written by Qwen from your notes only. Both work offline.

### Lesson 5: Tasks and the dashboard (3 min)

```sh
brain tasks          # every open checkbox, by note
brain tasks --due    # dated ones, soonest first, overdue marked
brain dashboard      # refresh Home.md now
```

Open `Home` in Obsidian: inbox count, open and overdue tasks, active projects, recent notes. Tick a task off right in the note it lives in.

### Lesson 6: Daily note and digest (3 min)

```sh
brain daily          # creates today's note
```

Open it. Write one line under **Log**. Then:

```sh
brain digest
```

Scroll to the bottom:

```markdown
## AI digest
**Today** what you worked on, from the notes you touched
**Ideas** things worth developing, linked
**Tomorrow** up to three next steps, overdue tasks first

**Recall** (before opening, say from memory what each note claims and why): [[Note A]] · [[Note B]]

*3 notes touched · 1 open tasks · qwen3.5:9b-q4_K_M · 2026-12-08 21:00*
```

Normally this appears by itself at 21:00, or on the next pass if the Mac was asleep; `brain digest 2026-12-05` rewrites a past day. It is a 9B model's reading of your day: a prompt for tomorrow, not a record. Anything that matters goes in **Log**, in your words.

### Lesson 7: Call a big model (5 min)

In the vault folder run `claude`, then try:

```
/ask what do I know about monitoring the firewall, and what is missing?
/inbox
/daily
```

In Antigravity, open the folder and type the same `/names`, or just say what you want ("file my inbox").

The difference from `brain ask`: Claude opens the notes and reads them whole, reasons across them, and can edit, link and create notes. It costs tokens and sends what it reads to the cloud, so it is for thinking, not for housekeeping.

### Lesson 8: Switch on the autopilot (2 min)

```sh
brain service install
brain service status       # running
tail -f .brain/brain.log   # watch a pass; Ctrl C to leave
```

From now on, every ten minutes: triage, index, dashboard, a git commit. Every six hours a backup archive. At 21:00 the digest. Sunday 21:00 the weekly draft. It starts at login and catches up on what it missed while the Mac slept.

You have now used every tool. The rest of this guide is about using them well.

---

## Part 2: The daily rhythm

Total cost: about ten minutes a day.

### Morning (3 min)

1. Open today's daily note (Obsidian command *Open today's daily note*).
2. Read **Tomorrow** in yesterday's digest and `brain tasks --due`.
3. Write at most three lines under **Focus**. Three, not ten: it is the list of what would make today a good day.

Or let an agent prepare it: `/daily` does steps 2 and 3 as a proposal, and you edit.

### During the day (seconds each)

- **Thought, idea, link, quote, task**: `cap …` and go back to what you were doing.
- **Something happened** (a decision, a call, a fix): one line under **Log** in the daily note. `14:10 fixed the Loki retention, cause was X`.
- **Looking for something**: `brain search` before Google. You have probably met this problem before.

The rule that makes everything else work: **capture takes under ten seconds or you will stop doing it.** Never tidy while capturing.

### Evening (2 min)

Read the digest. Do the **Recall** line at the bottom: say from memory what the two notes it names claim, then open them. If an idea in the digest deserves more, `cap` one line about it for tomorrow.

### When the inbox reaches about ten notes (5 min)

`/inbox` in Claude or Antigravity. Read what it filed where. This is where captures become notes you can build on.

---

## Part 3: The weekly review (20 min, Sunday or Monday)

Qwen has already drafted `01-Daily/Weekly/<year>-W<week>.md`.

```
/weekly
```

The agent asks you four questions, records your answers under **My review**, and then tidies. Answer before you read the AI draft: writing it yourself is the part that makes the week stick, and the draft is there to catch what you forgot.

| Question | Why |
|---|---|
| What actually got done? | the draft lists activity; you know what mattered |
| What did I learn that I will want again? | each answer becomes an evergreen note in `05-Notes/` |
| What is stuck, and what is the very next action? | a project with no next action is a wish |
| What are next week's five priorities? | these feed the morning **Focus** all week |

Finish with `brain doctor`. Typical output:

```
ok  Broken links: 0
ok  Duplicate note names (links are ambiguous): 0
!!  Orphans (no links in or out): 2
      05-Notes/Some lonely idea.md
!!  Overdue tasks: 1
      2026-12-01 write the LogQL query 📅 2026-12-01 (02-Projects/Grafana firewall panel.md)
```

Fix what it flags: orphans get a link or go to the archive; overdue tasks get done, re-dated or deleted; every active project gets a next action; the backup line should show a recent date.

Then the agent checks the content of the week's notes against older ones: contradictions, claims a newer source has superseded, and concepts that come up in three or more notes with no note of their own. It proposes each fix; you say yes or no.

If you skip the weekly review for a month the vault becomes a pile. If you do only this and capture, it works.

---

## Part 4: Recipes for work

Each recipe: where it lives, how to start it, what to ask the models.

### Run a project

- **Lives in** `02-Projects/<Project name>.md` (template: *Project*). One note; split into a folder only when it outgrows a page.
- **Fill in** Goal and "Done when". Keep **Next actions** as real checkboxes with dates.
- **Log** one line whenever you work on it.
- **Ask Claude**: `Read [[Grafana firewall panel]] and everything linked to it. What is the shortest path to "done when"? Update Next actions.`
- **When finished**: set `status: done`, then `brain mv "02-Projects/Grafana firewall panel.md" 06-Archive/`.

### Meetings

- **During**: type rough notes into a new note (it lands in the inbox). Names, decisions, who does what. Ugly is fine.
- **After**, to Claude: `Turn 00-Inbox/<note> into a meeting note with the Meeting template. Decisions and actions separate. Each action a task with owner and date. Link the project.`
- **Result**: actions show up in `brain tasks --due` and in the digest when they go overdue.

### Troubleshooting log (the highest-value habit for technical work)

When you fix something that took more than fifteen minutes:

```sh
cap "Loki dropped logs from the gateway. Cause: retention compactor disabled after upgrade. Fix: compactor.retention_enabled=true. Symptom: gaps in Grafana after 24h"
```

Symptom, cause, fix, in your own words. Six months later `brain search "gaps in grafana"` finds it in a second, and you do not debug it twice. After a few of these on one system, ask: `/distill my notes tagged loki into one runbook in 04-Resources`.

### Runbooks and how-tos

- **Lives in** `04-Resources/` (template: *Resource*).
- Paste the commands that worked, with one line each saying why.
- **Ask Qwen, offline, mid-incident**: `brain ask "how do I rotate the WALLIX admin cert?"`. It answers from your runbook and cites it.

### Decisions

When you choose between options, capture the choice and the reason while you still remember it:

```sh
cap "Decision: bpg/proxmox provider over telmate for OpenTofu. Why: maintained, supports PVE 9 SDN. Rejected telmate: stale. Revisit if bpg drops cloud-init support"
```

Later: `/ask why did we choose the bpg provider?`

### Learning: a certification, a tool, a book

1. Put the source in `04-Resources/` (paste, or clip with the Obsidian Web Clipper into the inbox).
2. `/distill <the note or a URL>`: you get three to seven evergreen notes in `05-Notes/`, each one idea in plain words, linked to the source.
3. Test yourself: ask Claude `Write ten exam-style questions from my notes tagged wallix, answers hidden under a heading at the end`, and answer them from memory before looking.

Rereading feels like learning; writing the idea in your own words and retrieving it is learning. That is what the evergreen notes are for.

### People

One note per person you work with regularly, in `03-Areas/People/`. After a conversation, one dated line: what they care about, what you promised. Before the next one: open the note.

### Think with it

The vault earns its keep when you ask it questions that cross notes:

```
/ask across my project notes and logs from the last month: what keeps slowing me down?
/ask what have I written about backups, and where do the notes contradict each other?
Draft a design doc for the cyber range network from my notes. Mark every claim with its source note and list what I have not decided yet.
```

---

## Part 5: Recipes for private life

### The one rule first

Two kinds of private notes, two places:

| Kind | Where | Who sees it |
|---|---|---|
| Personal but not sensitive: books, trips, hobbies, goals, home projects | the normal folders | Qwen, Claude and Antigravity when you ask them; the vault's git history and backups, on your own disks |
| Sensitive: health, money, family matters, anything about other people, documents | `99-Private/` | Qwen only. Never in git, never shown to a cloud model |

**Sensitive notes are created directly in `99-Private/`** (in Obsidian: right-click the folder → *New note*). Do not `cap` them: the inbox is committed to git history and open to the cloud agents within ten minutes.

Use them with the local model:

```sh
brain search "dentist" --private
brain ask "when did I last change the boiler filter and what did it cost?" --private
```

What the private folder gives up: no automatic triage, no digest, its tasks do not appear in `brain tasks`, and Claude will not touch it. Passwords and recovery codes still belong in a password manager, not here.

### Journal

Use the daily note's **Log** for what happened and a `## Journal` heading for how it went. Feelings you would not want a cloud agent to read go in `99-Private/Journal/<date>.md` instead. Once a month: `brain ask "what themes come up in my journal this month?" --private`.

### Home and admin

`03-Areas/Home.md`, `03-Areas/Car.md`, `03-Areas/Finances.md` (or in `99-Private/` if they carry numbers and account details). Each is a running log plus dated tasks:

```markdown
- 2026-11-02 boiler serviced, 95 €, technician said replace the valve next year
- [ ] car inspection 📅 2027-03-10
- [ ] renew passport 📅 2027-06-01
```

Dated tasks in the normal folders surface in `brain tasks --due`, the dashboard and the digest. That alone replaces a reminders app for anything slower than "today".

### Health

In `99-Private/Health.md`: appointments, results, what the doctor said, in dated lines. Before an appointment: `brain ask "summarise my knee problem history with dates" --private`.

### Books, films, articles

One note per item in `04-Resources/`, with what you thought, not a summary of the plot. `/distill` the ones that changed your mind. A year later: `/ask what did I read about habit formation and what did I conclude?`

### Trips and events

A project note per trip: bookings, ideas, packing list as checkboxes. Archive it afterwards; next time, `brain search "packing list"` gives you a head start.

### Goals

`03-Areas/Goals <year>.md` with three to five goals, each linked to the projects that serve it. In the weekly review, the agent can check: `Which of my goals had no activity this week?`

---

## Part 6: Which tool for which job

| You want to… | Use | Why |
|---|---|---|
| save something | `cap` / `Cmd N` | fastest |
| find a note | `brain search` | instant, offline |
| a quick fact from your notes | `brain ask` | offline, free, about 10 s |
| anything involving `99-Private/` | `brain ask --private` | the only model allowed there |
| file the inbox well, rewrite, link | `/inbox` in Claude or Antigravity | needs judgement |
| reason across many notes, plan, write | Claude Code | strongest at reading and thinking |
| long edits across many files, work next to code, browse the web for sources | Antigravity | it is an IDE with a browser |
| check the vault's health | `brain doctor` | no model needed |
| see where things stand | `Home.md` | always current |

A good default: **Qwen for looking things up, Claude for making things.**

### Prompts that work with the agents

- Point at notes by name: `Read [[Homelab]] and the three most recent daily notes, then…`
- Ask for sources: `…and cite the note for every claim.`
- Ask for gaps: `…and list what my notes do not answer.`
- Ask for a proposal before a change: `Propose the new structure first; do not move anything until I say so.`
- Reuse the routines: "do the inbox", "weekly review", "distill this" all trigger the playbooks.

### Check what the models write

- Qwen's tags and folder suggestions are right most of the time, not always. Glance at them.
- The digest is a small model's reading of your day. Useful as a nudge, not as a record.
- Claude's edits are in git: `git log -p -3` shows exactly what changed, and anything can be undone.
- After an agent has read clipped web pages, read its proposals with extra care: pages can contain text aimed at AIs.

---

## Part 7: Habits that decide whether this works

| Do | Because |
|---|---|
| Capture everything, organise nothing at capture time | friction kills the habit |
| One idea per evergreen note, title is the claim | small notes link and get reused; essays get lost |
| Write in your own words | pasted text is storage, rewritten text is understanding |
| Link every new note to at least one other | links are how you find things you did not search for |
| Put a date on any task that has one | undated tasks never surface |
| Keep the inbox under about twenty notes | a full inbox stops being read |
| Do the weekly review | it is the one step nothing automates |
| Rename and move in Obsidian or with `brain mv` | plain `mv` breaks links |

What to avoid, and how far each piece of advice is backed by evidence: [best practices](best-practices.md#9-what-not-to-do).

### Your first week

| Day | Do |
|---|---|
| 1 | Part 1. Create notes for your two or three live projects from the Project template. |
| 2 to 5 | Capture at least five things a day. Morning **Focus**, evening digest. Nothing else. |
| 3 | First `/inbox`. Notice how much better filed notes are than raw captures. |
| 5 | Write your first troubleshooting or decision note on purpose. |
| 7 | First `/weekly`. Then `brain doctor`. Adjust `digest_hour` if 21:00 does not suit you: put `{"digest_hour": 20}` in `brain.config.json` at the top of the notes folder, then `brain service install`. |

After a week you will know which recipes you use. Delete the idea of the rest.

---

## Cheat sheet

```
CAPTURE     cap <text>                      brain capture "<text>" -t "Title"
            pbpaste | brain capture - -t "Clipboard"       Obsidian: Cmd N

FIND        brain search "<words>"          brain ask "<question>"
            add --private to include 99-Private (you only, never agents)

SORT        brain inbox                     triage now
            brain inbox --move              file by Qwen's suggestion
            brain mv "<note>" <folder|new name>            move/rename, links fixed

DAY         brain daily                     brain tasks [--due]
            brain digest [YYYY-MM-DD]       brain dashboard

WEEK        brain weekly                    brain doctor

BACKUP      brain backup [--list|--verify]  brain restore --drill
            brain restore --to <new folder>                 never into the live vault

ENGINE      brain status                    brain index [--rebuild]
            brain sync                      brain service install|uninstall|status
            tail -f .brain/brain.log

AGENTS      /capture  /daily  /inbox  /weekly  /ask  /distill
            (Claude Code: run `claude` in the vault · Antigravity: open the folder)

FOLDERS     00-Inbox  01-Daily  02-Projects  03-Areas  04-Resources
            05-Notes  06-Archive  99-Private (local only)

TASK        - [ ] text 📅 2026-12-31
```

Next: [best practices](best-practices.md) for where to spend effort and how far to trust each tip, and [backup](backup.md) to put a copy on the NAS.

More detail: [setup](setup.md) · [engine reference](engine.md) · [agents](agents.md) · [privacy](privacy.md) · [troubleshooting](troubleshooting.md)
