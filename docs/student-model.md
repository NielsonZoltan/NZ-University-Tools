# How someone takes a course

Decided 2026-12-21, from the options in the 2026-12-17 draft (pull request #5).

- **The teacher is an AI skill**, `nzu-teacher`, in each course's `.claude/skills/`. Source: `templates/teacher/SKILL.md`.
- **Test out first.** Pass a level's test and skip that level, so someone experienced moves ahead and a new engineer
  starts lower, in the same course.
- **Personal notes live in `my-notes/`**, never in course files, so updates don't conflict.
- **Record little:** tests passed and open gaps, in one private file for all courses, `~/NZ-University/Progress.md`.
  It's outside every repo, so a public fork can't publish it and a pass in one course counts in the others.
- **Courses stay general.** A team's own examples live in a private folder that the learner's `Progress.md` can point to.
- **Look-ups are allowed.** Tests check reasoning, not remembered register bits or limits.

Left out of the draft on purpose:
- An `![[...]]` embed in every concept note. It would show an empty embed in about 1,500 notes for people who write few
  notes, and it doesn't render on GitHub. The old *My notes* headings stay for now and can go at any time while nobody
  has written under them.
- A `progress:` field and quiz log per concept. That's upkeep nobody asked for.
