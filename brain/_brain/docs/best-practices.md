# Best practices

What the research says about using a vault like this one well, turned into things to do. The [how-to](howto.md) teaches the tools; this page is about judgement: where to spend effort, what to skip, and how far to trust each claim.

Full findings with every source: [the research report](../../reports/Obsidian%20second%20brain%20and%20NAS%20backup.md).

## How strong is each piece of advice

Second-brain advice mixes tested science with habit. Each item below carries one of four labels.

| Label | Means |
|---|---|
| **Evidence** | peer-reviewed studies, usually meta-analyses |
| **Documented** | stated by the vendor whose product it concerns |
| **Convention** | what the method's authors and experienced users do; never tested |
| **Judgement** | reasoning from the above, applied to this vault |

The uncomfortable summary: the best-supported advice is about what you do with your own head, and the best-documented risks are about machines reachable from outside. The folder scheme and review rituals that fill most second-brain guides have never been tested against anything.

## The twelve that matter most

| # | Practice | Label |
|---|---|---|
| 1 | Write notes in your own words; never just paste or highlight | Evidence |
| 2 | Try to recall a note before you reread it | Evidence |
| 3 | Rewrite the weekly AI draft yourself instead of accepting it | Evidence (generation effect), applied by judgement |
| 4 | Empty the inbox at least weekly; process, do not collect | Convention, universal among practitioners |
| 5 | Every active project has one concrete next action | Convention (GTD) |
| 6 | Dates only on tasks with a real deadline | Evidence, indirect |
| 7 | Keep the private folder away from cloud agents with a rule that is enforced, not requested | Documented |
| 8 | Never give one agent session private data, untrusted web text and network access at once | Documented |
| 9 | Let the local model be the first reader of anything untrusted or sensitive | Judgement |
| 10 | Treat every AI summary as a draft with sources to check | Evidence (measured error rates) |
| 11 | Test a restore; a backup you have not restored is a hope | Documented, unanimous |
| 12 | Keep employer-confidential material out of the vault | Legal commentary; judgement |

## 1. Capture less, process more

**The failure every abandoned vault shares:** capturing is cheap and feels productive, processing is deferred, and the vault turns into storage nobody reads. Practitioners call it the collector's fallacy: knowing *about* something is not knowing it. One writer deleted 10,000 notes after seven years because the vault had become "a mausoleum". These are anecdotes, but they all describe the same shape. *(Convention)*

What to do here:

- **A time rule, not a size rule.** The inbox is emptied at least once a week. `./brain doctor` flags anything older than seven days.
- **Decide fast or delete.** A fleeting capture becomes a real note within a day or two, or goes. Deleting is a valid way to process.
- **Ask before clipping:** "what will I do with this?" If there is no answer, do not save it. `/distill` three ideas from an article beats keeping the article.
- **File by use, not by topic.** Which project does this serve? If none, which area? If none, is it reference? Otherwise archive or delete. That is the order PARA prescribes, and it is why triage suggests a folder instead of a category.

## 2. Write to remember

This is the part with real evidence. *(Evidence)*

| Finding | Size | Source |
|---|---|---|
| Testing yourself beats restudying | g = 0.50 across 222 classroom studies | Yang et al. 2021 |
| Spaced retrieval beats massed | g = 0.74 | Latimier et al. 2021 |
| Producing material yourself beats reading it | d ≈ 0.40 across 86 studies | Bertsch et al. 2007 |
| Highlighting, rereading, plain summarising | rated low utility | Dunlosky et al. 2013 |
| Rereading raises confidence while lowering recall | | Roediger and Karpicke 2006 |

Two famous claims did **not** hold up: that handwriting beats typing because typists transcribe (direct replications failed; the remaining advantage is small), and the "Google effect" experiment often cited against note-taking apps.

A caveat applies to all of it: the studies are of students learning set material over days or weeks. Applying them to an adult's working knowledge over years is extrapolation.

What to do here:

