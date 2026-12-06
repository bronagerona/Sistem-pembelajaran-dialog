import unittest

from scripts.bandingkan_bm25_dan_tema import evaluate_engine, summarize
from scripts.evaluasi_relevansi_tema import CASES


class RetrievalComparisonTests(unittest.TestCase):
    def test_kedua_mesin_dapat_dinilai_dengan_kumpulan_kueri_yang_sama(self):
        calls = []

        def fake_search(query, limit=3):
            calls.append((query, limit))
            return []

        result = evaluate_engine(fake_search, "mesin uji")
        self.assertEqual(len(calls), len(CASES))
        self.assertTrue(all(limit == 3 for _, limit in calls))
        self.assertEqual(len(result["rows"]), len(CASES))
        self.assertEqual(len(result["details"]), len(CASES))

    def test_ringkasan_metrik_menerima_hasil_kosong(self):
        def fake_search(query, limit=3):
            return []

        result = summarize(evaluate_engine(fake_search, "mesin kosong"))
        self.assertEqual(result["precision"], 0.0)
        self.assertEqual(result["queries_with_hits"], 0)
        self.assertEqual(result["relevant_in_top3"], 0)


if __name__ == "__main__":
    unittest.main()
