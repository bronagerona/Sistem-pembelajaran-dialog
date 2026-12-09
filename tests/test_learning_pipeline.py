import unittest
from pathlib import Path

from scripts.belajar_dialog import build_index, parse_conversations, parse_pairs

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
        themed = parse_conversations(
            ROOT / "data/dialog_keluarga_alami_joni_batch6.txt", "Keluarga"
        )
        self.assertTrue(all(item["theme"] == "Keluarga" for item in themed))
        self.assertTrue(all(
            item["source_file"] == "dialog_keluarga_alami_joni_batch6.txt"
            for item in themed
        ))


    def test_batch14_mempertahankan_500_transkrip_unik_dan_lima_variasi(self):
        conversations = parse_conversations(
            ROOT / "data/dialog_istri_tetangga_ngerumpi_alami_joni_batch14.txt",
            "Tetangga",
        )
        self.assertEqual(len(conversations), 500)

        transcripts = {
            tuple(
                (
                    turn["speaker"].casefold(),
                    " ".join(turn["text"].casefold().split()),
                )
                for turn in item["turns"]
            )
            for item in conversations
        }
        self.assertEqual(
            len(transcripts),
            500,
            "Batch 14 tidak boleh memuat transkrip percakapan duplikat.",
        )

        topics = {}
        for item in conversations:
            topic, separator, variation = item["title"].partition(" — ")
            self.assertTrue(separator, item["title"])
            topics.setdefault(topic, set()).add(variation)

        self.assertEqual(len(topics), 100)
        self.assertTrue(all(len(variations) == 5 for variations in topics.values()))


    def test_batch30_memperluas_tema_yang_sudah_ada(self):
        batches = {
            "dialog_sekolah_alami_joni_batch30.txt": "Sekolah",
            "dialog_saudara_alami_joni_batch30.txt": "Saudara",
            "dialog_keluarga_alami_joni_batch30.txt": "Keluarga",
            "dialog_pekerjaan_alami_joni_batch30.txt": "Pekerjaan",
            "dialog_perdagangan_alami_joni_batch30.txt": "Perdagangan",
            "dialog_umum_alami_joni_batch30.txt": "Umum",
        }
        total = 0
        for filename, theme in batches.items():
            conversations = parse_conversations(ROOT / "data" / filename, theme)
            self.assertEqual(len(conversations), 3, filename)
            self.assertTrue(all(item["theme"] == theme for item in conversations))
            self.assertTrue(all(item["source_file"] == filename for item in conversations))
            self.assertTrue(all(len(item["turns"]) >= 6 for item in conversations))
            total += len(conversations)
        self.assertEqual(total, 18)

    def test_memori_hanya_membangun_konteks_percakapan_tema(self):
        pairs = [{"instruction": "Aku lapar", "response": "Sudah makan?"}]
        conversations = [{
            "id": 1,
            "title": "Makan malam",
            "theme": "Keluarga",
            "turns": [
                {"speaker": "Ibu", "text": "Makan malam sudah siap."},
                {"speaker": "Anak", "text": "Aku lapar."},
            ],
        }]
        memory = build_index(pairs, conversations)
        self.assertEqual(memory["stats"]["source_pairs"], 1)
        self.assertEqual(memory["stats"]["source_conversations"], 1)
        self.assertEqual(memory["stats"]["conversation_turns"], 2)
        self.assertEqual(memory["conversations"][0]["turns"], conversations[0]["turns"])
        self.assertNotIn("idf", memory)
        self.assertNotIn("examples", memory)
        self.assertNotIn("bm25", memory["method"].casefold())

    def test_memori_tidak_mengubah_urutan_giliran(self):
        conversations = [{
            "id": 1,
            "title": "Obrolan",
            "theme": "Umum",
            "turns": [
                {"speaker": "A", "text": "Halo."},
                {"speaker": "B", "text": "Hai."},
                {"speaker": "A", "text": "Apa kabar?"},
            ],
        }]
        memory = build_index([], conversations)
        self.assertEqual(memory["conversations"][0]["turns"], conversations[0]["turns"])

    def test_tema_tidak_dikenal_menghentikan_pembangunan_memori(self):
        with self.assertRaises(ValueError):
            build_index([], [{"theme": "Tema asing", "turns": []}])


if __name__ == "__main__":
    unittest.main()
