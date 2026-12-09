import unittest

from src.meaning_frame_v2_experiment import MeaningFrame, parse_statement


class MeaningFrameV2Tests(unittest.TestCase):
    def test_subjek_multi_kata(self):
        frame = parse_statement("Adik saya sedang sakit.")
        self.assertEqual(frame.subject, "Adik saya")
        self.assertEqual(frame.aspect, "sedang")
        self.assertEqual(frame.predicate, "sakit")

    def test_keterangan_waktu_di_awal(self):
        frame = parse_statement("Besok aku akan datang.")
        self.assertEqual(frame.time_context, "Besok")
        self.assertEqual(frame.subject, "aku")
        self.assertEqual(frame.aspect, "akan")
        self.assertEqual(frame.predicate, "datang")

    def test_bentuk_santai_lagi(self):
        frame = parse_statement("Aku lagi belajar.")
        self.assertEqual(frame.subject, "Aku")
        self.assertEqual(frame.aspect, "lagi")
        self.assertEqual(frame.predicate, "belajar")

    def test_penanda_negasi_modal(self):
        frame = parse_statement("Dia tidak mau pergi.")
        self.assertEqual(frame.subject, "Dia")
        self.assertTrue(frame.negated)
        self.assertEqual(frame.modal, "mau")
        self.assertEqual(frame.predicate, "pergi")

    def test_aspek_negasi_dan_modal(self):
        frame = parse_statement("Aku belum bisa menghubungi kakakku hari ini.")
        self.assertEqual(frame.aspect, "belum")
        self.assertEqual(frame.modal, "bisa")
        self.assertEqual(frame.predicate, "menghubungi")
        self.assertEqual(frame.complement, "kakakku hari ini")

    def test_keterangan_waktu_multi_kata(self):
        frame = parse_statement("Hari ini mereka sedang bekerja.")
        self.assertEqual(frame.time_context, "Hari ini")
        self.assertEqual(frame.subject, "mereka")
        self.assertEqual(frame.predicate, "bekerja")

    def test_pola_sederhana(self):
        frame = parse_statement("Mereka bekerja.")
        self.assertEqual(frame.subject, "Mereka")
        self.assertEqual(frame.predicate, "bekerja")

    def test_menolak_perintah(self):
        self.assertIsNone(parse_statement("Jangan ganggu aku."))

    def test_menolak_pertanyaan(self):
        self.assertIsNone(parse_statement("Kamu sedang apa?"))

    def test_tidak_mengarang_batas_subjek_multi_kata(self):
        # Tanpa penanda, parser belum dapat memastikan batas frasa subjek.
        frame = parse_statement("Adik saya sakit.")
        self.assertEqual(frame.subject, "Adik")
        self.assertEqual(frame.predicate, "saya")

    def test_menolak_penanda_berulang(self):
        self.assertIsNone(parse_statement("Aku belum sudah pergi"))
        self.assertIsNone(parse_statement("Aku tidak nggak pergi"))

    def test_menolak_input_tidak_lengkap(self):
        self.assertIsNone(parse_statement(""))
        self.assertIsNone(parse_statement("Aku"))

    def test_menolak_input_bukan_teks(self):
        with self.assertRaises(TypeError):
            parse_statement(None)


if __name__ == "__main__":
    unittest.main()
