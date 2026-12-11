# Agent rules for this repo

## What this is
- Shared tooling for the NZ University courses (Embedded C, Motor Control, Hardware): Anki sync, new-course scaffold, vault check, concept-note template. Each course includes it as a submodule at `tools/nzu`. Details: README.md.
- Owner who approves changes: <!-- TODO -->
- CUI: <!-- TODO owner: none, or what must not leave the repo --> Public repo (MIT).

## Where things are
- `anki/`: `sync_anki.py`, `build_deck.py` (see anki/README.md). `vault_check.py`, `new_course.py`, `course.py` (reads a course's `course.toml`).
- `templates/`: concept-note template, licences and shared `.obsidian/` settings copied into new courses.
- `LEARNINGS.md`: lessons and decisions; add one, dated, whenever something surprises you.
- Generated, never edit by hand: the NZ-University-Course-Template repo (from `python new_course.py ../NZ-University-Course-Template "NZ Course Template"`).

## How to build, run and check
- Run tools from a course root, e.g. `python tools/nzu/vault_check.py`, `python tools/nzu/anki/sync_anki.py --dry-run`.
- Anki deps: `pip install -r anki/requirements.txt` (plus the `anki` package matching the Anki app version).
- Check after every change: <!-- TODO owner: no tests in the repo; confirm the check (e.g. vault_check + sync --dry-run in each course) -->

## Rules
- Commit before every editing batch.
- Keep tools course-agnostic: read names and paths from `course.toml`; never hard-code a course.
- Anything that deletes or rewrites must be scoped to the course it runs for (see LEARNINGS.md: Anki root deck).
- Never put personal data (Anki collections, backups) in this repo or a course repo.
- New tool: own folder with a README, a row in the README table. After merging, bump the submodule in each course.
- Say what's verified and what isn't.
