# Anki deck tools

Turns a course's `flashcards/*.toml` files (including subfolders) into Anki cards. Each file
becomes a sub-deck under the course's root deck (its `course.toml` `deck_root`, which defaults to
its `name`), e.g. **NZ Embedded C** or **NZ Motor Control**. Files are read in path order, and new
cards are taught in that same order, so folders and files are numbered by learning dependency.

The tools find the course from its `course.toml`, searching up from the current folder. Run them
from anywhere inside the course repo. Each course has its own root deck, and a sync only ever
touches cards under that root, so courses never interfere.

There are two ways to get the cards into Anki:

| | `sync_anki.py` (recommended) | `build_deck.py --import` |
|---|---|---|
| How | Writes straight into your Anki collection | Builds an `.apkg` file and opens it in Anki |
| Keeps review progress | Yes | Yes, for cards that stay in the same deck |
| Moves cards when you move them between files | Yes | No: they stay in their old deck |
| Teaches newly added early cards first | Yes: renumbers your unstudied cards into learning order | No: new cards go to the end |
| Needs | Anki closed, plus the `anki` Python package | Just `genanki` |

Use `build_deck.py` to hand someone a one-off `.apkg`. Use `sync_anki.py` for your own collection.

## Setup (once)

1. Install [Anki](https://apps.ankiweb.net/).
2. `pip install -r tools/nzu/anki/requirements.txt`
3. For syncing, also install the `anki` package **matching your Anki app version** (Help → About):
   `pip install anki==26.9.4`

## Everyday use

```sh
# close Anki first
python tools/nzu/anki/sync_anki.py --dry-run   # preview: what would change
python tools/nzu/anki/sync_anki.py             # do it
```

The sync:

- backs up your collection first, to a unique dated folder under `nzu-backups/` in your Anki profile folder
- adds new cards, and updates text, tags and the reverse setting of existing ones (history kept)
- moves cards into the deck their file says
- renumbers only your **unstudied** cards into learning order. Studied cards keep their schedule
- removes decks that a reorganisation left empty
- lists this course's notes that you deleted from the source but that are still in Anki.
  `--delete-removed` deletes a note only when all its cards are under this course's root deck

Add `--suspend-reference` to keep priority 3 (reference) cards out of your reviews: they are suspended, so you
can still search and browse them. Only cards you haven't studied are suspended. If you later raise a card's
priority in the source, the next sync unsuspends it. Without the flag, p3 cards are taught like any other.

If you have more than one Anki profile, add `--profile "Name"`. If you use AnkiWeb, Anki may ask
once for a one-way sync after note types change. Choose **upload** (send this computer's collection).

To restore from a backup, close Anki and move the current `collection.anki2` and any matching SQLite
sidecar files (`-wal`, `-shm`, `-journal`) out of your profile folder. Copy `collection.anki2` and any
sidecars from the chosen `nzu-backups/` dated folder into the profile folder
(`%APPDATA%\Anki2\<profile>\` on Windows). Older backups store the same files directly under
`nzu-backups/` with a shared timestamp prefix. Remove that prefix from the restored filenames.

## Card IDs (`guid`)

The first time a card is built or synced, a line like this is written into its `.toml` file:

```toml
guid = "Pl9uc]!^!@"  # permanent Anki ID: don't edit or copy
```

That ID is how Anki recognises the card, so with it you can **reword the card, move it to another
file, or reorder it**, and its progress stays. Rules:

- Write new cards **without** a `guid` line. One is added for you.
- Never edit a `guid`, and don't copy one when you copy a card. The build stops if two cards share one.
- Sync stops before changing notes or decks if a source GUID matches a note with cards outside
  the course's root deck. Cards in filtered decks count toward their home decks. Check the reported
  source card and the existing note's deck assignments.
- Commit the stamped files, so everyone shares the same IDs.

## Card file format

```toml
deck = "2 C Language::2.2 Operators"  # sub-deck path, :: nests (defaults to the file name)
description = "optional"
tags = ["c", "mod01"]           # tags added to every card in this file
reverse = false               # true also creates a back -> front card for every card
priority = 2                  # default priority tag: 1 know cold, 2 understand, 3 reference

[[card]]
front = "Set bit n of `reg`"
back  = "`reg |= (1U << n);`"
extra = "Optional note, shown under the answer"
tags  = ["bitwise"]           # optional, added to the file tags
reverse = true                # optional, overrides the file setting
priority = 1                  # optional, overrides the file setting (becomes tag p1)

[[card]]
front = "Code block example"
back = '''
```
reg = (reg & ~(0x3U << p)) | ((v & 0x3U) << p);
```
'''
```

Formatting you can use in front, back and extra:

| Syntax | Result |
|--------|--------|
| `` `code` `` | inline code |
| ```` ``` ```` fences | code block |
| `**bold**` | **bold** |
| `![alt](images/x.png)` | an image, path relative to the .toml file |
| line breaks | kept as line breaks |

Raw HTML is escaped, so `<`, `>` and `&` in C code show up as typed.

## Building an .apkg

```sh
python tools/nzu/anki/build_deck.py            # writes <course>/anki-out/<deck>.apkg (gitignored)
python tools/nzu/anki/build_deck.py --import   # build, then open it in Anki to import
python tools/nzu/anki/build_deck.py path/to/cards -n "My Deck"
```

## Sync regression tests

With the Python dependencies from Setup installed, run from the NZ-University-Tools root:

```sh
python -m unittest discover -s anki/tests -v
```

The suite runs the sync CLI entry point with temporary courses and disposable Anki collections.
It checks review preservation, course deck isolation, same-second backups, and cleanup after a
failed dry run. Anki desktop can stay open while the tests run.

The [Anki regressions workflow](../.github/workflows/anki-regressions.yml) runs the same command on
every Tools pull request targeting `main`. The GitHub-hosted runner creates its own temporary
collections from synthetic cards, and the suite rejects attempts to look up a real Anki profile.
