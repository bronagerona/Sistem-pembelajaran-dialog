import json
import tempfile
import unittest
from pathlib import Path

from scripts.konversi_dataset_gemma import (
    JONI_PERSONA,
    load_conversations,
    prepare_review_corpus,
    review_record,
    split_conversations,
)


def sample_conversation(number):
    return {
        "id": number,
        "title": f"Topik {number}",
        "theme": "Umum",
        "source_file": "sample.txt",
        "turns": [
            {"speaker": "Ayu", "text": f"Hari ini aku capek, {number}."},
            {"speaker": "Bima", "text": f"Kenapa? Ada masalah? {number}"},
            {"speaker": "Ayu", "text": f"Pekerjaanku sedang banyak, {number}."},
        ],
    }


class GemmaDatasetConversionTests(unittest.TestCase):
    def test_persona_joni_adalah_ai_jagoan_parser(self):
        self.assertIn("Joni si Jagoan Parser", JONI_PERSONA)
        self.assertIn("AI percakapan", JONI_PERSONA)
        self.assertIn("satu pengguna", JONI_PERSONA)
        self.assertIn("tidak mengaku sebagai manusia", JONI_PERSONA)

    def test_dialog_sumber_dipertahankan_tanpa_pemetaan_role_palsu(self):
        record = review_record(sample_conversation(1))
        self.assertEqual(record["title"], "Topik 1")
        self.assertEqual(record["turns"][0]["speaker"], "Ayu")
        self.assertEqual(record["turns"][1]["speaker"], "Bima")
        self.assertNotIn("messages", record)
        self.assertNotIn("assistant", record)
        self.assertNotIn("user", record)

    def test_pemisahan_deterministik_per_percakapan(self):
        conversations = [sample_conversation(i) for i in range(1, 11)]
        train_a, validation_a = split_conversations(conversations, 0.2, 17)
        train_b, validation_b = split_conversations(conversations, 0.2, 17)
        self.assertEqual([x["id"] for x in train_a], [x["id"] for x in train_b])
        self.assertEqual([x["id"] for x in validation_a], [x["id"] for x in validation_b])
        self.assertFalse({x["id"] for x in train_a} & {x["id"] for x in validation_a})

    def test_menghasilkan_korpus_review_bukan_dataset_training(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "memory.json"
            train = root / "review" / "train.jsonl"
            validation = root / "review" / "validation.jsonl"
            memory = {
                "format": "joni-dialog-memory",
                "conversations": [sample_conversation(i) for i in range(1, 6)],
            }
            source.write_text(json.dumps(memory, ensure_ascii=False), encoding="utf-8")
            stats = prepare_review_corpus(source, train, validation, 0.2, 42)
            rows = [
                json.loads(line)
                for path in (train, validation)
                for line in path.read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(stats["source_conversations"], 5)
            self.assertEqual(stats["review_train_conversations"], 4)
            self.assertEqual(stats["review_validation_conversations"], 1)
            self.assertEqual(len(rows), 5)
            self.assertTrue(all("turns" in row and "messages" not in row for row in rows))
            self.assertTrue(source.exists())

    def test_seed_sft_berisi_dialog_langsung_user_dan_joni(self):
        root = Path(__file__).resolve().parents[1]
        dataset = root / "data" / "curated" / "joni_sft_seed.jsonl"
        rows = [json.loads(line) for line in dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(rows), 20)
        prompts = set()
        for row in rows:
            self.assertEqual([m["role"] for m in row["messages"]], ["system", "user", "assistant"])
            self.assertIn("Joni si Jagoan Parser", row["messages"][0]["content"])
            self.assertIn("AI percakapan", row["messages"][0]["content"])
            self.assertTrue(row["messages"][1]["content"].strip())
            self.assertTrue(row["messages"][2]["content"].strip())
            prompts.add(row["messages"][1]["content"])
        self.assertEqual(len(prompts), 20)

    def test_dataset_sft_200_menggabungkan_seed_dan_korpus_delapan_tema(self):
        root = Path(__file__).resolve().parents[1]
        dataset = root / "data" / "curated" / "joni_sft_dataset_200.jsonl"
        rows = [json.loads(line) for line in dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(rows), 200)
        self.assertEqual(sum(1 for row in rows if row["id"].startswith("joni-seed-")), 20)
        corpus_rows = [row for row in rows if row.get("source", {}).get("type") == "joni_dialog_memory"]
        self.assertEqual(len(corpus_rows), 180)
        self.assertEqual(
            {row["source"]["theme"] for row in corpus_rows},
            {"Keluarga", "Tetangga", "Umum", "Saudara", "Pekerjaan", "Sekolah", "Kampus", "Perdagangan"},
        )
        self.assertEqual(len({row["messages"][1]["content"] for row in rows}), 200)
        for row in rows:
            self.assertEqual([message["role"] for message in row["messages"]], ["system", "user", "assistant"])
            self.assertIn("Joni si Jagoan Parser", row["messages"][0]["content"])
            self.assertTrue(row["messages"][1]["content"].strip())
            self.assertTrue(row["messages"][2]["content"].strip())
        self.assertTrue(all("speaker" not in row for row in corpus_rows))
        # ID percakapan dapat berulang antar-batch; source_key memakai file + judul.
        self.assertEqual(len({row["source"]["source_key"] for row in corpus_rows}), 180)

    def test_format_memori_yang_salah_ditolak(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            source.write_text('{"format":"format-lain","conversations":[]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_conversations(source)


if __name__ == "__main__":
    unittest.main()
