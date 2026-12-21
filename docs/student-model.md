# How someone takes a course

Decided 2026-12-21, from the options in the 2026-12-17 draft (pull request #5).

- **The teacher is an AI skill**, `nzu-teacher`, in each course's `.claude/skills/`. Source: `templates/teacher/SKILL.md`.
- **Test out first.** Pass a level's test and skip that level, so someone experienced moves ahead and a new engineer
  starts lower, in the same course.
- **Personal files live in `my-notes/`**, never in course files, so updates don't conflict.
- **Record little:** tests passed and open gaps, in one `Progress.md`.
- **Look-ups are allowed.** Tests check reasoning, not remembered register bits or limits.

Left out of the draft on purpose:
- An `![[...]]` embed in every concept note. It would show an empty embed in about 1,500 notes for people who write few
  notes, and it doesn't render on GitHub. The old *My notes* headings stay for now and can go at any time while nobody
  has written under them.
- A `progress:` field and quiz log per concept. That's upkeep nobody asked for.

Not settled: whether personal progress lives in public forks or somewhere private.
