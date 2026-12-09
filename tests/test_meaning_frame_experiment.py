import unittest

from src.meaning_frame_experiment import MeaningFrame, parse_simple_statement


class MeaningFrameExperimentTests(unittest.TestCase):
    def test_mengenali_aspek_modal_dan_pelengkap(self):
        frame = parse_simple_statement(
            "Aku belum bisa menghubungi kakakku hari ini."
        )
        self.assertEqual(
            frame,
            MeaningFrame(
                subject="Aku",
                predicate="menghubungi",
                complement="kakakku hari ini",
                aspect="belum",
                modal="bisa",
                source_text="Aku belum bisa menghubungi kakakku hari ini.",
            ),
        )

    def test_mengenali_negasi_dan_modal(self):
        frame = parse_simple_statement("Dia tidak mau pergi.")
        self.assertEqual(frame.subject, "Dia")
        self.assertEqual(frame.predicate, "pergi")
        self.assertEqual(frame.modal, "mau")
        self.assertTrue(frame.negated)

    def test_mengenali_aspek_dan_negasi(self):
        frame = parse_simple_statement("Aku tidak sedang makan.")
        self.assertEqual(frame.aspect, "sedang")
        self.assertTrue(frame.negated)
        self.assertEqual(frame.predicate, "makan")

    def test_mengenali_kalimat_sederhana_tanpa_penanda(self):
        frame = parse_simple_statement("Mereka bekerja.")
        self.assertEqual(frame.subject, "Mereka")
        self.assertEqual(frame.predicate, "bekerja")
        self.assertEqual(frame.complement, "")

    def test_menerima_predikat_adjektiva_sebagai_kepala_predikat(self):
        frame = parse_simple_statement("Aku capek.")
        self.assertEqual(frame.predicate, "capek")

    def test_menolak_pertanyaan(self):
        self.assertIsNone(parse_simple_statement("Kamu sedang apa?"))

    def test_menolak_input_kosong_atau_tidak_lengkap(self):
        self.assertIsNone(parse_simple_statement(""))
        self.assertIsNone(parse_simple_statement("Aku"))
        self.assertIsNone(parse_simple_statement("   "))

    def test_menolak_penanda_gramatikal_berulang(self):
        self.assertIsNone(parse_simple_statement("Aku belum sudah pergi"))
        self.assertIsNone(parse_simple_statement("Aku tidak nggak pergi"))
        self.assertIsNone(parse_simple_statement("Aku mau ingin pergi"))

    def test_menolak_pola_tanpa_kepala_predikat(self):
        self.assertIsNone(parse_simple_statement("Aku di rumah"))

    def test_menolak_input_bukan_teks(self):
        with self.assertRaises(TypeError):
            parse_simple_statement(None)


if __name__ == "__main__":
    unittest.main()
