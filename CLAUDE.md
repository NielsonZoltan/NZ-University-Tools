# Agent rules for this repo

## What this is
- Shared tooling for the NZ University courses (Embedded C, Motor Control, Hardware): Anki sync, new-course scaffold, vault check, concept-note template. Each course includes it as a submodule at `tools/nzu`. Details: README.md.
- Owner who approves changes: <!-- TODO -->
- CUI: none. Public repo (MIT).

## Where things are
- `anki/`: `sync_anki.py`, `build_deck.py` (see anki/README.md). `vault_check.py`, `new_course.py`, `course.py` (reads a course's `course.toml`).
- `templates/`: concept-note template, `LICENSE-docs` and shared Obsidian settings (`templates/obsidian/`, copied as `.obsidian/`) for new courses. `templates/my-notes/` and `templates/teacher/` are used only by `new_course.py --my-notes` (prototype).
- `docs/`: design proposals awaiting a decision (e.g. `student-model-options.md`).
- `LEARNINGS.md`: lessons and decisions; add one, dated, whenever something surprises you.
- Generated, never edit by hand: the NZ-University-Course-Template repo (from `python new_course.py ../NZ-University-Course-Template "NZ Course Template"`).

## How to build, run and check
- Run tools from a course root, e.g. `python tools/nzu/vault_check.py`, `python tools/nzu/anki/sync_anki.py --dry-run`.
- Anki deps: `pip install -r anki/requirements.txt` (plus the `anki` package matching the Anki app version).
- Check after every change: from each course, `python tools/nzu/vault_check.py` (report only, never fails) and `sync_anki.py --dry-run` (close Anki first).

## Rules
- Commit before every editing batch.
- Public repo: no internal design data, prices or customer names; cite internal docs by title/ID only.
- Keep tools course-agnostic: read names and paths from `course.toml`; never hard-code a course.
- Anything that deletes or rewrites must be scoped to the course it runs for (see LEARNINGS.md: Anki root deck).
- Never put personal data (Anki collections, backups) in this repo or a course repo.
- New tool: own folder with a README, a row in the README table. After merging, bump the submodule in each course.
- New courses are public repos; after changing the scaffold, regenerate NZ-University-Course-Template.
- Say what's verified and what isn't.
