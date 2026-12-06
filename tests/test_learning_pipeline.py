import json
import tempfile
import unittest
from pathlib import Path

from scripts.belajar_dialog import build_index, parse_conversations, parse_pairs
from src.dialog_retriever import DialogRetriever


ROOT = Path(__file__).resolve().parents[1]


def make_retriever(conversations):
    """Buat memori kecil agar tes retrieval tidak berubah saat korpus bertambah."""
    memory = build_index([], conversations)
    temporary = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", suffix=".json", delete=False
    )
    try:
        json.dump(memory, temporary, ensure_ascii=False)
        temporary.close()
        return DialogRetriever(temporary.name)
    finally:
        Path(temporary.name).unlink(missing_ok=True)


class LearningPipelineTests(unittest.TestCase):
    def test_korpus_pasangan_dan_percakapan_dapat_dibaca(self):
        pairs = parse_pairs(ROOT / "data/dialog_alami_joni_500.txt")
        conversations = parse_conversations(
            ROOT / "data/dialog_keluarga_alami_joni_batch6.txt"
        )
        self.assertGreaterEqual(len(pairs), 500)
        self.assertGreater(len(conversations), 0)
        self.assertTrue(all(len(item["turns"]) >= 2 for item in conversations))
        themed = parse_conversations(
            ROOT / "data/dialog_keluarga_alami_joni_batch6.txt", "Keluarga"
        )
        self.assertTrue(all(item["theme"] == "Keluarga" for item in themed))
        self.assertTrue(all(
            item["source_file"] == "dialog_keluarga_alami_joni_batch6.txt"
            for item in themed
        ))

    def test_index_mempertahankan_percakapan_multi_giliran(self):
        pairs = [{"instruction": "Aku lapar", "response": "Sudah makan?"}]
        conversations = [{
            "id": 1,
            "title": "Makan malam",
            "turns": [
                {"speaker": "Ibu", "text": "Makan malam sudah siap."},
                {"speaker": "Anak", "text": "Aku lapar."},
            ],
        }]
        memory = build_index(pairs, conversations)
        self.assertEqual(memory["stats"]["source_conversations"], 1)
        self.assertEqual(memory["stats"]["conversation_turns"], 2)
        self.assertEqual(memory["conversations"][0]["turns"], conversations[0]["turns"])

    def test_tema_disimpan_sebagai_metadata_dan_dipakai_bm25(self):
        retriever = make_retriever([
            {
                "id": 1,
                "title": "Percakapan di pasar",
                "theme": "Perdagangan",
                "theme_terms": "pasar jual beli penjual pembeli harga tawar menawar",
                "turns": [
                    {"speaker": "A", "text": "Penjual membawa barang ke pasar."},
                    {"speaker": "B", "text": "Pembeli menanyakan harga barang."},
                ],
            },
            {
                "id": 2,
                "title": "Percakapan umum",
                "theme": "Umum",
                "theme_terms": "percakapan umum kegiatan sehari hari beragam topik",
                "turns": [
                    {"speaker": "A", "text": "Penjual membawa barang ke pasar."},
                    {"speaker": "B", "text": "Pembeli menanyakan harga barang."},
                ],
            },
        ])
        results = retriever.search_conversations(
            "pasar penjual pembeli harga barang", limit=2
        )
        self.assertTrue(results)
        self.assertEqual(results[0]["theme"], "Perdagangan")
        self.assertGreater(results[0]["theme_match"], 0)
        self.assertGreater(results[0]["content_score"], 0)

    def test_metadata_tema_tidak_membuat_kecocokan_konten_palsu(self):
        retriever = make_retriever([{
            "id": 1,
            "title": "Percakapan tentang tanaman",
            "theme": "Perdagangan",
            "theme_terms": "pasar jual beli penjual pembeli harga tawar menawar",
            "turns": [
                {"speaker": "A", "text": "Tanaman cabai tumbuh subur."},
                {"speaker": "B", "text": "Besok kita menyiram tanaman."},
            ],
        }])
        results = retriever.search_conversations(
            "pasar penjual pembeli harga barang", limit=3
        )
        self.assertEqual(results, [])

    def test_retriever_mengembalikan_konteks_percakapan_utuh(self):
        retriever = make_retriever([{
            "id": 1,
            "title": "Raka sarapan pagi",
            "turns": [
                {"speaker": "Ibu", "text": "Raka, sarapan pagi sudah siap."},
                {"speaker": "Raka", "text": "Aku segera makan nasi goreng."},
            ],
        }])
        results = retriever.search_conversations("Raka sarapan pagi", limit=1)
        self.assertTrue(results)
        self.assertGreaterEqual(len(results[0]["turns"]), 2)
        self.assertTrue(any(
            "sarapan" in turn["text"].casefold()
            for turn in results[0]["turns"]
        ))

    def test_teks_tanpa_kecocokan_tidak_menghasilkan_hasil(self):
        retriever = make_retriever([{
            "id": 1,
            "title": "Percakapan di kebun",
            "turns": [
                {"speaker": "A", "text": "Tanaman cabai perlu disiram."},
                {"speaker": "B", "text": "Besok aku membawa pupuk."},
            ],
        }])
        query = "zxqv blorpt krzzn 847261"
        self.assertEqual(retriever.search(query), [])
        self.assertEqual(retriever.search_conversations(query), [])

    def test_konteks_dengan_dua_kata_kebetulan_ditolak(self):
        retriever = make_retriever([{
            "id": 1,
            "title": "Membicarakan urusan rumah",
            "turns": [
                {"speaker": "A", "text": "Suami meninggal dalam cerita itu."},
                {"speaker": "B", "text": "Kami sedang membahas halaman rumah."},
            ],
        }])
        results = retriever.search_conversations(
            "Saya merasa kesepian sejak suami meninggal", limit=3
        )
        self.assertEqual(results, [])

    def test_percakapan_dengan_beberapa_kata_kunci_ditemukan(self):
        retriever = make_retriever([
            {
                "id": 1,
                "title": "Menghadapi tetangga yang memutar musik saat bayi tidur",
                "turns": [
                    {"speaker": "A", "text": "Tetangga memutar musik keras sampai malam."},
                    {"speaker": "B", "text": "Aku akan bicara baik-baik agar volumenya dikecilkan."},
                ],
            },
            {
                "id": 2,
                "title": "Membahas jadwal belanja",
                "turns": [
                    {"speaker": "A", "text": "Besok kita belanja sayuran di pasar."},
                    {"speaker": "B", "text": "Jangan lupa membawa tas kain."},
                ],
            },
        ])
        results = retriever.search_conversations(
            "Tetangga memutar musik terlalu keras malam hari", limit=3
        )
        self.assertTrue(results)
        self.assertEqual(
            results[0]["title"],
            "Menghadapi tetangga yang memutar musik saat bayi tidur",
        )

    def test_kedekatan_kata_menaikkan_skor_dokumen(self):
        from src.dialog_retriever import _tokens

        query_tokens = _tokens("apel pisang mangga")
        close_document = ["apel", "pisang", "mangga"] + ["pengisi"] * 17
        far_document = (
            ["apel"] + ["pengisi"] * 8 + ["pisang"]
            + ["pengisi"] * 9 + ["mangga"]
        )
        idf = {"apel": 1.2, "pisang": 1.2, "mangga": 1.2}
        close_score = DialogRetriever._score(
            query_tokens, close_document, idf, 2, 20
        )
        far_score = DialogRetriever._score(
            query_tokens, far_document, idf, 2, 20
        )
        self.assertGreater(close_score, far_score)

    def test_bonus_kedekatan_tidak_mengabaikan_ambang_kecocokan(self):
        from src.dialog_retriever import _tokens

        score = DialogRetriever._score(
            _tokens("apel pisang mangga jeruk"),
            ["apel", "pisang"] + ["pengisi"] * 8,
            {"apel": 1.0, "pisang": 1.0},
            1,
            10,
        )
        self.assertEqual(score, 0.0)

    def test_stemming_tidak_memotong_kata_bertemu(self):
        from src.dialog_retriever import _tokens

        self.assertIn("temu", _tokens("bertemu"))
        self.assertNotIn("berte", _tokens("bertemu"))

    def test_konteks_umum_dengan_cakupan_kueri_rendah_ditolak(self):
        retriever = make_retriever([{
            "id": 1,
            "title": "Tanaman dan musim hujan",
            "turns": [
                {"speaker": "A", "text": "Tanaman tumbuh saat musim hujan."},
                {"speaker": "B", "text": "Petani memeriksa sawah setelah hujan."},
            ],
        }])
        results = retriever.search_conversations(
            "Bagaimana merawat tanaman anggrek hias dengan pupuk khusus saat musim hujan?", limit=3
        )
        self.assertEqual(results, [])

    def test_variasi_imbuhan_masih_menemukan_topik_skripsi(self):
        retriever = make_retriever([{
            "id": 1,
            "title": "Penyusunan skripsi dan bimbingan dosen",
            "turns": [
                {"speaker": "A", "text": "Mahasiswa menyusun skripsi untuk tugas akhir."},
                {"speaker": "B", "text": "Ia bertemu dosen pembimbing setiap pekan."},
            ],
        }])
        results = retriever.search_conversations(
            "Mahasiswa menyusun skripsi dan bertemu dosen pembimbing", limit=1
        )
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Penyusunan skripsi dan bimbingan dosen")

    def test_retriever_tidak_menyediakan_jawaban_template(self):
        retriever = make_retriever([])
        self.assertFalse(hasattr(retriever, "answer"))


if __name__ == "__main__":
    unittest.main()
