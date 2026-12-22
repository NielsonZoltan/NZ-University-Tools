# Learnings

Lessons from building and using these tools. Add one whenever something surprises you, with the date.

## 2026-12-22: Anki GUIDs span course decks
The sync found notes by GUID across the whole collection, so a copied GUID could overwrite another
course's note and move its cards. Matching now checks the decks of every card on the existing note
before sync edits begin. Deletion uses the same course boundary because it removes every card on a
note, including reversed cards that were moved to another course.

## 2026-12-22: Rapid Anki syncs need separate backups
The backup filename used a timestamp with one-second precision. Back-to-back course syncs could share a
timestamp and overwrite the first backup. Each run now creates its own dated directory under `nzu-backups/`.

## 2026-12-21: Cards and tests drifted towards look-up facts
About a sixth of the active flashcards tested values an engineer would look up (register bits, melting points, codes).
Rule: a card or test earns its place only if knowing it helps someone reason or spot a mistake. The rest is `p3`, and
`sync_anki.py --suspend-reference` keeps p3 out of reviews.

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
