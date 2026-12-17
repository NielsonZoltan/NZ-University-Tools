"""Create a new NZ University course: an Obsidian vault with concepts, labs and flashcards.

Usage:
    python new_course.py ../NZ-University-Antennas-Course "NZ Antennas"
    python new_course.py PATH "NAME" --map "Antennas - Map" --no-git
    python new_course.py PATH "NAME" --my-notes      # prototype: students' notes in my-notes/

Creates the folder (it must not exist or must be empty), writes the standard layout, and, unless
--no-git, runs `git init` and adds these tools as a submodule at tools/nzu. Then create the GitHub
repo and push (see README.md).

--my-notes (prototype, off by default; see docs/student-model-options.md): adds a my-notes/ folder for
students' own notes and progress, embeds my-notes/<Concept> (my notes) into each concept note's
"My notes" section, and adds an AI-teacher skill at .claude/skills/nzu-teacher/.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

from course import MY_NOTES, my_notes_link

TOOLS = Path(__file__).resolve().parent
TOOLS_URL = "https://github.com/NielsonZoltan/NZ-University-Tools.git"


MIT = """MIT License

Copyright (c) {year} Nielson Zoltan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


def md_path(note: str) -> str:
    """A note name as a GitHub markdown link target (spaces encoded)."""
    return note.replace(" ", "%20")


def concept_template_my_notes() -> str:
    """The concept-note template with its "My notes" section embedding the student's own note."""
    text = (TOOLS / "templates" / "Concept.md").read_text(encoding="utf-8")
    old = "## My notes\n\n"
    if old not in text:
        sys.exit("templates/Concept.md has no empty '## My notes' section to embed into")
    # Obsidian's Templates plugin fills {{title}} with the new note's name
    return text.replace(old, f"## My notes\n![[{my_notes_link('{{title}}')}]]\n", 1)


MY_NOTES_README = f"""
## Your notes and progress
Your own notes go in [`{MY_NOTES}/`]({MY_NOTES}/), never in the course files, so pulling course updates
never conflicts with what you wrote. Each concept note shows your note on it (`{MY_NOTES}/<Concept> (my notes).md`)
in its *My notes* section. Details: [{MY_NOTES}/README.md]({MY_NOTES}/README.md).

To keep them on GitHub and still get course updates:
1. Fork this repo and clone your fork with `--recurse-submodules`. (A fork of a public repo is public. For private
   notes, make a private copy with GitHub's *Import repository* instead, and add this repo as `upstream` the same way.)
2. Once: `git remote add upstream https://github.com/NielsonZoltan/{{repo}}.git`
3. Commit and push your `{MY_NOTES}/` as you go.
4. To get course updates: `git fetch upstream`, `git merge upstream/main`, then `git submodule update --init`
   (or GitHub's *Sync fork* button, then `git pull`).

**AI teacher:** open the course in [Claude Code](https://claude.com/claude-code) and ask it to teach or quiz you.
The `nzu-teacher` skill (`.claude/skills/nzu-teacher/`) uses each note's Check yourself questions and `status:`,
the Done when lists and your `{MY_NOTES}/`, and only ever writes in `{MY_NOTES}/`.
"""


