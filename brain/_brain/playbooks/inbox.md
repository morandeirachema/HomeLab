# Inbox (file what Qwen triaged)

0. Run `./brain pause`, so the background loop does not commit a half-filed inbox.
1. Run `./brain inbox` so every inbox note has `suggested_folder`, `tags`, `summary` and `related` in its frontmatter.
2. For each note in `00-Inbox/`, read it and decide:
   - Is the suggestion right? Fix `type`, `tags` and folder if not. Choose the folder by when the user will use the note: now, for work that ends → `02-Projects/`; an ongoing responsibility → `03-Areas/`; some day, with no date in mind → `04-Resources/`; their own idea → `05-Notes/`. A topic in general is a resource; concrete work on it is a project, and the project note links to the resource.
   - If nothing suggests the user will ever use it, do not file it: ask whether it goes to `06-Archive/`.
   - Give it a real title (the file name) and tidy the text; keep the original under `## Raw`.
   - Turn `related` into `[[links]]` in the body where they make sense, and add a link back from at least one existing note.
   - If it is only a task, move the task into the right project or today's daily note and archive the capture.
3. Move the note with `./brain mv "00-Inbox/<file>" "<folder>/<Title>.md"` and drop the `suggested_folder`, `triaged` and `title` keys. Keep `summary` (correct it if it is wrong): `./brain eval` searches for filed notes by it. Anything you are unsure about stays in the inbox; say why.
4. Run `./brain doctor`, `./brain index`, `./brain sync` and `./brain resume`. Report what moved where.