- **Own words, always.** When you file a capture, rewrite the idea as you would explain it. The inbox playbook keeps the original under `## Raw` so nothing is lost.
- **Use the Recall line.** Each evening the digest ends with two older notes from `05-Notes/`: *"before opening, say from memory what each note claims and why"*. Do that for ten seconds, then open them. Opening first turns retrieval back into rereading.
- **The digest is rereading; the weekly review is generation.** Skim the digest. But write `## My review` yourself, above the AI draft, before you read the draft. The draft is there to catch what you forgot, not to write it for you.
- **Do not bold and highlight clippings.** It feels like work and does little.
- **Distill, then mark it yours.** Notes an agent writes are tagged `origin: agent`. Remove the line when you have rewritten the note in your own words. A vault full of `origin: agent` is a library, not a memory.

## 3. Structure: as little as works

Everything in this section is *Convention*. No study has compared folders with links, or PARA with anything.

- **Two rule sets, on purpose.** Projects, Areas, Resources and Archive are organised by *actionability* (PARA). `05-Notes/` is organised by *concept*: one idea per note, whatever project it came from. Project folders hold working material; `05-Notes/` holds what outlives the project.
- **Titles are claims.** `Retrieving a memory strengthens it more than rereading`, not `Memory`. A title that states a claim can be linked into a sentence and tells you whether you still agree.
- **Say why you link.** `See [[X]]` is weak. `This contradicts [[X]] because…` is a thought. Rule from the Zettelkasten tradition worth adopting whole.
- **Few tags, for type or status.** Topic tags get messy fast and need upkeep; links and search do that job. Let triage suggest tags, and do not curate them.
- **Structure must be earned.** No new folders until something hurts. Make an index note (a "map of content") only when a cluster of notes has become hard to hold in your head.
- **Fixed conventions remove decisions:** dates always `YYYY-MM-DD`; one name per note across the vault (`doctor` checks); plain Markdown.
- **Keep subfolders shallow.** Four top folders and a small number beneath them is the PARA rule.

## 4. Tasks and the weekly review

- **Write next actions, not intentions.** A next action is a physical, visible thing: `- [ ] email Ana the two quotes`, not `- [ ] sort out boiler`. *(Convention, GTD)*
- **Under two minutes? Do it now** instead of writing it down. *(Convention, GTD)*
- **Every active project has an open task.** This is the single check GTD's weekly review insists on. `./brain doctor` lists active projects with none. A project with no next action is a wish; give it one, or set `status: waiting`, or archive it.
- **Date only real deadlines.** People pick unimportant tasks over important ones when the unimportant ones merely look urgent (the "mere urgency effect"). If everything has a date, nothing does. *(Evidence, indirect)*
- **Three priorities a day** is a habit from productivity writers, with no experimental test. Its indirect support: detailed plans help one goal and hurt many; people underestimate how long things take; writing a specific plan for an unfinished goal stops it nagging. Use three because it is small, not because it is proven. *(Convention)*
- **Keep the weekly review to thirty minutes.** One that takes two hours stops happening. Inbox to zero, every project has a next action, five priorities for the week, `./brain doctor`. *(Convention)*

## 5. Work and private in one vault

- **One vault.** People who split work and personal report a hole in their links and too much friction. Obsidian's CEO advises against splitting. The exception is an employer-managed computer: do not put a private vault on one. *(Convention)*
- **Keep what you learned; keep out what belongs to the employer.** Your skills and understanding are yours. Copying confidential business information to personal devices or personal cloud accounts is exactly what gets people sued. A working test: anything an exit interview would list stays out. That means credentials, customer data, internal documents, non-public architecture, source code. *(US legal commentary, not advice; rules vary by country and contract)*
- **Remember where notes go.** No note goes to GitHub: the vault has no remote. But anything an agent opens is sent to its provider, so a work note in this vault is possibly a work note at Anthropic or Google.
- **Work in its own subfolders** (`02-Projects/Work/…`, `03-Areas/Work/…`), so it can be exported or removed in one move when a job ends.
- **No secrets in notes at all.** Not even in `99-Private/`. Obsidian itself says it cannot restrict what community plugins read. Passwords live in a password manager.

