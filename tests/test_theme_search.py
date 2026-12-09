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

    def test_frasa_konsep_kakak_adik_memerlukan_kedua_unsur(self):
        from src.theme_search import THEMES, _concepts_for, _normalize

        satu_kata = _concepts_for(_normalize("Adik latihan sepak bola"), THEMES["Saudara"])
        frasa_lengkap = _concepts_for(_normalize("Kakak dan adik"), THEMES["Saudara"])

        self.assertNotIn(2, satu_kata)
        self.assertIn(2, frasa_lengkap)

    def test_mengenali_tema_perdagangan(self):
        search = self.make_search([])
        result = search.detect_themes("Di mana saya bisa membeli sayuran dengan harga murah?")
        self.assertEqual(result[0]["theme"], "Perdagangan")

    def test_mencari_dialog_dari_tema_dan_konsep(self):
        search = self.make_search([
            {"id": 1, "title": "Dua saudara berbeda pendapat", "theme": "Saudara",
             "turns": [{"speaker": "A", "text": "Adik dan kakak sering bertengkar karena salah paham."},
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
        self.assertEqual(results[0]["match_type"], "langsung")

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

    def test_menghubungkan_perselisihan_dengan_dialog_pertengkaran(self):
        search = self.make_search([
            {"id": 1, "title": "Pulang setelah bertengkar", "theme": "Saudara",
             "turns": [{"speaker": "A", "text": "Masih marah soal tadi pagi?"},
                       {"speaker": "B", "text": "Gue kesal karena lo pergi tanpa bilang."}]},
        ])
        results = search.search("Bagaimana supaya kakak dan adik tidak terus berselisih?")
        self.assertTrue(results)
        self.assertIn("perselisihan_kakak_adik", results[0]["matched_issues"])

    def test_menghubungkan_kerja_sama_dengan_salah_paham_rekan(self):
        search = self.make_search([
            {"id": 1, "title": "Menyelesaikan salah paham", "theme": "Pekerjaan",
             "turns": [{"speaker": "A", "text": "Gue dengar lo kesal karena tugas dialihkan."},
                       {"speaker": "B", "text": "Seandainya dijelaskan dari awal, gue nggak akan salah paham."}]},
        ])
        results = search.search("Aku kesulitan bekerja sama dengan kolega di kantor")
        self.assertTrue(results)
        self.assertIn("kerja_sama_kolega", results[0]["matched_issues"])

    def test_mencocokkan_materi_dengan_dialog_tidak_paham_pelajaran(self):
        search = self.make_search([
            {"id": 1, "title": "Tidak paham pelajaran", "theme": "Sekolah",
             "turns": [{"speaker": "A", "text": "Bagian tentang gaya gesek masih membingungkan."}]},
        ])
        results = search.search("Bagaimana membantu anak memahami materi yang diajarkan wali kelas?")
        self.assertTrue(results)
        self.assertIn("kesulitan_memahami_pelajaran", results[0]["matched_issues"])

    def test_mencocokkan_potongan_dengan_pembelian_banyak(self):
        search = self.make_search([
            {"id": 1, "title": "Meminta potongan harga karena membeli banyak", "theme": "Perdagangan",
             "turns": [{"speaker": "A", "text": "Saya ambil lima belas kilogram pisang."},
                       {"speaker": "B", "text": "Kalau sebanyak itu saya bisa kurangi lima ribu."}]},
        ])
        results = search.search("Apakah pedagang bisa memberi potongan jika membeli banyak?")
        self.assertTrue(results)
        self.assertIn("diskon_pembelian_banyak", results[0]["matched_issues"])

    def test_hasil_berkaitan_dibedakan_dari_kecocokan_langsung(self):
        search = self.make_search([
            {"id": 1, "title": "Murid membantu guru menyiapkan acara sekolah", "theme": "Sekolah",
             "turns": [{"speaker": "A", "text": "Murid membantu guru menyiapkan acara sekolah."},
                       {"speaker": "B", "text": "Mereka bekerja bersama di kelas."}]},
        ])
        results = search.search("Apa kegiatan murid bersama guru di sekolah?")
        self.assertTrue(results)
        self.assertEqual(results[0]["match_type"], "berkaitan")
        self.assertEqual(results[0]["matched_issues"], [])

    def test_dialog_satu_tema_tetapi_tanpa_bukti_isi_ditolak(self):
        search = self.make_search([
            {"id": 1, "title": "Adik latihan sepak bola", "theme": "Saudara",
             "turns": [{"speaker": "A", "text": "Adik berangkat latihan sepak bola sore ini."},
                       {"speaker": "B", "text": "Semoga latihannya lancar."}]},
        ])
        results = search.search("Kenapa adikku tersinggung ketika aku menasihatinya?")
        self.assertEqual(results, [])

    def test_pertanyaan_tanpa_tema_dikenal_tidak_mengarang_hasil(self):
        search = self.make_search([{
            "id": 1, "title": "Percakapan keluarga", "theme": "Keluarga",
            "turns": [{"speaker": "A", "text": "Ayah pulang."}, {"speaker": "B", "text": "Baik."}],
        }])
        self.assertEqual(search.search("zxqv blorpt krzzn"), [])


    def test_parafrasa_perselisihan_saudara_dengan_ungkapan_berbeda(self):
        search = self.make_search([
            {"id": 1, "title": "Kakak dan adik bertengkar", "theme": "Saudara",
             "turns": [{"speaker": "A", "text": "Kakak dan adik cekcok sejak pagi."},
                       {"speaker": "B", "text": "Mereka ingin kembali akur dan saling memahami."}]},
        ])
        results = search.search("Gimana biar mereka akur lagi setelah sering cekcok?")
        self.assertTrue(results)
        self.assertEqual(results[0]["match_type"], "langsung")
        self.assertIn("perselisihan_kakak_adik", results[0]["matched_issues"])

    def test_parafrasa_gangguan_musik_tetangga(self):
        search = self.make_search([
            {"id": 1, "title": "Suara musik terlalu keras", "theme": "Tetangga",
             "turns": [{"speaker": "A", "text": "Musik dari rumah sebelah terdengar sampai larut malam."},
                       {"speaker": "B", "text": "Coba sampaikan baik-baik agar volumenya dikecilkan."}]},
        ])
        results = search.search("Musiknya terlalu keras sampai mengganggu waktu istirahat malam")
        self.assertTrue(results)
        self.assertEqual(results[0]["match_type"], "langsung")
        self.assertIn("gangguan_kebisingan", results[0]["matched_issues"])

    def test_parafrasa_keseimbangan_kantor_dan_pengasuhan(self):
        search = self.make_search([
            {"id": 1, "title": "Mengurus anak sambil bekerja", "theme": "Keluarga",
             "turns": [{"speaker": "A", "text": "Aku harus mengurus anak sambil bekerja dari rumah."},
                       {"speaker": "B", "text": "Kita perlu membagi waktu antara pekerjaan dan keluarga."}]},
        ])
        results = search.search("Sulit menyeimbangkan tuntutan kantor dengan mengasuh anak")
        self.assertTrue(results)
        self.assertEqual(results[0]["match_type"], "langsung")
        self.assertIn("waktu_anak_pekerjaan", results[0]["matched_issues"])


    def test_parafrasa_korpus_menghitung_dialog_dengan_isu_yang_sama(self):
        from scripts.evaluasi_parafrasa_korpus import evaluate_case

        class FakeEngine:
            conversations = [{}, {}, {}]

            def detect_themes(self, query):
                return [{"theme": "Saudara", "matched_issues": ["perselisihan_kakak_adik"]}]

            def search(self, query, limit=5):
                return [
                    {"theme": "Saudara", "title": "Pulang setelah bertengkar",
                     "matched_issues": ["perselisihan_kakak_adik"], "match_type": "langsung"},
                    {"theme": "Saudara", "title": "Belajar bersama",
                     "matched_issues": [], "match_type": "berkaitan"},
                ]

        case = {
            "theme": "Saudara",
            "issue": "perselisihan_kakak_adik",
            "query": "Gimana biar mereka akur lagi setelah sering cekcok?",
        }
        outcome = evaluate_case(FakeEngine(), case)
        self.assertTrue(outcome["detected_issue"])
        self.assertEqual(len(outcome["matching_results"]), 1)
        self.assertEqual(outcome["matching_results"][0]["title"], "Pulang setelah bertengkar")


    def test_parafrasa_diam_setelah_adu_mulut_menemukan_dialog_batch30(self):
        search = self.make_search([
            {"id": 1, "title": "Saling diam setelah bertengkar", "theme": "Saudara",
             "turns": [{"speaker": "A", "text": "Kakak dan adik masih saling diam sejak kemarin."},
                       {"speaker": "B", "text": "Mereka akhirnya membicarakan penyebab adu mulut itu."}]},
        ])
        results = search.search("Kakak dan adik tidak bicara usai perselisihan")
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Saling diam setelah bertengkar")
        self.assertEqual(results[0]["match_type"], "langsung")
        self.assertIn("perselisihan_kakak_adik", results[0]["matched_issues"])

    def test_parafrasa_waktu_bersama_keluarga_menemukan_dialog_batch30(self):
        search = self.make_search([
            {"id": 1, "title": "Mencari waktu bersama di akhir pekan", "theme": "Keluarga",
             "turns": [{"speaker": "A", "text": "Pekerjaan sedang padat dan kami merasa kehilangan waktu bersama."},
                       {"speaker": "B", "text": "Kita perlu menyediakan waktu khusus untuk anak-anak."}]},
        ])
        results = search.search(
            "Orang tua jarang punya waktu bersama anak karena Ayah sering pulang terlambat dari pekerjaan"
        )
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Mencari waktu bersama di akhir pekan")
        self.assertEqual(results[0]["match_type"], "langsung")
        self.assertIn("waktu_anak_pekerjaan", results[0]["matched_issues"])


    def test_parafrasa_diam_setelah_adu_mulut_ditemukan_melalui_konsep(self):
        search = self.make_search([
            {"id": 1, "title": "Pulang setelah bertengkar", "theme": "Saudara",
             "turns": [{"speaker": "A", "text": "Kakak dan adik masih saling diam sejak kemarin."},
                       {"speaker": "B", "text": "Mereka akhirnya membicarakan penyebab adu mulut itu."}]},
        ])
        results = search.search("Kakak dan adik masih saling diam sejak adu mulut kemarin")
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Pulang setelah bertengkar")
        self.assertEqual(results[0]["match_type"], "berkaitan")

    def test_dua_konsep_serupa_dapat_mengatasi_perbedaan_kosakata(self):
        search = self.make_search([
            {"id": 1, "title": "Suara musik terlalu keras", "theme": "Tetangga",
             "turns": [{"speaker": "A", "text": "Musik dari rumah sebelah terdengar sampai larut malam."},
                       {"speaker": "B", "text": "Coba sampaikan baik-baik agar volumenya dikecilkan."}]},
        ])
        results = search.search("Suara dari rumah sebelah mengusik ketenangan warga pada malam hari")
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Suara musik terlalu keras")
        self.assertEqual(results[0]["match_type"], "berkaitan")

    def test_satu_konsep_tetap_memerlukan_bukti_istilah(self):
        search = self.make_search([
            {"id": 1, "title": "Memilih topik skripsi", "theme": "Kampus",
             "turns": [{"speaker": "A", "text": "Mahasiswa sedang mencari topik skripsi."},
                       {"speaker": "B", "text": "Pilih penelitian yang menarik."}]},
        ])
        results = search.search("Mahasiswa mencari gagasan untuk penelitian akhir")
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Memilih topik skripsi")
        self.assertEqual(results[0]["match_type"], "berkaitan")

    def test_tema_sama_tanpa_kecocokan_konsep_tetap_ditolak(self):
        search = self.make_search([
            {"id": 1, "title": "Pengumuman lomba sains", "theme": "Sekolah",
             "turns": [{"speaker": "A", "text": "Sekolah mengadakan lomba sains."},
                       {"speaker": "B", "text": "Murid mendaftar sebelum Jumat."}]},
        ])
        results = search.search("Siswa merasa cemas saat menghadapi tes di kelas")
        self.assertEqual(results, [])

if __name__ == "__main__":
    unittest.main()
