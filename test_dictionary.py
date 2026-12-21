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