## 6. Working with the agents

### Who may read what

The three models differ in what they can leak, and that decides the split. *(Documented; the mapping is judgement)*

| | Sees | Can act | Where your text goes | Use for |
|---|---|---|---|---|
| **Qwen, local** | everything, including `99-Private/` | nothing: it has no tools, only returns text | nowhere | first reader of anything untrusted or sensitive; triage, search, digests |
| **Claude Code** | what it opens or searches | edit files, run commands, push | Anthropic. On a consumer plan: kept 30 days with model training off, **five years with it on** | thinking, filing, writing, reviews |
| **Antigravity, personal Google account** | what it opens | edit, run, browse | Google. Terms allow human reviewers to read interactions and say not to submit confidential information | code-adjacent and public material |

Do these once:

- Check your Claude setting at `claude.ai/settings/data-privacy-controls`.
- Know that Claude Code keeps session transcripts in plain text under `~/.claude/projects/` for 30 days. They are in any whole-Mac backup.
- Keep Antigravity on a personal account away from private and work-sensitive notes.
- Ollama's cloud features are on by default. To be sure nothing leaves: set `OLLAMA_NO_CLOUD=1` for the Ollama app.

### Rules request; settings enforce

`AGENTS.md` is advice the model usually follows. It is not a lock. Neither is `.gitignore`, a `.claudeignore` file (it does nothing), or Obsidian's "Excluded files" (it only hides things in the interface). In a 2025 incident an agent refused to open a protected file with its file tool and then read it with `cat`. *(Documented)*

