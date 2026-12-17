# NZ University Tools

> Part of **[NZ University](https://github.com/NielsonZoltan)**, open courses in firmware and hardware engineering from
> Nielson Zoltan: [Embedded C](https://github.com/NielsonZoltan/NZ-University-Embedded-C-Course) ·
> [Motor Control](https://github.com/NielsonZoltan/NZ-University-Motor-Control-Course) ·
> [Hardware](https://github.com/NielsonZoltan/NZ-University-Hardware-Course).
> Questions and ideas go in [Discussions](../../discussions).

Shared tooling for every NZ University course (Embedded C, Motor Control, Hardware, and whatever comes next).
Each course includes this repo as a git submodule at `tools/nzu`, so a fix or new tool here reaches
every course.

| Tool | What it does |
|---|---|
| [anki/](anki/) | Syncs a course's `flashcards/*.toml` into Anki under the course's own root deck, keeping review progress. Or builds an `.apkg` |
| [new_course.py](new_course.py) | Sets up a new course: vault layout, map, templates, flashcards folder, `course.toml`, and this submodule |
| [vault_check.py](vault_check.py) | Finds gaps in a course: missing notes (grey links, most-wanted first), notes the Map can't reach, concept notes missing template sections or still `stub`. Run from a course: `python tools/nzu/vault_check.py` |
| [templates/](templates/) | The concept-note template every course uses |
| [course.py](course.py) | Finds the course a tool runs in and reads its `course.toml` (used by the other tools) |

## A course's `course.toml`

At the root of each course repo:

```toml
name = "NZ Motor Control"         # also the Anki root deck unless deck_root is set
# deck_root = "NZ Motor Control"
# flashcards = "flashcards"
# legacy_tags = ["week1"]         # old tags the Anki sync may strip
```

## Using it in a course

```sh
git submodule add https://github.com/NielsonZoltan/NZ-University-Tools.git tools/nzu   # once per course
git submodule update --init            # after cloning a course
git submodule update --remote tools/nzu   # pull the latest tools, then commit the bump
```

## Starting a new course

```sh
python new_course.py ../NZ-University-Antennas-Course "NZ Antennas"
cd ../NZ-University-Antennas-Course
gh repo create NielsonZoltan/NZ-University-Antennas-Course --public --source . --push
```

A new course gets: README, `<Name> - Map` entry note, `Sources and Reading`, `Interactive Pages`, `SKILLS_CHECKLIST.md`
(levels with a test each), `concepts/`, `labs/`, `flashcards/`, `_templates/Concept.md`, the shared `.obsidian/`
settings (new notes land in `concepts/`, templates from `_templates/`), `course.toml`, the licenses (`LICENSE`: MIT for code; `LICENSE-docs`: CC BY 4.0 for notes, from
`templates/licenses/`) and this submodule.

Prototype, off by default: `--my-notes` also adds a `my-notes/` folder for students' own notes (embedded into each
concept note, so pulling course updates never conflicts) and an AI-teacher skill. Proposal and open questions:
[docs/student-model-options.md](docs/student-model-options.md).

**GitHub template:** [NZ-University-Course-Template](https://github.com/NielsonZoltan/NZ-University-Course-Template)
is the same scaffold as a "Use this template" repo, for starting a course from the GitHub page. It is **generated**
by `new_course.py` (`python new_course.py ../NZ-University-Course-Template "NZ Course Template"`): change the scaffold
here, then regenerate the template; never edit the template repo by hand. After "Use this template": rename the
course in `course.toml`, `README.md` and the Map note, then `git submodule update --init`.

## Adding to it

When a course (or any project) grows a helper that another course could use, move it here
instead of copying it. Then:

- Keep tools course-agnostic: read paths and names from `course.toml`, never hard-code a course.
- Give each tool a folder with a README, and add a row to the table above.
- Write lessons, gotchas and decisions in [LEARNINGS.md](LEARNINGS.md).
- After merging, bump the submodule in each course (`git submodule update --remote tools/nzu`).

Course-specific generators stay in their course. For example, the Embedded C course's
`tools/vault/` builds STM32 register notes.

## License

[MIT](LICENSE), including the documentation in this repository.
