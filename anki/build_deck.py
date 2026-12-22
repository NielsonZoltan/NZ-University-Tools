"""Build an Anki .apkg from TOML card files.

Usage (from anywhere inside a course repo; the course comes from its course.toml):
    python tools/nzu/anki/build_deck.py                 # build <course>/flashcards -> <course>/anki-out/
    python tools/nzu/anki/build_deck.py --import        # build, then open in Anki to import
    python tools/nzu/anki/build_deck.py SRC_DIR -n "Root Deck" -o out.apkg

Each *.toml file in SRC_DIR becomes a sub-deck. See anki/README.md for the file format.

The first time a card is built, a permanent `guid = "..."` line is written into its .toml
file. That ID is how Anki recognises the card, so you can reword it or move it to another
file and keep its review history. To keep progress when cards move or get reordered,
use sync_anki.py instead of --import.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

try:
    import genanki
except ImportError:
    sys.exit("genanki not installed: pip install -r tools/anki/requirements.txt")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import course as nzu_course  # noqa: E402

CSS = """
.card { font-family: Segoe UI, Arial, sans-serif; font-size: 22px; text-align: center;
        color: #222; background: #fafafa; }
.nightMode .card, .card.nightMode { color: #ddd; background: #1e1e1e; }
code, pre { font-family: Consolas, 'Cascadia Mono', monospace; }
code { background: rgba(127,127,127,.18); padding: 1px 4px; border-radius: 3px; }
pre { text-align: left; display: inline-block; background: rgba(127,127,127,.15);
      padding: 8px 12px; border-radius: 6px; font-size: 18px; }
table { margin: 0 auto; border-collapse: collapse; }
td, th { border: 1px solid #888; padding: 2px 10px; }
.extra { margin-top: 14px; font-size: 17px; color: #777; }
img { max-width: 90%; }
"""

_EXTRA = '{{#Extra}}<div class="extra">{{Extra}}</div>{{/Extra}}'
FIELDS = ["Front", "Back", "Extra"]

# Fixed model IDs and names: never change these, or Anki will treat cards as a new note type.
BASIC_ID, BASIC_NAME = 1607392319001, "NZ Basic"
REVERSED_ID, REVERSED_NAME = 1607392319002, "NZ Basic (and reversed)"
TEMPLATES = {
    BASIC_ID: [("Card 1", "{{Front}}", "{{FrontSide}}<hr id=answer>{{Back}}" + _EXTRA)],
    REVERSED_ID: [
        ("Forward", "{{Front}}", "{{FrontSide}}<hr id=answer>{{Back}}" + _EXTRA),
        ("Reverse", "{{Back}}", "{{FrontSide}}<hr id=answer>{{Front}}" + _EXTRA),
    ],
}
MODEL_NAMES = {BASIC_ID: BASIC_NAME, REVERSED_ID: REVERSED_NAME}


def genanki_model(mid: int) -> genanki.Model:
    return genanki.Model(
        mid, MODEL_NAMES[mid],
        fields=[{"name": f} for f in FIELDS],
        templates=[{"name": n, "qfmt": q, "afmt": a} for n, q, a in TEMPLATES[mid]],
        css=CSS,
    )


@dataclass
class Card:
    deck: str            # full deck path, e.g. "NZ Embedded C::1 Foundations::1.1 Number Systems"
    guid: str
    model_id: int        # BASIC_ID or REVERSED_ID
    fields: list[str]    # rendered HTML: Front, Back, Extra
    tags: list[str]
    position: int        # global learning order, 1-based
    source: str          # "path/to/file.toml card #n", for messages
    media: list[str] = field(default_factory=list)


def stable_id(*parts: str) -> int:
    h = hashlib.sha1("\x1f".join(parts).encode()).hexdigest()
    return int(h[:12], 16) % (1 << 31) + (1 << 30)


def render(text: str, base: Path, media: list[str]) -> str:
    """Tiny markdown-ish renderer: ```fences```, `code`, **bold**, ![img](path), newlines."""
    if not text:
        return ""
    out = []
    for i, chunk in enumerate(re.split(r"```[a-zA-Z]*\n?", text.strip("\n"))):
        if i % 2:  # inside a code fence
            out.append(f"<pre>{html.escape(chunk.rstrip())}</pre>")
            continue
        s = html.escape(chunk)

        def img(m: re.Match) -> str:
            p = (base / m.group(1)).resolve()
            if not p.exists():
                sys.exit(f"image not found: {p}")
            media.append(str(p))
            return f'<img src="{p.name}">'

        s = re.sub(r"!\[[^\]]*\]\(([^)]+)\)", img, s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
        out.append(s.replace("\n", "<br>"))
    return "".join(out)


def _stamp_guids(path: Path, guids: dict[int, str]) -> None:
    """Insert `guid = "..."` after the [[card]] header of each card index in `guids`."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    out, idx = [], -1
    for line in lines:
        out.append(line)
        if line.strip() == "[[card]]":
            idx += 1
            if idx in guids:
                out.append(f"guid = {json.dumps(guids[idx])}  # permanent Anki ID: don't edit or copy\n")
    text = "".join(out)
    tomllib.loads(text)  # never write a file we can't read back
    path.write_text(text, encoding="utf-8")


def load_cards(src: Path, root: str, stamp: bool = True) -> list[Card]:
    """Read every card. Cards without a guid get one stamped into their file (if stamp)."""
    cards, unstamped = read_cards(src, root)
    if stamp:
        stamp_card_guids(src, unstamped)
    return cards


def read_cards(src: Path, root: str) -> tuple[list[Card], dict[Path, dict[int, str]]]:
    """Load the cards and return any GUIDs that still need writing to disk."""
    # Sorted by path, so folder/file number prefixes set the learning order.
    files = sorted(src.rglob("*.toml"), key=lambda p: p.relative_to(src).as_posix())
    if not files:
        sys.exit(f"no .toml card files in {src}")
    cards: list[Card] = []
    seen: dict[str, str] = {}
    unstamped: dict[Path, dict[int, str]] = {}
    for f in files:
        rel = f.relative_to(src).as_posix()
        data = tomllib.loads(f.read_text(encoding="utf-8"))
        deck = f"{root}::{data.get('deck', f.stem)}"
        file_tags = data.get("tags", [])
        file_rev = data.get("reverse", False)
        file_pri = data.get("priority", 2)
        new_guids: dict[int, str] = {}
        for n, c in enumerate(data.get("card", [])):
            where = f"{rel} card #{n + 1}"
            if "front" not in c or "back" not in c:
                sys.exit(f"{where}: needs front and back")
            guid = c.get("guid")
            if guid is None:
                guid = genanki.guid_for(root, c.get("id", c["front"]))
                new_guids[n] = guid
            if guid in seen:
                sys.exit(f"{where}: same guid as {seen[guid]}. Was a card copied with its guid line? "
                         "Delete the guid line from the new card.")
            seen[guid] = where
            pri = c.get("priority", file_pri)
            if pri not in (1, 2, 3):
                sys.exit(f"{where}: priority must be 1, 2 or 3")
            tags = list(dict.fromkeys(
                t.replace(" ", "_") for t in file_tags + c.get("tags", []) + [f"p{pri}"]))
            media: list[str] = []
            fields = [render(c["front"], f.parent, media),
                      render(c["back"], f.parent, media),
                      render(c.get("extra", ""), f.parent, media)]
            cards.append(Card(deck, guid, REVERSED_ID if c.get("reverse", file_rev) else BASIC_ID,
                              fields, tags, len(cards) + 1, where, media))
        if new_guids:
            unstamped[f] = new_guids
    return cards, unstamped


def stamp_card_guids(src: Path, unstamped: dict[Path, dict[int, str]]) -> None:
    for path, guids in unstamped.items():
        _stamp_guids(path, guids)
        print(f"  stamped {len(guids)} new card ID(s) into {path.relative_to(src).as_posix()}")


def build(src: Path, root: str, out: Path) -> Path:
    cards = load_cards(src, root)
    models = {mid: genanki_model(mid) for mid in MODEL_NAMES}
    decks: dict[str, genanki.Deck] = {}
    media: set[str] = set()
    for c in cards:
        if c.deck not in decks:
            decks[c.deck] = genanki.Deck(stable_id("deck", c.deck), c.deck)
        decks[c.deck].add_note(genanki.Note(
            model=models[c.model_id], guid=c.guid, tags=c.tags, due=c.position, fields=c.fields))
        media.update(c.media)
    for name, d in decks.items():
        print(f"  {name}: {len(d.notes)} notes")
    out.parent.mkdir(parents=True, exist_ok=True)
    genanki.Package(list(decks.values()), media_files=sorted(media)).write_to_file(out)
    print(f"wrote {len(cards)} notes -> {out}")
    return out


def resolve_course(src: Path | None, name: str | None) -> tuple[Path, str, Path]:
    """Card folder, root deck name and .apkg output folder, from the args or the course.toml."""
    if src is not None and name is not None:
        return src.resolve(), name, src.resolve().parent / "anki-out"
    c = nzu_course.load(src)
    return (src or c.flashcards).resolve(), name or c.deck_root, c.root / "anki-out"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", nargs="?", type=Path, help="card folder (default: the course's flashcards/)")
    ap.add_argument("-n", "--name", help="root deck name (default: the course's deck_root)")
    ap.add_argument("-o", "--out", type=Path, help="output .apkg path")
    ap.add_argument("--import", dest="do_import", action="store_true",
                    help="open the built deck in Anki (triggers its import)")
    a = ap.parse_args()
    src, name, out_dir = resolve_course(a.src, a.name)
    out = a.out or out_dir / f"{re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_')}.apkg"
    path = build(src, name, out.resolve())
    if a.do_import:
        if hasattr(os, "startfile"):
            os.startfile(path)  # Windows: .apkg is associated with Anki
        else:
            import subprocess
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", str(path)])


if __name__ == "__main__":
    main()
