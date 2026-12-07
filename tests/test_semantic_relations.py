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

    def test_kata_asli_dipertahankan(self):
        engine = SemanticRelations([
            {"title": "Penelitian mahasiswa", "turns": [
                {"text": "Mahasiswa meneliti penelitian akhir."}
            ]},
            {"title": "Penelitian kampus", "turns": [
                {"text": "Penelitian mahasiswa membahas topik kampus."}
            ]},
        ])
        self.assertIn("penelitian", engine.word_frequency)
        self.assertIn("berisik", SemanticRelations([
            {"title": "Suara berisik", "turns": [
                {"text": "Musik berisik terdengar sampai malam."}
            ]}
        ]).word_frequency)

    def test_asosiasi_memiliki_bukti_konteks_bersama(self):
        engine = SemanticRelations([
            {"title": "A", "turns": [{"text": "Murid takut ujian karena belum belajar."}]},
            {"title": "B", "turns": [{"text": "Siswa cemas ujian karena belum belajar."}]},
        ])
        related = engine.similar_terms("takut", limit=20)
        match = next((item for item in related if item["term"] == "cemas"), None)
        self.assertIsNotNone(match)
        self.assertTrue(match["shared_contexts"])
        self.assertGreater(match["shared_context_count"], 0)

    def test_konteks_ujaran_menemukan_kata_yang_sejalan(self):
        engine = SemanticRelations([
            {"title": "Gangguan suara", "turns": [
                {"text": "Musik berisik terdengar keras sampai malam."},
                {"text": "Suara itu mengganggu waktu istirahat."},
            ]},
            {"title": "Tetangga", "turns": [
                {"text": "Suara musik berisik membuat warga sulit tidur."},
                {"text": "Mereka meminta volumenya dikecilkan."},
            ]},
        ])
        related = engine.similar_terms("musik", limit=20)
        match = next((item for item in related if item["term"] == "berisik"), None)
        self.assertIsNotNone(match)
        self.assertGreater(match["support_utterances"], 0)
        self.assertTrue(match["evidence"])
        self.assertIn("berisik", match["evidence"][0]["text"])

    def test_bukti_berulang_diutamakan_dari_satu_kemunculan(self):
        repeated = SemanticRelations([
            {"title": "A", "turns": [
                {"text": "Musik berisik terdengar malam."},
                {"text": "Musik berisik mengganggu tidur."},
            ]},
            {"title": "B", "turns": [
                {"text": "Musik berisik terdengar keras."},
            ]},
        ])
        single = SemanticRelations([
            {"title": "A", "turns": [
                {"text": "Musik berisik terdengar malam."},
            ]},
            {"title": "B", "turns": [
                {"text": "Musik terdengar keras sekali."},
                {"text": "Suara berisik mengganggu tidur."},
            ]},
        ])
        repeated_score = repeated._direct_association("musik", "berisik")
        single_score = single._direct_association("musik", "berisik")
        self.assertGreater(repeated_score, single_score)

    def test_overlap_konteks_memperhitungkan_bobot_fitur_bersama(self):
        engine = SemanticRelations([])
        engine.vectors = {
            "alpha": {"konteks_a": 2.0, "konteks_b": 1.0},
            "beta": {"konteks_a": 1.0, "konteks_c": 3.0},
        }
        overlap = engine._weighted_context_overlap("alpha", "beta")
        self.assertAlmostEqual(overlap, 1.0 / 6.0)
        self.assertAlmostEqual(
            overlap,
            engine._weighted_context_overlap("beta", "alpha"),
        )

    def test_satu_fitur_bersama_tidak_cukup_untuk_asosiasi_konteks(self):
        engine = SemanticRelations([])
        engine.vectors = {
            "alpha": {"fitur_bersama": 1.0, "fitur_khusus_a": 2.0},
            "beta": {"fitur_bersama": 1.0, "fitur_khusus_b": 2.0},
        }
        self.assertEqual(engine._context_similarity("alpha", "beta"), 0.0)

    def test_dua_fitur_bersama_dapat_menjadi_bukti_konteks(self):
        engine = SemanticRelations([])
        engine.vectors = {
            "alpha": {"bersama_a": 1.0, "bersama_b": 1.0},
            "beta": {"bersama_a": 1.0, "bersama_b": 1.0},
        }
        self.assertGreater(engine._context_similarity("alpha", "beta"), 0.0)

    def test_fitur_giliran_tetangga_tidak_dianggap_bukti_konteks(self):
        engine = SemanticRelations([])
        engine.vectors = {
            "alpha": {"prev:tetangga": 2.0, "next:keluarga": 1.0},
            "beta": {"prev:tetangga": 2.0, "next:keluarga": 1.0},
        }
        self.assertEqual(engine._context_similarity("alpha", "beta"), 0.0)
        self.assertEqual(engine._weighted_context_overlap("alpha", "beta"), 0.0)

    def test_fitur_tetangga_tidak_menggantikan_dua_konteks_lokal(self):
        engine = SemanticRelations([])
        engine.vectors = {
            "alpha": {
                "konteks_bersama": 1.0,
                "prev:tetangga": 2.0,
                "konteks_khusus_a": 1.0,
            },
            "beta": {
                "konteks_bersama": 1.0,
                "prev:tetangga": 2.0,
                "konteks_khusus_b": 1.0,
            },
        }
        self.assertEqual(engine._context_similarity("alpha", "beta"), 0.0)

    def test_tidak_mencampur_kata_jauh_di_dialog_yang_sama(self):
        engine = SemanticRelations([
            {"title": "A", "turns": [
                {"text": "Aku takut jatuh."},
                {"text": "Pegang tangan ini."},
                {"text": "Musik berisik terdengar dari halaman."},
            ]}
        ])
        related = engine.similar_terms("takut", limit=30)
        terms = {item["term"] for item in related}
        self.assertNotIn("berisik", terms)

    def test_kata_yang_tidak_dikenal_tidak_menghasilkan_asosiasi(self):
        engine = SemanticRelations([
            {"title": "Percakapan", "turns": [{"text": "Kakak dan adik berbicara."}]}
        ])
        self.assertEqual(engine.similar_terms("xyzqv"), [])


if __name__ == "__main__":
    unittest.main()
