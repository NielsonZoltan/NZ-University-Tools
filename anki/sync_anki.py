"""Sync the flashcards straight into your Anki collection, keeping all review progress.

Usage (close Anki first; run from anywhere inside a course repo):
    python tools/nzu/anki/sync_anki.py --dry-run     # show what would change, touch nothing
    python tools/nzu/anki/sync_anki.py               # do it (backs up your collection first)
    python tools/nzu/anki/sync_anki.py --suspend-reference   # also keep p3 cards out of reviews

The course (card folder and root deck) comes from its course.toml. Each course has its own
root deck, and a sync only ever touches cards under that root.

What it does, matching cards by their permanent guid:
  - adds new cards
  - updates the text, tags and reverse setting of existing cards (review history is kept)
  - moves cards into the deck their .toml file says, if you moved them between files
  - renumbers the cards you haven't studied yet into learning order, so a new card added
    to an early deck is taught before cards from later decks
  - removes empty decks left behind by a reorganisation
  - lists this course's notes that are in Anki but no longer in the source
    (--delete-removed deletes them; other courses' notes are never touched)
  - with --suspend-reference, suspends unstudied priority 3 (reference) cards, so they stay
    searchable but never come up for review. A card raised from p3 is unsuspended again

Cards you have already studied keep their schedule. Only unstudied cards get renumbered.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_deck as bd  # noqa: E402

try:
    from anki.collection import Collection
    from anki.buildinfo import version as ANKI_LIB_VERSION
except ImportError:
    sys.exit("The anki package is not installed. Install the version that matches your Anki app\n"
             "(Help > About in Anki), e.g.:  pip install anki==26.9.4")



def anki_base() -> Path:
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"]) / "Anki2"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Anki2"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "Anki2"


def find_collection(profile: str | None) -> Path:
    base = anki_base()
    profiles = sorted(p.parent.name for p in base.glob("*/collection.anki2"))
    if profile:
        path = base / profile / "collection.anki2"
        if not path.exists():
            sys.exit(f"No collection for profile {profile!r}. Profiles found: {profiles}")
        return path
    if len(profiles) != 1:
        sys.exit(f"Found profiles {profiles}. Pick one with --profile \"NAME\".")
    return base / profiles[0] / "collection.anki2"


def anki_running() -> bool:
    try:
        if sys.platform == "win32":
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq anki.exe", "/NH"],
                                 capture_output=True, text=True).stdout
            return "anki.exe" in out.lower()
        return subprocess.run(["pgrep", "-if", "anki"], capture_output=True).returncode == 0
    except OSError:
        return False


def ensure_notetype(col: Collection, mid: int) -> dict:
    """Find our note type (by id, then name), create it if missing, and keep its look current."""
    m = col.models.get(mid) or col.models.by_name(bd.MODEL_NAMES[mid])
    if m is None:
        m = col.models.new(bd.MODEL_NAMES[mid])
        for name in bd.FIELDS:
            col.models.add_field(m, col.models.new_field(name))
        for name, q, a in bd.TEMPLATES[mid]:
            t = col.models.new_template(name)
            t["qfmt"], t["afmt"] = q, a
            col.models.add_template(m, t)
        m["css"] = bd.CSS
        m["id"] = col.models.add_dict(m).id
        return col.models.get(m["id"])
    changed = m["css"] != bd.CSS
    m["css"] = bd.CSS
    for t, (_, q, a) in zip(m["tmpls"], bd.TEMPLATES[mid]):
        changed |= (t["qfmt"], t["afmt"]) != (q, a)
        t["qfmt"], t["afmt"] = q, a
    if changed:
        col.models.update_dict(m)
    return m


def in_root(name: str, root: str) -> bool:
    return name == root or name.startswith(root + "::")


def match_notes(col: Collection, cards: list[bd.Card], root: str) -> dict[str, int]:
    """Match existing notes only if every card belongs to this course's deck tree."""
    root_dids = {d.id for d in col.decks.all_names_and_ids() if in_root(d.name, root)}
    matches = {}
    for card in cards:
        rows = col.db.all(
            "select n.id, coalesce(nullif(c.odid, 0), c.did) "
            "from notes n left join cards c on c.nid = n.id where n.guid = ?", card.guid)
        if not rows:
            continue
        note_ids = {nid for nid, _ in rows}
        if len(note_ids) != 1:
            sys.exit(f"{card.source}: GUID {card.guid!r} matches multiple Anki notes. Sync aborted.")
        if any(did not in root_dids for _, did in rows):
            sys.exit(f"{card.source}: GUID {card.guid!r} belongs to a note outside {root!r} "
                     "or without a home deck. Sync aborted. Check the source GUID and the note's decks.")
        matches[card.guid] = rows[0][0]
    return matches


