import sqlite3
import tempfile
import unittest
from pathlib import Path
from basic_dictionary import PAGE_SIZE, search_vocabulary, plan_registration


class BasicDictionaryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "basic_dictionary.sqlite3"
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE words(surface TEXT, reading TEXT, PRIMARY KEY(surface, reading))")
            db.executemany("INSERT INTO words VALUES (?,?)", [
                ("誤読", "ゴドク"), ("試行錯誤", "シコウサクゴ"),
                ("誤る", "アヤマル"), ("誤る", "あやまる"),
                ("誤り", "アヤマリ"), ("誤り", "ゴリ"), ("明日", "アシタ"),
                ("100%", "ひゃく"), ("1000", "せん")])

    def test_substring_and_normalization(self):
        before = self.path.read_bytes()
        rows, more = search_vocabulary(self.path, "誤")
        self.assertFalse(more)
        self.assertIn(dict(word="試行錯誤", reading="しこうさくご", ambiguous=False), rows)
        self.assertEqual(sum(row["word"] == "誤る" for row in rows), 1)
        self.assertEqual(sum(row["ambiguous"] for row in rows), 2)
        self.assertEqual(self.path.read_bytes(), before)

    def test_literal_wildcard(self):
        rows, _ = search_vocabulary(self.path, "%")
        self.assertEqual([row["word"] for row in rows], ["100%"])

    def test_missing_database(self):
        missing = self.path.with_name("missing.sqlite3")
        with self.assertRaises(FileNotFoundError):
            search_vocabulary(missing, "誤")
        self.assertFalse(missing.exists())

    def test_pagination_keeps_all_readings_together(self):
        with sqlite3.connect(self.path) as db:
            db.executemany("INSERT INTO words VALUES (?,?)", [(f"語{i:04}", "ゴ") for i in range(PAGE_SIZE+1)])
            db.execute("INSERT INTO words VALUES (?,?)", (f"語{PAGE_SIZE-1:04}", "ことば"))
        first, more = search_vocabulary(self.path, "語")
        second, end = search_vocabulary(self.path, "語", PAGE_SIZE)
        self.assertTrue(more)
        self.assertFalse(end)
        self.assertEqual(len(first), PAGE_SIZE+1)
        self.assertEqual([row["word"] for row in second], [f"語{PAGE_SIZE:04}"])
        self.assertTrue(all(row["ambiguous"] for row in first if row["word"] == f"語{PAGE_SIZE-1:04}"))

    def test_registration_protects_existing_and_ambiguous(self):
        added, skipped = plan_registration([("明日", "あす", "明日の予定", "[無効]")], [
            ("明日", "あした"), ("誤読", "ごどく"), ("誤読", "ごどく"),
            ("誤り", "あやまり"), ("誤り", "ごり")])
        self.assertEqual(added, [("誤読", "ごどく", "*", "基本辞書から登録")])
        self.assertEqual({row["word"] for row in skipped}, {"明日", "誤り"})
