import unittest

from src.grammar_experiment import ClauseFrame, realize_clause


class GrammarExperimentTests(unittest.TestCase):
    def test_menyusun_subjek_predikat_objek_dan_keterangan(self):
        frame = ClauseFrame(
            subject="aku",
            predicate="membaca",
            object="buku",
            adjuncts=("di rumah", "malam ini"),
        )
        self.assertEqual(
            realize_clause(frame),
            "Aku membaca buku di rumah malam ini.",
        )

    def test_menyusun_aspek_dan_modal(self):
        frame = ClauseFrame(
            subject="aku",
            aspect="belum",
            modal="bisa",
            predicate="menghubungi",
            object="kakakku",
            adjuncts=("hari ini",),
        )
        self.assertEqual(
            realize_clause(frame),
            "Aku belum bisa menghubungi kakakku hari ini.",
        )

    def test_menyusun_negasi_sebelum_modal(self):
        frame = ClauseFrame(
            subject="dia",
            negated=True,
            modal="ingin",
            predicate="pergi",
        )
        self.assertEqual(realize_clause(frame), "Dia tidak ingin pergi.")

    def test_menolak_aspek_yang_tidak_dikenal(self):
        with self.assertRaises(ValueError):
            realize_clause(ClauseFrame(
                subject="aku", predicate="datang", aspect="barangkali"
            ))

    def test_menolak_subjek_kosong(self):
        with self.assertRaises(ValueError):
            realize_clause(ClauseFrame(subject=" ", predicate="datang"))

    def test_menolak_frame_bukan_tipe_yang_diharapkan(self):
        with self.assertRaises(TypeError):
            realize_clause("Aku datang")


if __name__ == "__main__":
    unittest.main()
