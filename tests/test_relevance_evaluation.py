import unittest

from scripts.evaluasi_relevansi_tema import score_results


class RelevanceEvaluationTests(unittest.TestCase):
    def test_metrik_menghitung_relevansi_dan_urutan(self):
        results = [
            {"theme": "Sekolah", "title": "Acara sekolah"},
            {"theme": "Sekolah", "title": "Tidak paham pelajaran"},
            {"theme": "Sekolah", "title": "Persiapan ujian"},
        ]
        judgments = {
            ("Sekolah", "Tidak paham pelajaran"): 2,
            ("Sekolah", "Persiapan ujian"): 1,
        }
        metrics = score_results(results, judgments, k=3)
        self.assertAlmostEqual(metrics["precision"], 2 / 3)
        self.assertAlmostEqual(metrics["recall"], 1.0)
        self.assertAlmostEqual(metrics["mrr"], 0.5)
        self.assertGreater(metrics["ndcg"], 0)

    def test_kueri_tanpa_label_relevan_tidak_membagi_nol(self):
        metrics = score_results([], {}, k=3)
        self.assertEqual(metrics["precision"], 0)
        self.assertIsNone(metrics["recall"])
        self.assertEqual(metrics["mrr"], 0)
        self.assertIsNone(metrics["ndcg"])


if __name__ == "__main__":
    unittest.main()
