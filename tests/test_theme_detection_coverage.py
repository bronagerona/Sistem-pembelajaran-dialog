import unittest

from src.theme_search import ThemeSearch


class ThemeDetectionCoverageTests(unittest.TestCase):
    def test_delapan_tema_dikenali_dari_pertanyaan_alami(self):
        engine = object.__new__(ThemeSearch)
        cases = {
            "Saudara": "Kenapa adikku gampang tersinggung kalau aku menasihatinya?",
            "Keluarga": "Bagaimana membicarakan masalah rumah tangga dengan pasangan?",
            "Tetangga": "Apa cara baik menegur warga yang sering membuat kebisingan?",
            "Pekerjaan": "Bagaimana menghadapi pimpinan yang memberi tugas mendadak?",
            "Sekolah": "Murid itu takut menghadapi ulangan minggu depan",
            "Kampus": "Mahasiswi bingung menentukan topik penelitian untuk tugas akhir",
            "Perdagangan": "Apakah pedagang bisa memberi potongan jika membeli banyak?",
            "Umum": "Hujan deras membuat rencana olahraga pagi tertunda",
        }
        for expected, query in cases.items():
            with self.subTest(theme=expected):
                detected = engine.detect_themes(query)
                self.assertTrue(detected)
                self.assertEqual(detected[0]["theme"], expected)


if __name__ == "__main__":
    unittest.main()
