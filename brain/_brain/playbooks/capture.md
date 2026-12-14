# Capture

Input: a thought, link, quote or task from the user.

1. If the text holds a password, token or recovery code, do not capture it (hard rule 9): say so and suggest a password manager. If it is sensitive (health, money, family, other people's confidences), do not capture it either: the inbox is committed to the vault's git history within minutes, kept in every backup, and open to the cloud agents. Tell the user to create the note in `99-Private/` themselves.
2. If it is only a task with a date, add `- [ ] <task> 📅 <date>` to the note it belongs to (a project in `02-Projects/`), or else to today's daily note (`./brain daily` creates it), and stop there. One copy only: a task written twice shows twice in `./brain tasks`.
3. Otherwise run `./brain capture "<text>"` (add `-t "<title>"` if the title is obvious). Keep the user's exact words.
4. Reply with the path of the new note or the note the task went into. Do not file or rewrite the capture now; triage does that.
