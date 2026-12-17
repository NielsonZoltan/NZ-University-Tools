# Student model: where "My notes" live, forks, and the AI teacher

Proposal for the decision *nzu-design-student-model* (owner: Landon). Written 2026-12-17. Nothing here is merged
or rolled out: the prototype is behind `new_course.py --my-notes`, off by default.

**The model being decided:** the teacher is an AI (Claude Code in the student's clone); the student is anyone using a
course. Students fork a course, so their notes and progress are backed up on GitHub, and they pull course updates
from upstream. The open question is where their own notes go, so that pulling updates never fights with them.

## Recommendation

**Use a `my-notes/` folder, embedded into each concept note (option B), with the `nzu-teacher` skill, and roll it
out before we tell people to fork.**

1. **Updates can never conflict with a student's notes.** Upstream owns the course files, the student owns
   `my-notes/`, and no file is written by both. With notes inside concept notes (option A), most upstream edits
   still merge cleanly (tested below), but the ones that don't are edits we will make: touching the *My notes*
   section, deleting or merging a note, and, above all, switching to B later, which conflicts in every note a
   student has written in. That's why it's cheaper to decide now.
2. **Progress gets a home.** A personal note has its own `progress:` field, and `my-notes/Progress.md` holds the
   ticked **Done when** items and checklist tests. Under A, students tick boxes in upstream files
   (`SKILLS_CHECKLIST.md`, module READMEs), which is more conflict surface, and the course's `status:` field
   (stub/seed/solid, about the note) can't double as the student's progress.
3. **The AI teacher gets a simple, checkable rule:** write only in `my-notes/`.
4. **Backup and export are one folder.** Everything a student wrote is in `my-notes/`.

What B costs: GitHub doesn't render `![[embeds]]` (the student opens the file in `my-notes/` instead); one more
file per concept a student writes about; if upstream renames a concept, the student's note is detached (it doesn't
follow the rename; `vault_check.py` lists these so they can rename theirs); and existing courses need the embed
line added to every concept note once (mechanical; see "What changes").

## A vs B at a glance

| | **A: notes inside each concept note** | **B: `my-notes/` folder, embedded** |
|---|---|---|
| Where the student writes | Under `## My notes` in `concepts/X.md` | `my-notes/X (my notes).md`; shown under `## My notes` via `![[my-notes/X (my notes)]]` |
| Pulling course updates | Usually clean; conflicts when upstream touches *My notes*, deletes or merges a note, or migrates to B | Never conflicts on the student's notes (different files) |
| Upstream renames a concept | Notes follow the rename (git rename detection) | Note is detached; `vault_check.py` lists it |
| Reading on GitHub | Shows inline | Embed shows as text; read the file in `my-notes/` |
| Reading in Obsidian | Inline | Inline (embed) |
| Student progress | Ticks in upstream files; no per-note field | `progress:` per note + `my-notes/Progress.md` |
| Generated notes (Embedded C `gen:` hash) | A student edit is fine in their fork; upstream regeneration merges as above | Unaffected |
| Changing our mind later | A→B conflicts for every student who wrote notes | B→A: upstream drops the embed lines; students' files stay put, no conflict |

### Merge test (git 2.43, three-way merge, one concept note)

Student commit writes two lines under `## My notes`; an upstream commit changes the same note:

| Upstream change | Option A | Option B |
|---|---|---|
| Fill *Check yourself* | clean | clean |
| `status: stub` → `seed` | clean | clean |
| Fill *Sources* | clean | clean |
| Add a section before or after *My notes* | clean | clean |
| Move the note into a numbered folder and edit it | clean | clean |
| Rename the note | clean (notes follow) | clean (note detached) |
| Generator rewrites the tail (changes a blank line in *My notes*) | **conflict** | clean |
| Add the `![[my-notes/...]]` embed line (the A→B migration) | **conflict** | n/a |
| Delete the note (merged into another) | **conflict** (modify/delete) | clean (note kept, detached) |

## How a student works (fork + upstream sync)

Same steps for A and B; only step 5 differs.

1. Fork the course on GitHub. (A fork of a public repo is public. For private notes, use GitHub's
   *Import repository* to make a private copy instead.)
2. `git clone --recurse-submodules <their fork>`, open it in Obsidian, start at the Map.
3. Once: `git remote add upstream https://github.com/NielsonZoltan/<course>.git`
4. Write notes (A: under *My notes* in the concept note; B: in `my-notes/`), commit, push.
5. Get updates: `git fetch upstream`, `git merge upstream/main`, `git submodule update --init` (or *Sync fork* on
   GitHub, then `git pull`). Under B this never stops on a conflict unless the student edited a course file.
   Under A, when it does, the student opens each conflicted note, keeps both sides, `git add`, `git commit`:
   fine for engineers, a real hurdle for a first-time git user.
