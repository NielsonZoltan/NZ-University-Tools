# NZ University Tools

This repo owns the shared Anki builder and sync, vault checker, and new-course scaffold. See [CLAUDE.md](CLAUDE.md) for the repo conventions and [README.md](README.md) for the tool entry points. Course content and course-specific generators live in their respective course repos.

## Working on Anki

- Run tools from the target course root so they load its `course.toml`. When testing an unpublished Tools change, invoke the script from this Tools checkout while keeping the course as the working directory.
- Keep `guid` values stable. A dry run must leave both the card sources and the live collection unchanged. Use `python tools/nzu/anki/sync_anki.py --dry-run --suspend-reference` with Anki closed, or use a disposable collection for isolated testing.
- Verify that a sync preserves existing note IDs, review history, and studied schedules. Check the course deck boundary, including note matching and any deletion or deck movement. Test rapid successive runs when changing backups.
- Run a live sync only when the user asks. Keep collections, media, backups, and personal progress outside all repositories.

## Publishing shared changes

- Change the source templates here. Regenerate `NZ-University-Course-Template` after changing the scaffold and refresh copies of the teacher skill when that skill changes.
- After a Tools change lands, update each course's `tools/nzu` pin in its own commit and rerun the checks from that course. A topic-branch push alone does not update any course pin.
