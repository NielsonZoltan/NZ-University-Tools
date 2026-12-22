"""Regression tests for the sync CLI using disposable Anki data."""

from contextlib import chdir, contextmanager, redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from anki.collection import Collection
from anki.scheduler.v3 import CardAnswer

# Discover these tests from the Tools root without treating its anki/ as the Anki package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    import sync_anki
finally:
    sys.path.pop(0)


class SyncTests(unittest.TestCase):
    def setUp(self):
        work = Path(self.enterContext(TemporaryDirectory(prefix="nzu-sync-tests-")))
        self.path = work / "collection.anki2"
        self.backups = work / "nzu-backups"
        self.course = self.make_course(work, "Synthetic")
        self.other_course = self.make_course(work, "Synthetic II")
        self.enterContext(patch.object(sync_anki, "anki_running", return_value=False))
        self.enterContext(patch.object(sync_anki, "find_collection", side_effect=AssertionError("Real profile lookup")))
        with self.collection():
            pass

    def make_course(self, work, name):
        path = work / name
        (path / "flashcards").mkdir(parents=True)
        (path / "course.toml").write_text(f'name = "{name}"\n', encoding="utf-8")
        return path

    def write_cards(self, course, deck, *cards, reverse=False):
        path = course / "flashcards" / f"{deck}.toml"
        sections = [f'deck = "{deck}"\n']
        if reverse:
            sections.append("reverse = true\n")
        for guid, front in cards:
            sections.append("[[card]]\n")
            if guid is not None:
                sections.append(f'guid = "{guid}"\n')
            sections.append(f'front = "{front}"\nback = "Synthetic answer"\n\n')
        path.write_text("".join(sections), encoding="utf-8")
        return path

    @contextmanager
    def collection(self):
        col = Collection(str(self.path))
        try:
            yield col
        finally:
            col.close()

    def run_sync(self, course, *flags):
        argv = ["sync_anki.py", "--collection", str(self.path), *flags]
        output = StringIO()
        with chdir(course), patch.object(sys, "argv", argv), redirect_stdout(output):
            sync_anki.main()
        return output.getvalue()

    def note_id(self, col, guid):
        return col.db.scalar("select id from notes where guid = ?", guid)

    def review_card(self, col, deck):
        col.decks.select(col.decks.id(deck, create=False))
        queued = col.sched.get_queued_cards().cards[0]
        card = col.get_card(queued.card.id)
        card.start_timer()
        col.sched.answer_card(col.sched.build_answer(
            card=card, states=queued.states, rating=CardAnswer.EASY,
        ))
        return card.id

    def reviews(self, col, cid):
        return col.db.all("select * from revlog where cid = ? order by id", cid)

    def schedule(self, col, cid):
        return col.db.first(
            "select type, queue, due, ivl, factor, reps, lapses, left, odue, odid, data "
            "from cards where id = ?", cid,
        )

    def other_course_state(self, col):
        # Include empty decks and all persisted note, card and review fields.
        decks = {d.name: col.decks.get(d.id) for d in col.decks.all_names_and_ids()
                 if d.name == "Synthetic II" or d.name.startswith("Synthetic II::")}
        nid = self.note_id(col, "foreign-guid")
        notes = col.db.all("select * from notes where id = ?", nid)
        cards = col.db.all("select * from cards where nid = ? order by id", nid)
        reviews = [self.reviews(col, row[0]) for row in cards]
        return decks, notes, cards, reviews

    def test_sync_preserves_study_and_only_cleans_up_its_own_course(self):
        old = self.write_cards(self.course, "Original", ("keep-guid", "Original prompt"))
        removed = self.write_cards(self.course, "Obsolete", ("remove-guid", "Obsolete prompt"))
        self.write_cards(self.other_course, "Other", ("foreign-guid", "Other course prompt"))
        self.run_sync(self.course)
        self.run_sync(self.other_course)
        with self.collection() as col:
            nid = self.note_id(col, "keep-guid")
            cid = self.review_card(col, "Synthetic::Original")
            foreign_cid = self.review_card(col, "Synthetic II::Other")
            col.decks.id("Synthetic II::Empty")
            before_other = self.other_course_state(col)
            before_reviews = self.reviews(col, cid)
            before_schedule = self.schedule(col, cid)
            self.assertTrue(before_other[1])
            self.assertTrue(self.reviews(col, foreign_cid))
            self.assertTrue(before_reviews)
            self.assertEqual(before_schedule[0], 2)  # review card

        old.unlink()
        removed.unlink()
        self.write_cards(self.course, "Revised", ("keep-guid", "Revised prompt"))
        output = self.run_sync(self.course, "--delete-removed", "--suspend-reference")
        self.assertIn("Obsolete prompt", output)
        self.assertNotIn("Other course prompt", output)

        with self.collection() as col:
            self.assertEqual(self.note_id(col, "keep-guid"), nid)
            note = col.get_note(nid)
            self.assertEqual(note.fields[0], "Revised prompt")
            self.assertEqual(note.card_ids(), [cid])
            self.assertEqual(col.decks.name(col.get_card(cid).did), "Synthetic::Revised")
            self.assertEqual(self.reviews(col, cid), before_reviews)
            self.assertEqual(self.schedule(col, cid), before_schedule)
            self.assertIsNone(self.note_id(col, "remove-guid"))
            deck_names = {d.name for d in col.decks.all_names_and_ids()}
            self.assertNotIn("Synthetic::Original", deck_names)
            self.assertNotIn("Synthetic::Obsolete", deck_names)
            self.assertEqual(self.other_course_state(col), before_other)

    def test_source_guid_owned_by_another_course_is_rejected(self):
        self.write_cards(self.other_course, "Other", ("foreign-guid", "Other course prompt"))
        self.run_sync(self.other_course)
        with self.collection() as col:
            self.review_card(col, "Synthetic II::Other")
            before_other = self.other_course_state(col)
            before_decks = col.decks.all_names_and_ids()

        source = self.write_cards(self.course, "New", (None, "New prompt"),
                                  ("foreign-guid", "Conflicting prompt"))
        original_source = source.read_bytes()
        with self.assertRaisesRegex(SystemExit, r"foreign-guid.*outside.*Synthetic"):
            self.run_sync(self.course, "--delete-removed")

        self.assertEqual(source.read_bytes(), original_source)
        with self.collection() as col:
            self.assertEqual(self.other_course_state(col), before_other)
            self.assertEqual(col.decks.all_names_and_ids(), before_decks)
            self.assertEqual(col.db.scalar("select count(*) from notes"), 1)

    def test_filtered_deck_does_not_change_course_ownership(self):
        self.write_cards(self.other_course, "Other", ("filtered-guid", "Original prompt"))
        self.run_sync(self.other_course)
        with self.collection() as col:
            filtered_id = col.decks.new_filtered("Synthetic::Study")
            col.sched.rebuildDyn(filtered_id)
            nid = self.note_id(col, "filtered-guid")
            cid, = col.get_note(nid).card_ids()
            card = col.get_card(cid)
            self.assertEqual(card.did, filtered_id)
            self.assertEqual(card.odid, col.decks.id("Synthetic II::Other", create=False))

        self.write_cards(self.course, "New", ("filtered-guid", "Conflicting prompt"))
        with self.assertRaisesRegex(SystemExit, r"filtered-guid.*outside.*Synthetic"):
            self.run_sync(self.course)

        self.write_cards(self.course, "New", ("local-guid", "Local prompt"))
        self.run_sync(self.course, "--delete-removed")
        self.write_cards(self.other_course, "Other", ("filtered-guid", "Revised prompt"))
        self.run_sync(self.other_course)
        with self.collection() as col:
            self.assertEqual(col.get_note(nid).fields[0], "Revised prompt")
            self.assertEqual(col.get_card(cid).did, filtered_id)
            self.assertEqual(col.get_card(cid).odid, card.odid)

    def test_delete_removed_leaves_notes_with_cards_in_both_courses_alone(self):
        split = self.write_cards(self.course, "Split", ("split-guid", "Split prompt"),
                                 reverse=True)
        self.write_cards(self.course, "Keep", ("keep-guid", "Keep prompt"))
        self.write_cards(self.other_course, "Other", ("foreign-guid", "Other course prompt"))
        self.run_sync(self.course)
        self.run_sync(self.other_course)
        with self.collection() as col:
            nid = self.note_id(col, "split-guid")
            forward, reverse = col.get_note(nid).card_ids()
            col.set_deck([reverse], col.decks.id("Synthetic II::Other"))

        split.unlink()
        output = self.run_sync(self.course, "--delete-removed")

        with self.collection() as col:
            self.assertEqual(self.note_id(col, "split-guid"), nid)
            self.assertEqual(col.decks.name(col.get_card(forward).did), "Synthetic::Split")
            self.assertEqual(col.decks.name(col.get_card(reverse).did), "Synthetic II::Other")
        self.assertNotIn("Split prompt", output)

    def test_same_second_syncs_keep_distinct_pre_sync_backups(self):
        self.write_cards(self.course, "Lesson", ("keep-guid", "Original prompt"))
        before_first = self.path.read_bytes()
        with patch.object(sync_anki.time, "strftime", return_value="20260101-120000"):
            self.run_sync(self.course)
            first_backup, = self.backups.iterdir()
            before_second = self.path.read_bytes()
            self.assertNotEqual(before_first, before_second)
            self.write_cards(self.course, "Lesson", ("keep-guid", "Revised prompt"))
            self.run_sync(self.course)

        backup_dirs = set(self.backups.iterdir())
        self.assertEqual(len(backup_dirs), 2)
        second_backup, = backup_dirs - {first_backup}
        self.assertEqual((first_backup / self.path.name).read_bytes(), before_first)
        self.assertEqual((second_backup / self.path.name).read_bytes(), before_second)

    def test_successful_sync_stamps_the_imported_guid(self):
        source = self.write_cards(self.course, "Lesson", (None, "New prompt"))
        self.run_sync(self.course)
        with self.collection() as col:
            guid = col.db.scalar("select guid from notes")
        self.assertTrue(guid)
        self.assertEqual(tomllib.loads(source.read_text(encoding="utf-8"))["card"][0]["guid"], guid)
        self.run_sync(self.course)
        with self.collection() as col:
            self.assertEqual(col.db.list("select guid from notes"), [guid])

    def test_failed_dry_run_cleans_up_copy_without_writing_sources(self):
        source = self.write_cards(self.course, "Lesson", (None, "Unstamped prompt"))
        source_before = source.read_bytes()
        collection_before = self.path.read_bytes()
        sync = sync_anki.sync
        copies = []

        def sync_then_fail(col, *args):
            target = Path(col.path)
            self.assertNotEqual(target, self.path)
            self.assertTrue(target.is_file())
            copies.append(target.parent)
            sync(col, *args)
            self.assertEqual(col.db.scalar("select count(*) from notes"), 1)
            raise RuntimeError("injected sync failure")

        with patch.object(sync_anki, "sync", side_effect=sync_then_fail):
            with self.assertRaisesRegex(RuntimeError, "injected sync failure"):
                self.run_sync(self.course, "--dry-run", "--suspend-reference")

        copy_dir, = copies
        self.assertFalse(copy_dir.exists())
        self.assertEqual(source.read_bytes(), source_before)
        self.assertEqual(self.path.read_bytes(), collection_before)
        self.assertFalse(self.backups.exists())
