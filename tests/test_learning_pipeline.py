import json
import tempfile
import unittest
from pathlib import Path

from scripts.belajar_dialog import build_index, parse_conversations, parse_pairs
from scripts.korpus_inti import parse_core
from scripts.migrasi_korpus_inti import CONVERSATION_SOURCES
from src.theme_search import ThemeSearch

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "data/korpus_inti_joni.txt"


def load_corpus():
    if CORE.exists():
        return parse_core(CORE)
    pairs = parse_pairs(ROOT / "data/dialog_alami_joni_500.txt")
    conversations = []
    for filename, theme in CONVERSATION_SOURCES.items():
        conversations.extend(parse_conversations(ROOT / "data" / filename, theme))
    return pairs, conversations


class LearningPipelineTests(unittest.TestCase):
    def test_parser_korpus_inti_mempertahankan_metadata_dan_urutan(self):
        sample = """# KORPUS INTI JONI
# FORMAT: 1

# RECORD
# ID: P000001
# JENIS: PASANGAN
# TEMA: Umum
# SUMBER: pasangan_lama.txt
# JUDUL: Pasangan pertama

Instruction: Halo.
Response: Hai.

# RECORD
# ID: D000001
# JENIS: PERCAKAPAN
# TEMA: Keluarga
# SUMBER: dialog_keluarga.txt
# JUDUL: Obrolan keluarga

Ibu: Sudah makan?
Anak: Belum, Bu.
Ibu: Makan dulu, ya.
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "korpus_inti_joni.txt"
            path.write_text(sample, encoding="utf-8")
            pairs, conversations = parse_core(path)

        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["source_file"], "pasangan_lama.txt")
        self.assertEqual(len(conversations), 1)
        self.assertEqual(conversations[0]["theme"], "Keluarga")
        self.assertEqual(conversations[0]["source_file"], "dialog_keluarga.txt")
        self.assertEqual(
            conversations[0]["turns"],
            [
                {"speaker": "Ibu", "text": "Sudah makan?"},
                {"speaker": "Anak", "text": "Belum, Bu."},
                {"speaker": "Ibu", "text": "Makan dulu, ya."},
            ],
        )

    def test_seluruh_korpus_dapat_dibaca_dari_satu_sumber(self):
        pairs, conversations = load_corpus()
        self.assertGreaterEqual(len(pairs), 500)
        self.assertGreater(len(conversations), 0)
        self.assertTrue(all(len(item["turns"]) >= 2 for item in conversations))
        self.assertTrue(all(item.get("source_file") for item in conversations))

    def test_batch14_mempertahankan_500_transkrip_unik_dan_lima_variasi(self):
        _, all_conversations = load_corpus()
        conversations = [
            item for item in all_conversations
            if item["source_file"] == "dialog_istri_tetangga_ngerumpi_alami_joni_batch14.txt"
        ]
        self.assertEqual(len(conversations), 500)
        transcripts = {
            tuple((turn["speaker"].casefold(), " ".join(turn["text"].casefold().split()))
                  for turn in item["turns"])
            for item in conversations
        }
        self.assertEqual(len(transcripts), 500)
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
        _, all_conversations = load_corpus()
        total = 0
        for filename, theme in batches.items():
            conversations = [x for x in all_conversations if x["source_file"] == filename]
            self.assertEqual(len(conversations), 3, filename)
            self.assertTrue(all(item["theme"] == theme for item in conversations))
            self.assertTrue(all(len(item["turns"]) >= 6 for item in conversations))
            total += len(conversations)
        self.assertEqual(total, 18)

    def test_memori_hanya_membangun_konteks_percakapan_tema(self):
        pairs = [{"instruction": "Aku lapar", "response": "Sudah makan?"}]
        conversations = [{
            "id": 1, "title": "Makan malam", "theme": "Keluarga",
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

    def test_pasangan_lama_disimpan_dan_dicari_hanya_sebagai_konteks(self):
        pairs = [{
            "instruction": "Tetangga memutar musik keras malam hari",
            "response": "Warga membicarakan suara musik yang mengganggu",
            "theme": "Tetangga",
            "source_file": "pasangan_lama.txt",
            "record_id": "P000001",
        }]
        memory = build_index(pairs, [])
        self.assertEqual(len(memory["pair_contexts"]), 1)
        self.assertEqual(
            memory["pair_contexts"][0]["use"],
            "konteks_pengetahuan_bukan_jawaban",
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.json"
            path.write_text(json.dumps(memory, ensure_ascii=False), encoding="utf-8")
            search = ThemeSearch(path)
            results = search.search_pair_contexts(
                "Bagaimana menghadapi tetangga yang musiknya keras malam hari?"
            )
        self.assertTrue(results)
        self.assertEqual(results[0]["record_id"], "P000001")
        self.assertEqual(results[0]["use"], "konteks_pengetahuan_bukan_jawaban")
        self.assertIn("response_context", results[0])
        self.assertNotIn("answer", results[0])

    def test_memori_tidak_mengubah_urutan_giliran(self):
        conversations = [{
            "id": 1, "title": "Obrolan", "theme": "Umum",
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
