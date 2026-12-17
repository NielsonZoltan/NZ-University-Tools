# Learnings

Lessons from building and using these tools. Add one whenever something surprises you, with the date.

## 2026-12-17: Notes inside a concept note mostly merge cleanly, until they don't
Tested for the student-model proposal (docs/student-model-options.md): a student's lines under `## My notes` and an
upstream edit elsewhere in the same note (Check yourself, status, Sources, a new section, a move or rename) merge
cleanly in git. It conflicts when upstream touches the *My notes* section itself (including adding an embed line
there), rewrites the lines around it, or deletes the note. So moving students' notes out of concept notes later
would conflict for everyone who wrote any: decide before people fork.

Also: Obsidian resolves `[[X]]` by file name, so a personal note must not share a concept's file name
(hence `my-notes/X (my notes).md`).

## 2026-11-20: Anki sync must stay inside its own root deck
The Anki tools started in the Embedded C course with that course's deck name hard-coded. When the
Motor Control course reused them, the sync's "no longer in the source" check looked at every note
of the shared NZ note types in the whole collection. So a motor-control sync listed all 358
Embedded C cards as removed, and `--delete-removed` would have deleted them along with their review
history. Fix: the check now only considers notes with cards in decks under the course's root
(`sync_anki.in_root`).

Rule: anything that deletes or rewrites must be scoped to the course it runs for.

## 2026-11-20: Collection backups live with the collection
Backups used to go in the course repo (`tools/anki/out/backups`, gitignored). With shared tools in
a submodule that would put personal data inside the submodule's working tree. They now go to
`nzu-backups/` next to `collection.anki2` in the Anki profile folder.

## Card IDs depend on the root deck name
A card without a `guid` gets one from `genanki.guid_for(root, front)`. Once stamped, the ID is
permanent, but renaming a course's `deck_root` before its cards are stamped changes the IDs they
would get. Stamp (sync or build once) before renaming.

## MathJax works in cards
Use `\( ... \)` in TOML literal strings (single quotes), e.g. `back = '\(P = I^2R\)'`. The renderer
escapes HTML but leaves backslashes alone, and Anki's MathJax renders it.
