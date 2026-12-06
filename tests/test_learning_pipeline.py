import json
import tempfile
import unittest
from pathlib import Path

from scripts.belajar_dialog import build_index, parse_conversations, parse_pairs
from src.dialog_retriever import DialogRetriever
from src.neural_mini import NeuralMini, train_neural_mini


ROOT = Path(__file__).resolve().parents[1]


class LearningPipelineTests(unittest.TestCase):
    def test_korpus_pasangan_dan_percakapan_dapat_dibaca(self):
        pairs = parse_pairs(ROOT / "data/dialog_alami_joni_500.txt")
        conversations = parse_conversations(
            ROOT / "data/dialog_keluarga_alami_joni_batch6.txt"
        )
        self.assertGreaterEqual(len(pairs), 500)
        self.assertGreater(len(conversations), 0)
        self.assertTrue(all(len(item["turns"]) >= 2 for item in conversations))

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
        self.assertEqual(memory["format"], "joni-neural-memory")
        self.assertEqual(memory["knowledge"]["stats"]["source_conversations"], 1)
        self.assertEqual(memory["knowledge"]["stats"]["conversation_turns"], 2)
        self.assertEqual(memory["knowledge"]["conversations"][0]["turns"], conversations[0]["turns"])
        self.assertEqual(memory["model"]["format"], "joni-neural-mini")

    def test_retriever_mengembalikan_konteks_percakapan_utuh(self):
        retriever = DialogRetriever(ROOT / "data/pengetahuan_dialog.json")
        results = retriever.search_conversations("Raka sarapan pagi", limit=1)
        self.assertTrue(results)
        self.assertGreaterEqual(len(results[0]["turns"]), 2)
        self.assertTrue(any(
            "sarapan" in turn["text"].casefold()
            for turn in results[0]["turns"]
        ))

    def test_teks_tanpa_kecocokan_tidak_menghasilkan_hasil(self):
        retriever = DialogRetriever(ROOT / "data/pengetahuan_dialog.json")
        query = "zxqv blorpt krzzn 847261"
        self.assertEqual(retriever.search(query), [])
        self.assertEqual(retriever.search_conversations(query), [])

    def test_konteks_dengan_satu_kata_kebetulan_ditolak(self):
        retriever = DialogRetriever(ROOT / "data/pengetahuan_dialog.json")
        # Kata "meninggal" muncul dalam konteks lain, tetapi bukan konteks duka.
        results = retriever.search_conversations(
            "Saya merasa kesepian sejak suami meninggal", limit=3
        )
        self.assertEqual(results, [])

    def test_percakapan_dengan_beberapa_kata_kunci_ditemukan(self):
        retriever = DialogRetriever(ROOT / "data/pengetahuan_dialog.json")
        results = retriever.search_conversations(
            "Tetangga memutar musik terlalu keras malam hari", limit=3
        )
        self.assertTrue(results)
        self.assertEqual(results[0]["title"], "Menghadapi tetangga yang memutar musik saat bayi tidur")

    def test_neural_mini_membangun_embedding_ringan_dari_korpus(self):
        texts = [
            "Ibu merasa sedih setelah kehilangan pasangan dan rumah terasa sepi",
            "Perasaan sedih muncul karena kehilangan orang yang dicintai",
            "Anak bermain bola di halaman rumah bersama teman",
        ]
        model = train_neural_mini(texts, epochs=1)
        self.assertEqual(model["format"], "joni-neural-mini")
        self.assertGreater(model["stats"]["vocabulary_size"], 1)
        neural = NeuralMini(model)
        self.assertGreater(neural.similarity(texts[0], texts[0]), 0.99)

    def test_retriever_menyediakan_pencarian_neural_terpisah_dari_bm25(self):
        pairs = [
            {"instruction": "Saya merasa sedih setelah kehilangan pasangan", "response": "Saya merasa sedih dan rumah terasa sepi."},
            {"instruction": "Anak bermain bola di halaman", "response": "Temannya ikut bermain."},
        ]
        memory = build_index(pairs)
        with tempfile.TemporaryDirectory() as directory:
            memory_path = Path(directory) / "memory.json"
            memory_path.write_text(json.dumps(memory, ensure_ascii=False), encoding="utf-8")
            retriever = DialogRetriever(memory_path)
            self.assertTrue(retriever.search_semantic("sedih kehilangan"))
            self.assertTrue(retriever.search("sedih kehilangan"))
            self.assertFalse(hasattr(retriever, "answer"))

    def test_neural_mini_menyimpan_kata_langka_dan_frekuensinya(self):
        model = train_neural_mini([
            "qzxvunik kataumum konteks",
            "kataumum konteks lain",
        ], epochs=1)
        self.assertIn("qzxvunik", model["embeddings"])
        self.assertEqual(model["word_counts"]["qzxvunik"], 1)
        self.assertTrue(NeuralMini(model).vector("qzxvunik"))

    def test_retriever_tidak_menyediakan_jawaban_template(self):
        retriever = DialogRetriever(ROOT / "data/pengetahuan_dialog.json")
        self.assertFalse(hasattr(retriever, "answer"))


if __name__ == "__main__":
    unittest.main()
