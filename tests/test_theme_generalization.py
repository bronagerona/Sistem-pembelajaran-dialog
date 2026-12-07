import unittest

from scripts.evaluasi_generalisasi_tema import CASES, evaluate
from src.theme_search import ThemeSearch


class ThemeGeneralizationTests(unittest.TestCase):
    def test_semua_kueri_uji_bebas_dari_frasa_issue_yang_dilatih(self):
        engine = object.__new__(ThemeSearch)
        for case in CASES:
            with self.subTest(case=case["name"]):
                detected = engine.detect_themes(case["query"])
                self.assertEqual(
                    sum(len(item["matched_issues"]) for item in detected),
                    0,
                    "Kueri holdout tidak boleh cocok dengan ISSUE_GROUPS",
                )

    def test_evaluator_menghitung_dialog_acuan_di_hasil(self):
        class FakeEngine:
            def detect_themes(self, query):
                return [{"theme": "Kampus", "matched_issues": []}]

            def search(self, query, limit=5):
                return [
                    {"theme": "Kampus", "title": "Memilih topik skripsi",
                     "match_type": "berkaitan", "score": 0.5}
                ]

        case = {
            "name": "uji",
            "theme": "Kampus",
            "query": "Mahasiswa mencari gagasan penelitian",
            "relevant": [("Kampus", "Memilih topik skripsi")],
        }
        result = evaluate(FakeEngine(), case)
        self.assertEqual(result["predicted"], "Kampus")
        self.assertEqual(len(result["found"]), 1)


if __name__ == "__main__":
    unittest.main()
