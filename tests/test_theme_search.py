import json
import tempfile
import unittest
from pathlib import Path

from src.theme_search import ThemeSearch


class ThemeSearchTests(unittest.TestCase):
    def make_search(self, conversations):
        handle = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json", delete=False)
        try:
            json.dump({"format": "joni-dialog-memory", "conversations": conversations}, handle, ensure_ascii=False)
            handle.close()
            return ThemeSearch(handle.name)
        finally:
            Path(handle.name).unlink(missing_ok=True)

    def test_mengenali_tema_saudaradari_ungkapan_sehari_hari(self):
        search = self.make_search([])
        result = search.detect_themes("Kenapa adikku sering bertengkar denganku?")
        self.assertTrue(result)
        self.assertEqual(result[0]["theme"], "Saudara")

    def test_mengenali_tema_perdagangan(self):
        search = self.make_search([])
        result = search.detect_themes("Di mana saya bisa membeli sayuran dengan harga murah?")
        self.assertEqual(result[0]["theme"], "Perdagangan")

    def test_mencari_dialog_dari_tema_dan_konsep(self):
        search = self.make_search([
            {"id": 1, "title": "Dua saudara berbeda pendapat", "theme": "Saudara",
             "turns": [{"speaker": "A", "text": "Adik dan kakak sering cekcok."},
                       {"speaker": "B", "text": "Mereka perlu saling memahami dan berdamai."}]},
            {"id": 2, "title": "Belanja sayuran", "theme": "Perdagangan",
             "turns": [{"speaker": "A", "text": "Pembeli menanyakan harga sayuran di pasar."},
                       {"speaker": "B", "text": "Pedagang memberi harga yang murah."}]},
        ])
        results = search.search("Kenapa adikku sering bertengkar?", limit=2)
        self.assertTrue(results)
        self.assertEqual(results[0]["theme"], "Saudara")
        self.assertGreaterEqual(len(results[0]["turns"]), 2)

    def test_tidak_memakai_metadata_tema_sebagai_pengganti_isi(self):
        search = self.make_search([{
            "id": 1, "title": "Tanaman cabai", "theme": "Saudara",
            "turns": [{"speaker": "A", "text": "Tanaman cabai tumbuh subur."},
                      {"speaker": "B", "text": "Besok kita menyiram tanaman."}],
        }])
        self.assertEqual(search.search("Kenapa adikku sering bertengkar?"), [])

    def test_masalah_spesifik_mengungguli_dialog_lain_dalam_tema_yang_sama(self):
        search = self.make_search([
            {"id": 1, "title": "Persiapan kunjungan narasumber", "theme": "Sekolah",
             "turns": [{"speaker": "A", "text": "Guru menyiapkan kunjungan narasumber ke kelas."},
                       {"speaker": "B", "text": "Murid menyambut tamu sekolah."}]},
            {"id": 2, "title": "Murid cemas menghadapi ujian", "theme": "Sekolah",
             "turns": [{"speaker": "A", "text": "Seorang murid takut menghadapi ulangan."},
                       {"speaker": "B", "text": "Guru membantu murid menenangkan diri sebelum ujian."}]},
        ])
        results = search.search("Murid takut menghadapi ulangan minggu depan")
        self.assertEqual(results[0]["title"], "Murid cemas menghadapi ujian")
        self.assertIn("kecemasan_ujian", results[0]["matched_issues"])

    def test_tidak_menganggap_satu_kata_umum_sebagai_kecocokan_masalah(self):
        search = self.make_search([
            {"id": 1, "title": "Acara sekolah", "theme": "Sekolah",
             "turns": [{"speaker": "A", "text": "Murid membantu guru menyiapkan acara sekolah."}]},
        ])
        results = search.search("Murid takut menghadapi ulangan")
        self.assertEqual(results, [])

    def test_mencari_rencana_liburan_meski_dialog_disimpan_di_tema_keluarga(self):
        search = self.make_search([
            {"id": 1, "title": "Menentukan tujuan liburan", "theme": "Keluarga",
             "turns": [{"speaker": "A", "text": "Liburan sekolah nanti kita mau pergi ke mana?"},
                       {"speaker": "B", "text": "Kita bisa memilih pantai atau pegunungan."}]},
        ])
        results = search.search("Kami berencana bepergian bersama saat libur panjang")
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Menentukan tujuan liburan")
        self.assertIn("rencana_perjalanan", results[0]["matched_issues"])

    def test_mencari_olahraga_saat_hujan_lintas_tema(self):
        search = self.make_search([
            {"id": 1, "title": "Mengganti jadwal olahraga bersama", "theme": "Keluarga",
             "turns": [{"speaker": "A", "text": "Jadwal jalan pagi kita bentrok dengan kegiatanmu."},
                       {"speaker": "B", "text": "Kalau hujan bagaimana? Kita bisa bergerak di rumah."}]},
        ])
        results = search.search("Hujan deras membuat rencana olahraga pagi tertunda")
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Mengganti jadwal olahraga bersama")
        self.assertIn("cuaca_olahraga", results[0]["matched_issues"])

    def test_mencocokkan_tugas_mendadak_dengan_dialog_tugas_menumpuk(self):
        search = self.make_search([
            {"id": 1, "title": "Menghadapi tugas yang menumpuk", "theme": "Pekerjaan",
             "turns": [{"speaker": "A", "text": "Semua tugas datang bersamaan."},
                       {"speaker": "B", "text": "Kita tentukan yang paling mendesak."}]},
        ])
        results = search.search("Bagaimana menghadapi pimpinan yang memberi tugas mendadak?")
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Menghadapi tugas yang menumpuk")
        self.assertIn("tugas_mendadak", results[0]["matched_issues"])

    def test_pertanyaan_tanpa_tema_dikenal_tidak_mengarang_hasil(self):
        search = self.make_search([{
            "id": 1, "title": "Percakapan keluarga", "theme": "Keluarga",
            "turns": [{"speaker": "A", "text": "Ayah pulang."}, {"speaker": "B", "text": "Baik."}],
        }])
        self.assertEqual(search.search("zxqv blorpt krzzn"), [])


if __name__ == "__main__":
    unittest.main()
