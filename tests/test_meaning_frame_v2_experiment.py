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

    def test_pola_sederhana_dengan_pronomina(self):
        frame = parse_statement("Mereka bekerja.")
        self.assertEqual(frame.subject, "Mereka")
        self.assertEqual(frame.predicate, "bekerja")

    def test_pronomina_tanpa_penanda(self):
        for sentence, subject, predicate in (
            ("Aku lapar.", "Aku", "lapar"),
            ("Dia sakit.", "Dia", "sakit"),
            ("Kami pulang.", "Kami", "pulang"),
        ):
            with self.subTest(sentence=sentence):
                frame = parse_statement(sentence)
                self.assertEqual(frame.subject, subject)
                self.assertEqual(frame.predicate, predicate)

    def test_subjek_nomina_tanpa_penanda_ditolak(self):
        for sentence in (
            "Adik saya sakit.",
            "Ibu saya memasak.",
            "Anak tetangga bermain bola.",
            "Rumah itu besar.",
            "Hari ini ibu memasak.",
        ):
            with self.subTest(sentence=sentence):
                self.assertIsNone(parse_statement(sentence))

    def test_subjek_multi_kata_dengan_penanda(self):
        frame = parse_statement("Anak tetangga akan bermain bola.")
        self.assertEqual(frame.subject, "Anak tetangga")
        self.assertEqual(frame.aspect, "akan")
        self.assertEqual(frame.predicate, "bermain")
        self.assertEqual(frame.complement, "bola")

    def test_menolak_perintah(self):
        self.assertIsNone(parse_statement("Jangan ganggu aku."))

    def test_variasi_pernyataan_sehari_hari(self):
        cases = (
            ("Saya sudah makan.", "Saya", "makan", "sudah", "", False),
            ("Gue nggak ngerti.", "Gue", "ngerti", "", "", True),
            ("Kita mau ngobrol.", "Kita", "ngobrol", "", "mau", False),
            ("Anak itu sedang tidur.", "Anak itu", "tidur", "sedang", "", False),
            ("Adik saya tidak masuk sekolah.", "Adik saya", "masuk", "", "", True),
            ("Malam ini kami berkumpul.", "kami", "berkumpul", "", "", False),
            ("Aku sedih banget.", "Aku", "sedih", "", "", False),
            ("Dia takut.", "Dia", "takut", "", "", False),
        )
        for sentence, subject, predicate, aspect, modal, negated in cases:
            with self.subTest(sentence=sentence):
                frame = parse_statement(sentence)
                self.assertIsNotNone(frame)
                self.assertEqual(frame.subject, subject)
                self.assertEqual(frame.predicate, predicate)
                self.assertEqual(frame.aspect, aspect)
                self.assertEqual(frame.modal, modal)
                self.assertEqual(frame.negated, negated)

    def test_menolak_perintah_dan_fragmen_umum(self):
        for sentence in (
            "Tolong ambilkan air.",
            "Jangan pergi sekarang.",
            "Silakan duduk.",
            "Ayo kita makan.",
            "Yuk ngobrol.",
            "Selamat pagi.",
            "Capek banget.",
        ):
            with self.subTest(sentence=sentence):
                self.assertIsNone(parse_statement(sentence))

    def test_menolak_pertanyaan_dengan_dan_tanpa_tanda_tanya(self):
        for sentence in (
            "Kamu sedang apa?",
            "Kamu lagi apa",
            "Siapa nama kamu",
            "Apakah kamu sudah makan",
            "Kapan kamu pulang",
            "Kenapa dia diam",
            "Berapa harga tiket",
            "Bagaimana caranya",
        ):
            with self.subTest(sentence=sentence):
                self.assertIsNone(parse_statement(sentence))

    def test_menolak_ungkapan_santai_yang_bukan_pola_pernyataan(self):
        for sentence in (
            "Lagi apa",
            "Makasih ya",
            "Terima kasih",
            "Wah keren",
            "Aduh sakit",
            "Hehe lucu",
        ):
            with self.subTest(sentence=sentence):
                self.assertIsNone(parse_statement(sentence))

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

        for sentence in (
            "Kamu sedang apa?",
            "Kamu lagi apa",
            "Siapa nama kamu",
            "Kapan kamu pulang",
            "Kenapa dia diam",
            "Berapa harga tiket",
            "Bagaimana caranya",
        ):
            with self.subTest(sentence=sentence):
                self.assertIsNone(parse_statement(sentence))

    def test_menolak_ungkapan_santai_yang_bukan_pola_pernyataan(self):
        for sentence in (
            "Lagi apa",
            "Makasih ya",
            "Terima kasih",
            "Wah keren",
            "Aduh sakit",
            "Hehe lucu",
        ):
            with self.subTest(sentence=sentence):
                self.assertIsNone(parse_statement(sentence))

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