What does hold: permission rules, which the program enforces whatever the model wants. The settings to add are in [agents](agents.md#permissions-that-enforce-the-rules): a deny on reading `99-Private/`, a confirmation before `git push`, and the sandbox.

### The lethal trifecta

An agent is dangerous when it has all three of: **private data**, **untrusted text** (a web clipping, a pasted email), and **a way to send data out** (network, push). Hidden instructions in the text can then make it send your data somewhere. Every authority consulted, including Anthropic, says filtering does not solve this; the defence is to remove one leg. *(Documented)*

Practical version for this vault:

- **Let Qwen read clippings first.** It can be fooled, but it cannot act. Triage output is forced through a fixed schema.
- **Session that reads untrusted material:** no web access, no push. Review the diff, then commit yourself with `./brain sync`.
- **Session that browses the web:** point it at a specific note or folder, not the whole vault.
- **In Antigravity:** stay on the Request Review preset. Never Turbo, which turns its sandbox off.
- **Do not count on yourself to catch it.** In Anthropic's own study, people approved a planted dangerous command 86% of the time.

### Keep your notes yours

Reported from people running agents on their vaults for months: *(Convention, practitioner reports)*

| Problem | Countermeasure here |
|---|---|
| Agent output drifts: stale sections, duplicate pages, dead links | `./brain doctor` in every weekly review; hard rule 7 |
| Note explosion: one test turned two papers into 120 notes | `/distill` caps at three to seven notes per source; process one source at a time |
| Overstatement: caveats dropped, a niche trick presented as standard | every claim cites its source note; read before you trust |
| Renames outside Obsidian break links | agents must use `./brain mv` |
| You stop learning because the agent did the writing | section 2: your words, your review |

Two standing rules, now in `AGENTS.md`: agents **propose before they restructure** (no new folders, bulk renames or merges without your yes), and anything an agent writes is marked `origin: agent`. "Claude proposes, you dispose." And the most useful thing an agent does in a vault is clerical: filing, linking, checking. Let it.

### Official tooling worth adding

Obsidian shipped two things in 2026 that this vault does not depend on but works well with: *(Documented)*

- **Agent skills** that teach Obsidian's own syntax (properties, Bases, canvas). Install once:
  `claude plugin marketplace add obsidianmd/obsidian-skills` then `claude plugin install obsidian@obsidian-skills`. For Antigravity: `agy plugin install https://github.com/obsidianmd/obsidian-skills`.
- **A command-line interface** (Obsidian 1.12 or later, Settings → General → Command line interface; the app must be running). Its `obsidian unresolved`, `orphans` and `backlinks` use Obsidian's own index. `./brain doctor` and `./brain mv` do the same jobs without the app, which is what the background service needs.

Neither was installed or tested here; Obsidian is not on this Mac yet.

## 7. Getting the most from the local model

- **It is better than its size suggests, and still wrong sometimes.** On a public benchmark a similar 8B Qwen model invents something in about 1 summary in 20, the same band as much larger models; the worst small models exceed 1 in 5. Your exact model is not on that list. *(Evidence; your model unmeasured)*
  Seen here during testing: a note about the `bpg/proxmox` provider was titled "OpenTofu **BGP** Provider Selection". Plausible, confident, wrong.
- **So: drafts cite, you check.** The digest and weekly draft link the notes they drew on. Titles and tags from triage are suggestions; fix them when you file.
- **What the engine already does for you** *(Documented practice)*: forces triage output through a JSON schema with a fixed list of types and folders; temperature 0 for classification; thinking off; an explicit context size (Ollama's default is small and overflow fails silently); checks every field again in code.
- **Long notes are judged by a sample.** Past 6,000 characters triage reads the opening, the headings of the middle and the ending. Put the point at the top.
- **Mixed Spanish and English is handled.** The embedding model is the multilingual `qwen3-embedding:0.6b`. On ten real questions, seven of them Spanish, it put the right note first nine times; the English-centred `nomic-embed-text` it replaced managed six ([measured](../../reports/Local%20model%20for%20a%2016%20GB%20Mac%20mini.md#embedding-switch-measured)). Ten questions on eleven notes is a small test: when the vault is bigger, write twenty questions, note which note should answer each, and rerun them after any model change. *(Measured here, small sample)*
- **Search is keyword plus meaning for a reason.** Your queries contain names, hostnames and dates that embeddings blur. If a search misses, add the exact word you remember.

## 8. Small things that add up

- **Capture has to take under ten seconds** or you will stop. Never tidy while capturing.
- **Put the point first** in any note: models, search excerpts and future-you all read the top.
- **Log decisions with the reason and what you rejected.** These are the notes you will be gladdest to find.
- **One line in the daily Log** when something happens beats a paragraph you never write.
- **Search before you ask the web.** You have probably met the problem before.
- **Ask agents for gaps:** "what do my notes not answer?" is often more useful than the summary.
- **Review what an agent changed** with `git log -p -3`. Everything is undoable.
- **Leave `Home.md` open.** Inbox count, overdue tasks and the backup date are the three numbers that tell you whether the system is healthy.
- **Plugins:** install few. Each community plugin can read every note and reach the internet.
- **Do not open the vault from the NAS, and do not put it in a sync folder** (iCloud, Synology Drive, Dropbox). Git says syncing a repository this way can corrupt it, and Obsidian does not support network drives. The NAS is for backups.

## 9. What not to do

| Avoid | Why |
|---|---|
| Designing the perfect folder tree first | untested, and you will change it; earn structure |
| Collecting articles to read "later" | the collector's fallacy |
| Letting an agent write your evergreen notes and leaving them | removes the part that produces understanding |
| Accepting the weekly draft as your review | same |
| Dating every task | urgency crowds out importance |
| Trusting a summary you did not check against its source | roughly 1 in 20 contains something unsupported |
| Giving one agent session private notes, web clippings and the network together | the lethal trifecta |
| Treating `AGENTS.md` or `.gitignore` as protection | they request; they do not enforce |
| Assuming the backup works | test a restore |
| Storing work secrets or any password in a note | legal and security exposure |

## 10. Maintenance calendar

| When | Do | Time |
|---|---|---|
| Daily | capture; three lines of Focus; read the digest; do the Recall line | 10 min |
| Weekly | `/weekly`: inbox to zero, a next action for every project, your own review, `./brain doctor` | 30 min |
| Monthly | restore one note from a NAS snapshot; glance at the Time Machine date; skim `origin: agent` notes and rewrite or delete a few | 15 min |
| Quarterly | `./brain restore --drill`; update DSM and check Security Advisor; delete notes you no longer want | 20 min |
| Yearly | rehearse losing the NAS; review what work material is in the vault; rerun your search test questions | 1 h |

## Sources

Method authors: [PARA](https://fortelabs.com/blog/para/) and [weekly review](https://fortelabs.com/blog/the-one-touch-guide-to-doing-a-weekly-review/) (Forte) · [GTD weekly review checklist](https://gettingthingsdone.com/wp-content/uploads/2014/10/Weekly_Review_Checklist.pdf) (Allen) · [evergreen notes](https://notes.andymatuschak.org/Evergreen_notes_should_be_concept-oriented) and [titles as claims](https://notes.andymatuschak.org/Prefer_note_titles_with_complete_phrases_to_sharpen_claims) (Matuschak) · [Zettelkasten introduction](https://zettelkasten.de/introduction/) and [the collector's fallacy](https://zettelkasten.de/posts/collectors-fallacy/) · [maps of content](https://blog.linkingyourthinking.com/notes/mocs-overview) (Milo) · [How I use Obsidian](https://stephango.com/vault) (Ango)

Learning research: [Yang et al. 2021](https://doi.org/10.1037/bul0000309) · [Latimier et al. 2021](https://eric.ed.gov/?id=EJ1310148) · [Bertsch et al. 2007](https://pubmed.ncbi.nlm.nih.gov/17645161/) · [Dunlosky et al. 2013](https://pubmed.ncbi.nlm.nih.gov/26173288/) · [Roediger and Karpicke 2006](https://pubmed.ncbi.nlm.nih.gov/16507066/) · [Urry et al. 2021](https://pubmed.ncbi.nlm.nih.gov/33539228/) · [Zhu, Yang and Hsee 2018](https://doi.org/10.1093/jcr/ucy008)

Agents and safety: [the lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) (Willison) · [OWASP LLM01 prompt injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · [Claude Code permissions](https://code.claude.com/docs/en/permissions), [sandboxing](https://code.claude.com/docs/en/sandboxing), [memory files](https://code.claude.com/docs/en/memory), [data usage](https://code.claude.com/docs/en/data-usage) · [Antigravity permissions](https://antigravity.google/docs/permissions), [terms](https://antigravity.google/terms) · [Antigravity exfiltration case](https://simonwillison.net/2025/Nov/25/google-antigravity-exfiltrates-data/) · [Karpathy's LLM wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) and [what broke at scale](https://mpt.solutions/karpathys-llm-wiki-works-heres-what-broke-when-i-ran-it-at-real-scale/)

Obsidian and Ollama: [Obsidian CLI](https://obsidian.md/help/cli) · [obsidian-skills](https://github.com/obsidianmd/obsidian-skills) · [properties](https://obsidian.md/help/properties) · [plugin security](https://obsidian.md/help/plugin-security) · [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs) · [Ollama FAQ](https://docs.ollama.com/faq) · [Vectara hallucination leaderboard](https://raw.githubusercontent.com/vectara/hallucination-leaderboard/main/README.md) · [Anthropic on contextual retrieval](https://www.anthropic.com/news/contextual-retrieval)

Work and private: [one vault or several](https://forum.obsidian.md/t/one-vault-vs-multiple-vaults/1445) · [Mintz on employee knowledge](https://www.mintz.com/insights-center/viewpoints/2016-02-08-do-you-really-own-your-employees-knowledge)
