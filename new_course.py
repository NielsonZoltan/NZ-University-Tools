"""Create a new NZ University course: an Obsidian vault with concepts, labs and flashcards.

Usage:
    python new_course.py ../NZ-University-Antennas-Course "NZ Antennas"
    python new_course.py PATH "NAME" --map "Antennas - Map" --no-git

Creates the folder (it must not exist or must be empty), writes the standard layout, and, unless
--no-git, runs `git init` and adds these tools as a submodule at tools/nzu. Then create the GitHub
repo and push (see README.md).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
TOOLS_URL = "https://github.com/NielsonZoltan/NZ-University-Tools.git"


def files(name: str, map_note: str) -> dict[str, str]:
    return {
        "course.toml": f'''name = "{name}"
# deck_root = "{name}"        # Anki root deck (defaults to name)
# flashcards = "flashcards"   # folder of *.toml card files
''',
        "README.md": f'''# {name}

An NZ University course. Two halves that link to each other, plus flashcards:

- **Concepts** (`concepts/`): one note per idea, linked like a wiki, with "Check yourself" questions and a
  "My notes" section for your own words. Start at [[{map_note}]].
- **Labs** (`labs/`): hands-on tasks.
- **Flashcards** (`flashcards/`): Anki cards for what's worth memorising. See [flashcards/README.md](flashcards/README.md).
- **Skills checklist** ([SKILLS_CHECKLIST.md](SKILLS_CHECKLIST.md)): levels with a test each, to see where you are.
- **Interactive pages**: sliders and simulations for ideas that are easier to see than read, listed in
  [[Interactive Pages]].

## Reading it
The whole repo is an **Obsidian vault**: in Obsidian, *Open folder as vault* on this folder.

## Writing notes
- New concept: copy `_templates/Concept.md` (Obsidian: *Insert template*) into `concepts/`.
- Cite sources by document number and section.
- `status:` in the frontmatter: `stub`, `seed` (written, not reviewed), `solid` (reviewed by a person).

## Tools
Shared NZ University tools are a git submodule at `tools/nzu`
([NZ-University-Tools](https://github.com/NielsonZoltan/NZ-University-Tools)). After cloning:
`git submodule update --init`.
''',
        f"{map_note}.md": f'''---
tags: [map]
---
# {map_note}

The path through the material, in learning order. Greyed links are topics not written yet.

## 1. First topic
-

See also: [[Sources and Reading]], [[Interactive Pages]], [SKILLS_CHECKLIST](SKILLS_CHECKLIST.md).
''',
        "Interactive Pages.md": '''---
tags: [index]
---
# Interactive Pages

Pages with sliders or simulations, hosted as Claude artifacts. They're private to the owner until shared: use the page's
**Share** menu to give the team access.

| Page | Shows | Notes it supports |
|---|---|---|
''',
        "SKILLS_CHECKLIST.md": f'''# Skills Checklist: {name}

Use this to find out where you are, and to see what "done" looks like. Tick a box only when you can do it
**without AI or looking it up**: you can't review work you couldn't have done yourself.

Each level has a **test**. Pass the test and you're at that level.

---

## Level 1: <name the level>

- [ ] <a skill, stated so someone else could check it>

**Test:** <a task with a clear pass / fail>
''',
        "Sources and Reading.md": '''---
tags: [index, sources]
---
# Sources and Reading

| Source | What it gives | Notes |
|---|---|---|
''',
        "concepts/.gitkeep": "",
        "labs/README.md": "# Labs\n\nHands-on tasks, in learning order.\n",
        "flashcards/README.md": f'''# Flashcards

Anki cards for the things worth memorising. Sync them into Anki (close Anki first):

```sh
python tools/nzu/anki/sync_anki.py --dry-run
python tools/nzu/anki/sync_anki.py
```

Cards go under the **{name}** deck. The file format and priority tags (`p1` know cold, `p2` understand,
`p3` reference) are in `tools/nzu/anki/README.md`. Number folders and files by learning order.
''',
        ".gitignore": '''# Obsidian
.obsidian/workspace*.json
.obsidian/cache
.trash/

# Anki .apkg builds
anki-out/

# Python
__pycache__/
''',
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path)
    ap.add_argument("name", help='course name, e.g. "NZ Antennas" (also the Anki root deck)')
    ap.add_argument("--map", help='name of the entry note (default: "<name without NZ> - Map")')
    ap.add_argument("--no-git", action="store_true", help="don't git init or add the tools submodule")
    a = ap.parse_args()

    dest = a.path.resolve()
    if dest.exists() and any(dest.iterdir()):
        sys.exit(f"{dest} exists and isn't empty")
    map_note = a.map or f"{a.name.removeprefix('NZ ').strip()} - Map"

    for rel, text in files(a.name, map_note).items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    (dest / "_templates").mkdir(exist_ok=True)
    shutil.copy2(TOOLS / "templates" / "Concept.md", dest / "_templates" / "Concept.md")
    # shared Obsidian settings (new notes go to concepts/, templates from _templates/), same as the existing courses
    shutil.copytree(TOOLS / "templates" / "obsidian", dest / ".obsidian")
    print(f"created {dest}")

    if not a.no_git:
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=dest, check=True)
        subprocess.run(["git", "submodule", "add", TOOLS_URL, "tools/nzu"], cwd=dest, check=True)
        print("git repo initialised with the tools submodule at tools/nzu")
    print("next: create the GitHub repo (gh repo create NielsonZoltan/<name> --private --source . --push)")


if __name__ == "__main__":
    main()
