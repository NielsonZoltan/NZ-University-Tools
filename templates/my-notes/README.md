# my-notes

Your own notes and progress. Nothing from the course is ever written here, so pulling course updates into
your fork never conflicts with what you wrote. (This README is the one exception: please leave it as is.)

- **Notes on a concept**: `my-notes/<Concept> (my notes).md`. Every concept note embeds it in its
  *My notes* section, so in Obsidian it shows inside the concept note. To start one, create the file here
  and use *Insert template* → `My notes`. On GitHub, open the file here (GitHub doesn't show embeds).
- **progress:** in a note's frontmatter: `learning`, `shaky`, or `can-explain` (you answered every
  Check yourself question without notes).
- **Progress**: `my-notes/Progress.md`, your goal, level, and which **Done when** items and checklist tests
  you've passed. Tick them here, not in the course files.
- **About you** (optional): `my-notes/About me.md`, what you already know and what you want, for the AI teacher.

Keep the `(my notes)` suffix: it stops Obsidian confusing your file with the concept note of the same name.
If a concept is renamed upstream, `python tools/nzu/vault_check.py` lists your notes that no longer match a
concept, so you can rename yours to follow.
