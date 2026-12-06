import unittest

from src.semantic_relations import SemanticRelations


class SemanticRelationsTests(unittest.TestCase):
    def test_mempelajari_kata_dengan_konteks_percakapan_serupa(self):
        engine = SemanticRelations([
            {"title": "Saudara bertengkar", "turns": [
                {"text": "Kakak dan adik bertengkar karena salah paham dan marah."}
            ]},
            {"title": "Saudara cekcok", "turns": [
                {"text": "Dua saudara cekcok karena salah paham dan marah."}
            ]},
            {"title": "Pasar ikan", "turns": [
                {"text": "Pedagang menjual ikan segar kepada pembeli di pasar."}
            ]},
        ])
        related = engine.similar_terms("bertengkar", limit=10)
        terms = {item["term"] for item in related}
        self.assertIn("cekcok", terms)

    def test_tidak_mengarang_hubungan_untuk_kata_yang_tidak_dikenal(self):
        engine = SemanticRelations([
            {"title": "Percakapan", "turns": [{"text": "Kakak dan adik berbicara."}]}
        ])
        self.assertEqual(engine.similar_terms("xyzqv"), [])

    def test_asosiasi_memiliki_bukti_konteks_bersama(self):
        engine = SemanticRelations([
            {"title": "A", "turns": [{"text": "Murid takut ujian karena belum belajar."}]},
            {"title": "B", "turns": [{"text": "Siswa cemas ujian karena belum belajar."}]},
        ])
        related = engine.similar_terms("takut", limit=10)
        match = next((item for item in related if item["term"] == "cemas"), None)
        self.assertIsNotNone(match)
        self.assertTrue(match["shared_contexts"])


if __name__ == "__main__":
    unittest.main()
