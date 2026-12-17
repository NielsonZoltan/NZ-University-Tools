"""Find the course a tool is working on and read its course.toml.

A course is a repo with a `course.toml` at its root:

    name = "NZ Motor Control"        # shown in READMEs; also the Anki root deck unless deck_root is set
    deck_root = "NZ Motor Control"   # optional: root Anki deck for this course's cards
    flashcards = "flashcards"        # optional: folder of *.toml card files (default: flashcards)
    legacy_tags = ["week1"]          # optional: old tags the Anki sync may strip from cards

The course is found by walking up from the current directory, then from this file's location
(the tools are normally a submodule at <course>/tools/nzu).
"""

from __future__ import annotations

import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
CONFIG = "course.toml"

# Optional personal-notes folder (new_course.py --my-notes; proposal in docs/student-model-options.md).
# A student's notes on concept "X" live in my-notes/X (my notes).md and are embedded into the concept note,
# so pulling course updates never touches a file the student wrote. The suffix keeps the file name different
# from the concept's: Obsidian resolves [[X]] by file name, and two files named X.md would be ambiguous.
MY_NOTES = "my-notes"
MY_NOTES_SUFFIX = " (my notes)"


def my_notes_link(title: str) -> str:
    """The wikilink target of a concept's personal note, e.g. 'my-notes/Bitwise AND (my notes)'."""
    return f"{MY_NOTES}/{title}{MY_NOTES_SUFFIX}"


@dataclass
class Course:
    root: Path
    name: str
    deck_root: str
    flashcards: Path
    legacy_tags: set[str] = field(default_factory=set)


def find_root(start: Path | None = None) -> Path | None:
    for base in [start or Path.cwd(), TOOLS]:
        for d in [base.resolve(), *base.resolve().parents]:
            if (d / CONFIG).is_file():
                return d
    return None


def load(start: Path | None = None) -> Course:
    root = find_root(start)
    if root is None:
        sys.exit(f"No {CONFIG} found above {Path.cwd()} or {TOOLS}. Run from inside a course repo, "
                 "or pass the card folder and --name explicitly.")
    data = tomllib.loads((root / CONFIG).read_text(encoding="utf-8"))
    if "name" not in data:
        sys.exit(f"{root / CONFIG}: needs name = \"...\"")
    return Course(
        root=root,
        name=data["name"],
        deck_root=data.get("deck_root", data["name"]),
        flashcards=root / data.get("flashcards", "flashcards"),
        legacy_tags=set(data.get("legacy_tags", [])),
    )