def sync(col: Collection, cards: list[bd.Card], matches: dict[str, int], root: str, delete_removed: bool,
         legacy_tags: set[str] = frozenset(), suspend_reference: bool = False) -> None:
    models = {mid: ensure_notetype(col, mid) for mid in bd.MODEL_NAMES}
    our_mids = {m["id"] for m in models.values()}
    managed_tags = {t for c in cards for t in c.tags} | {"p1", "p2", "p3"} | set(legacy_tags)
    stats = dict(added=0, updated=0, moved=0, retyped=0)
    position_of_note: dict[int, int] = {}
    reference: list[int] = []  # notes that are p3 in the source
    promoted: list[int] = []   # notes that were p3 in Anki and no longer are

    for c in cards:
        did = col.decks.id(c.deck, create=True)
        model = models[c.model_id]
        for p in c.media:
            col.media.add_file(p)
        nid = matches.get(c.guid)
        if nid is None:
            note = col.new_note(model)
            note.guid = c.guid
            note.fields = list(c.fields)
            note.tags = list(c.tags)
            col.add_note(note, did)
            stats["added"] += 1
            position_of_note[note.id] = c.position
            if "p3" in c.tags:
                reference.append(note.id)
            continue

        note = col.get_note(nid)
        if note.mid != model["id"]:  # reverse setting changed: switch note type, keep history
            info = col.models.change_notetype_info(old_notetype_id=note.mid, new_notetype_id=model["id"])
            req = info.input
            req.note_ids.extend([nid])
            col.models.change_notetype_of_notes(req)
            note = col.get_note(nid)
            stats["retyped"] += 1
        if "p3" in c.tags:
            reference.append(nid)
        elif "p3" in note.tags:
            promoted.append(nid)
        keep = [t for t in note.tags if t not in managed_tags]  # e.g. leech, marked
        new_tags = list(dict.fromkeys(c.tags + keep))
        if list(note.fields) != c.fields or sorted(note.tags) != sorted(new_tags):
            note.fields = list(c.fields)
            note.tags = new_tags
            col.update_note(note)
            stats["updated"] += 1
        wrong_deck = [cid for cid in note.card_ids() if col.get_card(cid).current_deck_id() != did]
        if wrong_deck:
            col.set_deck(wrong_deck, did)
            stats["moved"] += len(wrong_deck)
        position_of_note[nid] = c.position

    def unstudied(note_ids: list[int], suspended: bool) -> list[int]:
        return col.db.list(
            f"select id from cards where type = 0 and queue {'=' if suspended else '!='} -1 "
            f"and nid in ({','.join(map(str, note_ids))})")

    # Reference cards stay searchable but out of the review queue. Studied cards are never suspended.
    to_wake = unstudied(promoted, suspended=True)
    if to_wake:
        col.sched.unsuspend_cards(to_wake)
    to_suspend = unstudied(reference, suspended=False) if suspend_reference else []
    if to_suspend:
        col.sched.suspend_cards(to_suspend)

    # Renumber every unstudied card into learning order (studied cards are untouched).
    nids = list(position_of_note)
    new_cards = col.db.all(
        f"select id, nid, ord from cards where type = 0 and nid in ({','.join(map(str, nids))})")
    new_cards.sort(key=lambda r: (position_of_note[r[1]], r[2]))
    if new_cards:
        col.sched.reposition_new_cards(card_ids=[r[0] for r in new_cards], starting_from=1,
                                       step_size=1, randomize=False, shift_existing=False)

    # Notes of our types, in decks under this course's root, that are no longer in the source.
    # Only this root: several courses share the note types, and their cards must never be touched.
    source = {c.guid for c in cards}
    root_dids = [d.id for d in col.decks.all_names_and_ids() if in_root(d.name, root)]
    orphans = []
    if root_dids:
        # A note can have sibling cards in different decks. Deleting the note would delete all of them.
        orphans = [(nid, g, f) for nid, g, f in col.db.all(
            f"select id, guid, flds from notes where mid in ({','.join(map(str, our_mids))}) "
            "and id in (select nid from cards group by nid "
            f"having min(coalesce(nullif(odid, 0), did) in ({','.join(map(str, root_dids))})) = 1)")
            if g not in source]
    if orphans:
        print(f"\n{len(orphans)} note(s) in Anki are no longer in the source:")
        for _, _, flds in orphans[:10]:
            print("   -", flds.split("\x1f")[0][:80])
        if delete_removed:
            col.remove_notes([nid for nid, _, _ in orphans])
            print("   deleted.")
        else:
            print("   kept. Run with --delete-removed to delete them (this loses their history).")

    # Remove decks under the root that are now empty and not used by the source.
    used = {c.deck for c in cards}
    used |= {"::".join(d.split("::")[:i]) for d in used for i in range(1, d.count("::") + 1)}
    empty = [d for d in col.decks.all_names_and_ids()
             if d.name.startswith(root + "::") and d.name not in used
             and col.decks.card_count(d.id, include_subdecks=True) == 0]
    if empty:
        col.decks.remove([d.id for d in empty])
        print(f"\nRemoved empty decks: {', '.join(d.name for d in empty)}")

    studied = col.db.scalar(
        f"select count(*) from cards where type != 0 and nid in ({','.join(map(str, nids))})")
    print(f"\nAdded {stats['added']} notes, updated {stats['updated']}, moved {stats['moved']} cards "
          f"to new decks, switched {stats['retyped']} between one-way/reversed.")
    print(f"Put {len(new_cards)} unstudied cards in learning order. {studied} studied cards keep their schedule.")
    if to_suspend or to_wake:
        print(f"Suspended {len(to_suspend)} unstudied reference (p3) cards, unsuspended {len(to_wake)} promoted ones.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", nargs="?", type=Path, help="card folder (default: the course's flashcards/)")
    ap.add_argument("-n", "--name", help="root deck name (default: the course's deck_root)")
    ap.add_argument("--profile", help="Anki profile name (needed if you have more than one)")
    ap.add_argument("--collection", type=Path, help="path to a collection.anki2 (overrides --profile)")
    ap.add_argument("--dry-run", action="store_true", help="run against a temporary copy and report")
    ap.add_argument("--delete-removed", action="store_true",
                    help="delete notes that are no longer in the source")
    ap.add_argument("--suspend-reference", action="store_true",
                    help="suspend unstudied priority 3 cards (kept for lookup, never reviewed)")
    a = ap.parse_args()

    path = a.collection or find_collection(a.profile)
    if anki_running():
        sys.exit("Anki is running. Close it first (the sync edits its collection directly).")
    print(f"anki library {ANKI_LIB_VERSION}; collection {path}")
    src, name, _ = bd.resolve_course(a.src, a.name)
    legacy = bd.nzu_course.load(src).legacy_tags if bd.nzu_course.find_root(src) else set()
    print(f"course deck {name!r}, cards from {src}")
    cards, unstamped = bd.read_cards(src, name)

    with ExitStack() as resources:
        if a.dry_run:
            copy_dir = Path(resources.enter_context(tempfile.TemporaryDirectory(prefix="nzu-anki-")))
            target = copy_dir / path.name
        else:
            backups = path.parent / "nzu-backups"  # next to the collection, outside every repo
            backups.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            copy_dir = Path(tempfile.mkdtemp(prefix=f"{stamp}-", dir=backups))
            target = path

        for f in path.parent.glob(path.name + "*"):  # collection plus any SQLite sidecars
            shutil.copy2(f, copy_dir / f.name)
        if a.dry_run:
            print("DRY RUN on a temporary copy. Your collection is not touched.")
        else:
            print(f"Backed up the collection to {copy_dir}")

        col = Collection(str(target))
        resources.callback(col.close)
        matches = match_notes(col, cards, name)
        if not a.dry_run:
            bd.stamp_card_guids(src, unstamped)
        sync(col, cards, matches, name, a.delete_removed, legacy, a.suspend_reference)

    if not a.dry_run:
        print("\nDone. Open Anki. If you use AnkiWeb, it may ask for a one-way sync once.")


if __name__ == "__main__":
    main()
