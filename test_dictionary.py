import tempfile
import unittest
from pathlib import Path
from dictionary import Dictionary
from reading_core import correct_text

class DictionaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "words.md"
        self.path.write_text("## 再生に適用する登録語\n| 表記 | 読み | 条件 | 備考 |\n| --- | --- | --- | --- |\n", encoding="utf-8")
        self.d = Dictionary(self.path)

    def test_lifecycle(self):
        self.d.register("試験", "しけん")
        self.assertEqual(correct_text("試験", self.path), "しけん")
        self.d.toggle(self.d.list()[0])
        self.assertEqual(correct_text("試験", self.path), "試験")
        self.d.toggle(self.d.list()[0])
        self.d.edit(self.d.list()[0], "実験", "じっけん")
        self.assertEqual(correct_text("実験", self.path), "じっけん")
        self.d.delete(self.d.list()[0])
        self.assertEqual(self.d.list(), [])

    def test_conflict(self):
        self.d.register("人気", "にんき")
        before = self.d.export()
        with self.assertRaises(ValueError):
            self.d.register("人気", "ひとけ")
        self.assertEqual(self.d.export(), before)

    def test_import(self):
        incoming = self.d.export() + "| 試験 | しけん | * | test |\n"
        self.assertEqual(self.d.import_text(incoming), 1)
        self.assertEqual(self.d.import_text(incoming), 0)
        self.assertEqual(len(list(self.path.parent.glob("MISREAD_WORDS-backup-*.md"))), 1)

    def test_selected(self):
        self.d.register("試験", "しけん")
        added, skipped = self.d.register_selected([("試験", "しけん"), ("実験", "じっけん")])
        self.assertEqual(added, 1)
        self.assertEqual(len(self.d.list()), 2)

    def test_initialize_does_not_overwrite(self):
        d = Dictionary(self.path.parent / "new" / "words.md")
        self.assertTrue(d.initialize())
        self.assertEqual(d.list(), [])
        d.register("試験", "しけん")
        before = d.export()
        self.assertFalse(d.initialize())
        self.assertEqual(d.export(), before)

    def test_preview_and_search(self):
        self.d.register("人気のないアイドル", "にんきのないあいどる", "人気のないアイドル")
        self.d.register("人気のない場所", "ひとけのないばしょ", "人気のない場所")
        original = "人気のないアイドルが人気のない場所に行った"
        before = self.d.export()
        self.assertEqual(self.d.preview(original), dict(original=original,
            converted="にんきのないあいどるがひとけのないばしょに行った", changed=True))
        self.assertEqual(len(self.d.search("人気")), 2)
        self.assertEqual(len(self.d.search("ひとけ")), 1)
        self.assertEqual(self.d.search("試験"), [])
        self.assertEqual(self.d.preview("原文"), dict(original="原文", converted="原文", changed=False))
        self.assertEqual(self.d.export(), before)
        with self.assertRaises(FileNotFoundError):
            Dictionary(self.path.parent / "absent.md").preview(original)

    def test_basic_search_annotations_and_selection(self):
        import sqlite3
        db_path = self.path.parent / "basic.sqlite3"
        with sqlite3.connect(db_path) as db:
            db.execute("CREATE TABLE vocabulary(surface TEXT, reading TEXT)")
            db.executemany("INSERT INTO vocabulary VALUES (?,?)", [
                ("生物", "セイブツ"), ("生物", "ナマモノ"),
                ("生産", "セイサン"), ("生活", "セイカツ"), ("生|物", "セイブツ")
            ])
        self.d.register("生産", "せいさん")
        self.d.toggle(self.d.list()[0])
        before_db, before_md = db_path.read_bytes(), self.d.export()
        results, more = self.d.search_basic(db_path, "生")
        self.assertFalse(more)
        self.assertTrue(all(r["ambiguous"] for r in results if r["word"] == "生物"))
        self.assertTrue(all(r["registered"] for r in results if r["word"] == "生産"))
        self.assertTrue(all(not r["registerable"] for r in results if r["word"] == "生|物"))
        self.assertEqual(self.d.export(), before_md)
        self.assertEqual(db_path.read_bytes(), before_db)
        chosen = [(r["word"], r["reading"]) for r in results
                  if r["registerable"] and not r["registered"] and not r["ambiguous"]]
        self.assertEqual(chosen, [("生活", "せいかつ")])
        self.assertEqual(self.d.register_selected(chosen), (1, []))
        for query, offset in [("", 0), ("生", -1), ("生", True)]:
            with self.assertRaises(ValueError):
                self.d.search_basic(db_path, query, offset)

    def test_selected_whitespace_does_not_write(self):
        before = self.d.export()
        with self.assertRaises(ValueError):
            self.d.register_selected([("試験 ", "しけん")])
        self.assertEqual(self.d.export(), before)
