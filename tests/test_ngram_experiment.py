import unittest

from src.ngram_experiment import NgramExperiment


class NgramExperimentTests(unittest.TestCase):
    def test_mempelajari_dan_melanjutkan_pola_kata(self):
        model = NgramExperiment().fit([
            "aku suka makan nasi",
            "aku suka makan ikan",
        ])
        self.assertEqual(model.generate_continuation("aku suka", max_tokens=1), "makan")
        self.assertEqual(model.token_count, 8)

    def test_tidak_mengarang_jika_konteks_tidak_dikenal(self):
        model = NgramExperiment().fit(["aku suka makan nasi"])
        self.assertEqual(model.generate_continuation("xylophone blorpt"), "")

    def test_menghitung_cakupan_konteks(self):
        model = NgramExperiment().fit(["aku suka makan nasi"])
        result = model.context_coverage(["aku suka", "kata asing"])
        self.assertEqual(result, {"tested": 2, "matched": 1, "unmatched": 1})

    def test_menolak_order_yang_tidak_didukung(self):
        with self.assertRaises(ValueError):
            NgramExperiment(order=2)

    def test_menolak_batas_token_nol(self):
        model = NgramExperiment().fit(["aku suka makan nasi"])
        with self.assertRaises(ValueError):
            model.generate_continuation("aku suka", max_tokens=0)


if __name__ == "__main__":
    unittest.main()
