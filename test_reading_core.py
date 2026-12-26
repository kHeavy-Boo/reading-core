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

    def test_empty_condition_rejected(self):
        with self.assertRaises(ValueError):
            apply_readings("試験", [ReadingCorrection("試験", "しけん", "")])

    def test_optional_playback_fallback(self):
        from reading_core import correct_text_or_original
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "words.md"
            p.write_text("## 再生に適用する登録語\n| 試験 | invalid | * | test |\n", encoding="utf-8")
            errors = []
            with self.assertRaises(ValueError):
                correct_text("試験", p)
            self.assertEqual(correct_text_or_original("試験", p, on_error=errors.append), "試験")
            self.assertEqual(len(errors), 1)
            p.write_text("## 再生に適用する登録語\n| 試験 | しけん | * | test |\n", encoding="utf-8")
            self.assertEqual(correct_text_or_original("試験、試験", p), "しけん、しけん")

    def test_following_single_kanji_and_context_priority(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "words.md"
            p.write_text(
                "## 再生に適用する登録語\n"
                "| 誤 | ご | * | |\n"
                "| 誤 | あやま | 誤った | |\n"
                "| 誤検知 | ごけんち | * | |\n", encoding="utf-8")
            self.assertEqual(correct_text("誤認識、誤変換、誤った、誤検知、誤差", p),
                             "ご認識、ご変換、あやまった、ごけんち、ご差")

    def test_following_compound_boundary(self):
        self.assertEqual(apply_readings("公開前、公開前、非公開前",
                         [ReadingCorrection("公開前", "こうかいまえ")]),
                         "こうかいまえ、こうかいまえ、非公開前")
