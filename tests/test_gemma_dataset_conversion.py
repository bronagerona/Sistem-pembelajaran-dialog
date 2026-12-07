import json
import tempfile
import unittest
from pathlib import Path

from scripts.konversi_dataset_gemma import (
    convert_memory,
    examples_for_conversation,
    load_conversations,
    split_conversations,
)


def sample_conversation(number):
    return {
        "id": number,
        "title": f"Topik {number}",
        "theme": "Umum",
        "turns": [
            {"speaker": "Ayu", "text": f"Pembuka unik {number}."},
            {"speaker": "Bima", "text": f"Jawaban pertama {number}."},
            {"speaker": "Ayu", "text": f"Pertanyaan lanjutan {number}."},
        ],
    }


class GemmaDatasetConversionTests(unittest.TestCase):
    def test_satu_contoh_untuk_setiap_giliran_lanjutan(self):
        examples = examples_for_conversation(sample_conversation(1))
        self.assertEqual(len(examples), 2)
        self.assertEqual(examples[0]["messages"][0]["role"], "user")
        self.assertEqual(examples[0]["messages"][1]["role"], "assistant")
        self.assertIn("Ayu: Pembuka unik 1.", examples[0]["messages"][0]["content"])
        self.assertEqual(
            examples[0]["messages"][1]["content"],
            "Bima: Jawaban pertama 1.",
        )
        self.assertIn("Bima: Jawaban pertama 1.", examples[1]["messages"][0]["content"])
        self.assertEqual(
            examples[1]["messages"][1]["content"],
            "Ayu: Pertanyaan lanjutan 1.",
        )

    def test_pemisahan_deterministik_dan_per_percakapan(self):
        conversations = [sample_conversation(i) for i in range(1, 11)]
        train_a, validation_a = split_conversations(conversations, 0.2, 17)
        train_b, validation_b = split_conversations(conversations, 0.2, 17)
        self.assertEqual(
            [item["title"] for item in train_a],
            [item["title"] for item in train_b],
        )
        self.assertEqual(
            [item["title"] for item in validation_a],
            [item["title"] for item in validation_b],
        )
        self.assertFalse(
            {item["title"] for item in train_a}
            & {item["title"] for item in validation_a}
        )

    def test_konversi_menghasilkan_jsonl_dan_statistik(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "memory.json"
            train = root / "out" / "train.jsonl"
            validation = root / "out" / "validation.jsonl"
            memory = {
                "format": "joni-dialog-memory",
                "conversations": [sample_conversation(i) for i in range(1, 6)],
            }
            source.write_text(json.dumps(memory, ensure_ascii=False), encoding="utf-8")

            stats = convert_memory(source, train, validation, 0.2, 42)
            train_rows = [
                json.loads(line) for line in train.read_text(encoding="utf-8").splitlines()
            ]
            validation_rows = [
                json.loads(line)
                for line in validation.read_text(encoding="utf-8").splitlines()
            ]

            self.assertEqual(stats["source_conversations"], 5)
            self.assertEqual(stats["total_examples"], 10)
            self.assertEqual(len(train_rows), stats["train_examples"])
            self.assertEqual(len(validation_rows), stats["validation_examples"])
            self.assertTrue(all("messages" in row for row in train_rows + validation_rows))
            self.assertTrue(source.exists())

    def test_format_memori_yang_salah_ditolak(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            source.write_text('{"format":"format-lain","conversations":[]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_conversations(source)


if __name__ == "__main__":
    unittest.main()
