"""Check an NZ University course vault for gaps: missing notes, orphans, and notes missing template sections.

WHAT IT DOES
  Reads every markdown file in the course (skipping tools/, .obsidian/, _templates/) and reports:
  1. missing notes: [[wikilinks]] to a note that doesn't exist yet (Obsidian shows these grey), with how many notes
     link to each, so the most-wanted notes come first;
  2. orphans: concept notes that the Map can't reach by following links;
  3. incomplete notes: concept notes missing a template section (The idea / Why it matters / In our designs /
     Check yourself / Sources) or still status: stub;
  4. counts by status (stub / seed / solid);
  5. if the course has a my-notes/ folder (students' own notes, new_course.py --my-notes): personal notes whose
     concept no longer exists (renamed or removed upstream). Links into my-notes/ never count as missing notes:
     a student writes those only when they want to.

HOW TO RUN (from inside a course)
  python tools/nzu/vault_check.py [--map "Motor Control - Map"] [--course PATH]
  The Map defaults to the single "* - Map.md" in the course root.

PSEUDOCODE
  1. Index notes by file stem (Obsidian resolves [[Name]] by file name anywhere in the vault).
  2. Parse links ([[Name]], [[Name|alias]], [[Name#heading]]) from every note.
  3. Missing = linked names with no file; orphans = concept notes not reachable from the Map (BFS over links).
  4. For each concept note check the template headings and the frontmatter status.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, deque
from pathlib import Path

from course import MY_NOTES, MY_NOTES_SUFFIX

SKIP = {"tools", ".obsidian", "_templates", ".git", ".trash", ".claude", MY_NOTES}
SECTIONS = ["The idea", "Why it matters", "In our designs", "Check yourself", "Sources"]
LINK = re.compile(r"\[\[([^\]|#\\]+)\\?(?:#[^\]|]*)?(?:\\?\|[^\]]*)?\]\]")   # also [[Name\|alias]] inside tables


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--course", type=Path, default=Path("."))
    ap.add_argument("--map", help="entry note name (default: the one '* - Map.md' in the course root)")
    a = ap.parse_args()
    root = a.course.resolve()

    # Step 1
    notes = {p.stem: p for p in root.rglob("*.md") if not SKIP & set(p.relative_to(root).parts)}
    map_name = a.map or next((p.stem for p in root.glob("* - Map.md")), None)
    if not map_name or map_name not in notes:
        sys.exit(f"no Map note found in {root} (pass --map)")

    # Step 2
    links = {n: {m.strip() for m in LINK.findall(p.read_text(encoding="utf-8", errors="replace"))} for n, p in notes.items()}

    # Step 3
    wanted = Counter(t for src in links.values() for t in src if t not in notes and not t.startswith(MY_NOTES + "/"))
    seen, todo = {map_name}, deque([map_name])
    while todo:
        for t in links.get(todo.popleft(), ()):
            if t in notes and t not in seen:
                seen.add(t)
                todo.append(t)
    concepts = {n: p for n, p in notes.items() if "concepts" in p.relative_to(root).parts}
    orphans = sorted(n for n in concepts if n not in seen)

    # Step 4
    status, incomplete = Counter(), []
    for n, p in sorted(concepts.items()):
        text = p.read_text(encoding="utf-8", errors="replace")
        st = (re.search(r"^status:\s*(\w+)", text, re.M) or [None, "none"])[1]
        status[st] += 1
        heads = set(re.findall(r"^##\s+(.+?)\s*$", text, re.M))
        miss = [s for s in SECTIONS if s not in heads]
        if st == "index" or not re.search(r"^tags:.*concept", text, re.M):
            miss = []   # index / map / list notes don't use the concept template
        if miss or st == "stub":
            incomplete.append((n, st, miss))

    print(f"{root.name}: {len(notes)} notes, {len(concepts)} concepts, status {dict(status)}")
    print(f"\nmissing notes ({len(wanted)}), most linked first:")
    for t, k in wanted.most_common():
        print(f"  {k:3d}  {t}")
    print(f"\norphans, not reachable from [[{map_name}]] ({len(orphans)}):")
    for n in orphans:
        print(f"  {n}")
    print(f"\nincomplete concept notes ({len(incomplete)}):")
    for n, st, miss in incomplete:
        print(f"  {n} [{st}] missing: {', '.join(miss) or '-'}")

    # Step 5
    if (root / MY_NOTES).is_dir():
        mine = sorted(p.stem for p in (root / MY_NOTES).glob(f"*{MY_NOTES_SUFFIX}.md"))
        lost = [m for m in mine if m.removesuffix(MY_NOTES_SUFFIX) not in concepts]
        print(f"\n{MY_NOTES}/: {len(mine)} personal notes, {len(lost)} with no concept note (renamed upstream?):")
        for m in lost:
            print(f"  {m}")


if __name__ == "__main__":
    main()
