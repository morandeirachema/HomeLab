# Weekly review

0. Run `./brain pause`, so the background loop does not commit the clean-up halfway.
1. Run `./brain weekly` to get Qwen's draft in `01-Daily/Weekly/`.
2. Read the week's daily notes and the notes changed this week. **My review** is the user's to write: ask them these four questions one at a time, and record their answers in their words. Offer what you found only after they have answered, as things they may have missed:
   - **Done**: what actually finished.
   - **Learned**: ideas worth an evergreen note; create those in `05-Notes/` and link them.
   - **Stuck**: projects with no movement; propose the next action or archiving.
   - **Next week**: at most five priorities.
3. Empty the inbox with steps 1 to 3 of the inbox playbook. Skip its step 4: the pause stays on until step 7 here.
4. Move finished projects to `06-Archive/` with `./brain mv`.
5. Run `./brain doctor`. Fix broken links and duplicate names; for each orphan either link it from a related note or ask whether to archive it; for each active project with no next action ask the user for one, or whether it is waiting or finished; list overdue tasks and any backup problem in the review.
6. Check the content, which `doctor` cannot. Read the notes in `04-Resources/` and `05-Notes/` changed this week, and the older notes `./brain search` finds on the same topics. Report, without editing anything yet:
   - notes that contradict each other;
   - claims that a newer note or source has superseded;
   - a concept mentioned in three or more notes that has no note of its own.
   For each, propose the fix (update the older note, link the two and say why, or write a new evergreen note) and make it only after the user says yes.
7. Run `./brain index`, `./brain sync` and `./brain resume`.