def files(name: str, map_note: str, repo: str, my_notes: bool = False) -> dict[str, str]:
    notes_section = MY_NOTES_README.replace("{repo}", repo) if my_notes else ""
    out = {
        "course.toml": f'''name = "{name}"
# deck_root = "{name}"        # Anki root deck (defaults to name)
# flashcards = "flashcards"   # folder of *.toml card files
''',
        "README.md": f'''# {name}

> Part of **[NZ University](https://github.com/NielsonZoltan)**, open courses in firmware and hardware engineering from
> Nielson Zoltan: [Embedded C](https://github.com/NielsonZoltan/NZ-University-Embedded-C-Course) ·
> [Motor Control](https://github.com/NielsonZoltan/NZ-University-Motor-Control-Course) ·
> [Hardware](https://github.com/NielsonZoltan/NZ-University-Hardware-Course).
> Questions and ideas go in [Discussions](../../discussions).

An NZ University course. Two halves that link to each other, plus flashcards:

- **Concepts** (`concepts/`): one note per idea, linked like a wiki, with "Check yourself" questions and a
  "My notes" section for your own words{" (kept in `" + MY_NOTES + "/`)" if my_notes else ""}. Start at [{map_note}]({md_path(map_note)}.md).
- **Labs** ([`labs/`](labs/)): hands-on tasks.
- **Flashcards** (`flashcards/`): Anki cards for what's worth memorising. See [flashcards/README.md](flashcards/README.md).
- **Skills checklist** ([SKILLS_CHECKLIST.md](SKILLS_CHECKLIST.md)): levels with a test each, to see where you are.
- **Interactive pages**: sliders and simulations for ideas that are easier to see than read, listed in
  [Interactive Pages](Interactive%20Pages.md).

## Getting started
1. Clone it with its tools submodule:
   `git clone --recurse-submodules https://github.com/NielsonZoltan/{repo}.git`
   (to keep your own notes and progress on GitHub, fork it first and clone your fork).
2. Open the folder in [Obsidian](https://obsidian.md) (free) with *Open folder as vault*, and start at the
   {map_note} note. `[[Links]]` jump between notes; a grey link is a note not written yet. It's all plain markdown,
   so GitHub and any editor can read it too.
3. Optional: load the flashcards into Anki (see [flashcards/README.md](flashcards/README.md)).
{notes_section}
## Writing notes
- New concept: copy `_templates/Concept.md` (Obsidian: *Insert template*) into `concepts/`.
- Cite sources by document number and section.
- `status:` in the frontmatter: `stub`, `seed` (written, not reviewed), `solid` (reviewed by a person).

## Tools
Shared NZ University tools are a git submodule at `tools/nzu`
([NZ-University-Tools](https://github.com/NielsonZoltan/NZ-University-Tools)). After a plain clone:
`git submodule update --init`.

## License
- **Code** (C sources, scripts, and everything under `tools/`) is under the [MIT License](LICENSE).
- **Notes and course material** (concept notes, labs, flashcards, READMEs and other text) are under
  [CC BY 4.0](LICENSE-docs). You may share and adapt them, including commercially, if you credit
  NZ University (Nielson Zoltan) and link back to this repository.
- `tools/nzu` is a separate repository ([NZ-University-Tools](https://github.com/NielsonZoltan/NZ-University-Tools)) under its own MIT License.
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
        "LICENSE": MIT.format(year=date.today().year),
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
    if my_notes:
        tpl = TOOLS / "templates"
        out[f"{MY_NOTES}/README.md"] = (tpl / "my-notes" / "README.md").read_text(encoding="utf-8")
        out["_templates/My notes.md"] = (tpl / "my-notes" / "My notes.md").read_text(encoding="utf-8")
        out[".claude/skills/nzu-teacher/SKILL.md"] = (tpl / "teacher" / "SKILL.md").read_text(encoding="utf-8")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path)
    ap.add_argument("name", help='course name, e.g. "NZ Antennas" (also the Anki root deck)')
    ap.add_argument("--map", help='name of the entry note (default: "<name without NZ> - Map")')
    ap.add_argument("--no-git", action="store_true", help="don't git init or add the tools submodule")
    ap.add_argument("--my-notes", action="store_true",
                    help=f"prototype: students' notes in {MY_NOTES}/, embedded into concept notes, plus an AI-teacher skill")
    a = ap.parse_args()

    dest = a.path.resolve()
    if dest.exists() and any(dest.iterdir()):
        sys.exit(f"{dest} exists and isn't empty")
    map_note = a.map or f"{a.name.removeprefix('NZ ').strip()} - Map"

    for rel, text in files(a.name, map_note, dest.name, a.my_notes).items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    (dest / "_templates").mkdir(exist_ok=True)
    if a.my_notes:
        (dest / "_templates" / "Concept.md").write_text(concept_template_my_notes(), encoding="utf-8")
    else:
        shutil.copy2(TOOLS / "templates" / "Concept.md", dest / "_templates" / "Concept.md")
    # notes and course text are CC BY 4.0 (the official legal text); code is MIT (LICENSE, written above)
    shutil.copy2(TOOLS / "templates" / "licenses" / "LICENSE-docs", dest / "LICENSE-docs")
    # shared Obsidian settings (new notes go to concepts/, templates from _templates/), same as the existing courses
    shutil.copytree(TOOLS / "templates" / "obsidian", dest / ".obsidian")
    print(f"created {dest}")

    if not a.no_git:
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=dest, check=True)
        subprocess.run(["git", "submodule", "add", TOOLS_URL, "tools/nzu"], cwd=dest, check=True)
        print("git repo initialised with the tools submodule at tools/nzu")
    print("next: create the GitHub repo (gh repo create NielsonZoltan/<name> --public --source . --push)")


if __name__ == "__main__":
    main()