6. Under B, run `python tools/nzu/vault_check.py` after an update to see detached personal notes.

## The AI teacher

**A skill, not the root CLAUDE.md.** The Embedded C course's `CLAUDE.md` is for agents *editing* the course
(generator rules, `status:` rules, commit before each batch). Teaching is a different role, so the teacher is a
project skill, `.claude/skills/nzu-teacher/SKILL.md`, which Claude Code loads in the student's clone and uses when
they ask to learn or be quizzed. Each course's `CLAUDE.md` gets one pointer line ("if the user is a student
learning, use the nzu-teacher skill"). The source is `templates/teacher/SKILL.md` in this repo.

What it uses:
- **Map** for learning order, skipping concepts the student already has at `progress: can-explain`.
- **`status:`** as trust: `stub` = say there's nothing written and teach only from its Sources, flagged;
  `seed` = teach, mention it's unreviewed; `solid` = teach from it.
- **Check yourself**: the student explains first, then the teacher asks the questions one at a time and waits for
  each answer. Where the list is empty (1,465 of Embedded C's 1,524 concept notes today), it writes two or three of
  its own and says so.
- **Done when**: once a module's concepts are `can-explain`, it runs the list as an exam (no notes, no AI) and
  ticks passed items in `my-notes/Progress.md`, never in the module README.
- **my-notes/**: reads `Progress.md` and optional `About me.md`; logs each quiz under *Check yourself log* and sets
  `progress:`. It never writes under *In my words* (that's the student's), never does an exercise or lab for them,
  and never edits a course file (it points them to Discussions for course mistakes).

Personal preferences for the teacher go in `my-notes/About me.md` (backed up with the fork) rather than
`CLAUDE.local.md` (gitignored, so lost with the clone). The skill works under A too, but it would have to write
into course files, which is the conflict B avoids.

## What changes

| | Option A | Option B |
|---|---|---|
| `new_course.py` | README fork steps only | Prototype on this branch (`--my-notes`); make it the default once decided |
| `vault_check.py` | Nothing | Prototype on this branch: skips `my-notes/` and `.claude/`, doesn't count embeds as missing notes, lists detached personal notes. Without it, an embed in every concept note shows up as a missing note |
| Course-Template repo | Regenerate (README) | Regenerate with the new default |
| Existing courses | README fork steps; tell authors never to write in *My notes*; teacher skill writes into concept notes | Add the embed line to every concept note once (Embedded C: change `STD_SECTIONS_TAIL` in `tools/vault/vaultlib.py` so the 1,465 untouched generated notes regenerate, plus a one-off script for the 59 hand-edited ones; none has text under *My notes* today). Add `my-notes/README.md`, `_templates/My notes.md`, the skill, the README section and the `CLAUDE.md` pointer; reword "tick a box" in `SKILLS_CHECKLIST.md` and **Done when** to "tick it in `my-notes/Progress.md`". Bump `tools/nzu` |

## The prototype (this branch)

`python new_course.py PATH "NAME" --my-notes` adds, on top of the normal scaffold:
- `my-notes/README.md` (the only upstream file in that folder),
- `_templates/Concept.md` whose *My notes* section is `![[my-notes/{{title}} (my notes)]]`,
- `_templates/My notes.md` (frontmatter `progress:`, *In my words*, *Questions I still have*, *Check yourself log*),
- `.claude/skills/nzu-teacher/SKILL.md`,
- a "Your notes and progress" section in the README (fork, upstream, sync, teacher).

The ` (my notes)` suffix matters: Obsidian resolves `[[X]]` by file name, so `my-notes/X.md` next to
`concepts/X.md` would make course links ambiguous. Without the flag, the output is byte-for-byte the same as `main`.

## Open questions for Landon

1. Option B? If so, make `--my-notes` the default and regenerate the Course-Template, or keep it opt-in for a while?
2. Names: `my-notes/` and the ` (my notes)` file suffix, or something else?
3. Private notes: recommend *Import repository* (private, no fork link) in the README, or keep public forks as the default?
4. Teacher skill updates: each course has a copy (prototype). Fine, or should `tools/nzu` sync it on submodule bump?
5. Move all ticking (Skills checklist, Done when) to `my-notes/Progress.md`? The prototype's skill assumes yes.
6. Embedded C migration: OK to add the embed line to all concept notes in one commit before announcing forks?
   Do Motor Control or Hardware already have student forks? (Not checked.)
7. Should the teacher commit and push `my-notes/` itself, or only offer (prototype: offers, and warns once that a
   fork is public)?
8. Not verified here: how Obsidian shows an embed whose file doesn't exist yet, and whether clicking it creates the
   file in `my-notes/`. Worth five minutes in Obsidian before deciding.
