import tempfile
import unittest
from pathlib import Path
from reading_core import correct_text, ReadingCorrection, apply_readings

class CoreTests(unittest.TestCase):
    def test_dictionary(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "words.md"
            p.write_text("## 再生に適用する登録語\n| 人気 | にんき | * | test |\n| 人気 | ひとけ | 人気のない | test |\n| 試験 | しけん | * | [無効] |\n", encoding="utf-8")
            self.assertEqual(correct_text("人気の商品、人気のない道、人気の商品、試験", p), "にんきの商品、ひとけのない道、にんきの商品、試験")
    def test_multiple(self):
        self.assertEqual(apply_readings("安定性と安定性", [ReadingCorrection("安定性", "あんていせい")]), "あんていせいとあんていせい")
    def test_invalid(self):
        with self.assertRaises(ValueError):
            apply_readings("原文", [ReadingCorrection("", "あ")])
    def test_no_rules(self):
        self.assertEqual(apply_readings("原文", []), "原文")
