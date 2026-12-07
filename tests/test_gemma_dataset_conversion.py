import json
import tempfile
import unittest
from pathlib import Path

from scripts.konversi_dataset_gemma import (
    SYSTEM_PROMPT,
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
            {"speaker": "Ayu", "text": f"Hari ini aku capek, {number}."},
            {"speaker": "Bima", "text": f"Kenapa? Ada masalah? {number}"},
            {"speaker": "Ayu", "text": f"Pekerjaanku sedang banyak, {number}."},
        ],
    }


class GemmaDatasetConversionTests(unittest.TestCase):
    def test_persona_joni_adalah_ai_jagoan_parser(self):
        self.assertIn("Joni si Jagoan Parser", SYSTEM_PROMPT)
        self.assertIn("sebuah AI percakapan", SYSTEM_PROMPT)
        self.assertIn("bukan manusia", SYSTEM_PROMPT)
        self.assertIn("struktur kalimat", SYSTEM_PROMPT)
        self.assertIn("tidak tahu", SYSTEM_PROMPT)

    def test_dialog_diubah_menjadi_chat_user_dan_assistant(self):
        examples = examples_for_conversation(sample_conversation(1))
        self.assertEqual(len(examples), 2)

        first = examples[0]["messages"]
        self.assertEqual(first[0], {"role": "system", "content": SYSTEM_PROMPT})
        self.assertEqual(first[1]["role"], "user")
        self.assertEqual(first[1]["content"], "Hari ini aku capek, 1.")
        self.assertEqual(first[2]["role"], "assistant")
        self.assertEqual(first[2]["content"], "Kenapa? Ada masalah? 1")

        second = examples[1]["messages"]
        self.assertEqual(second[1]["role"], "user")
        self.assertEqual(second[1]["content"], "Kenapa? Ada masalah? 1")
        self.assertEqual(second[2]["role"], "assistant")
        self.assertEqual(second[2]["content"], "Pekerjaanku sedang banyak, 1.")

        all_content = "\n".join(message["content"] for row in examples for message in row["messages"])
        self.assertNotIn("Ayu:", all_content)
        self.assertNotIn("Bima:", all_content)

    def test_tokoh_lain_diperlakukan_sebagai_pengguna_dan_konteks_digabung(self):
        conversation = {
            "theme": "Keluarga",
            "turns": [
                {"speaker": "Ibu", "text": "Kita makan malam bersama."},
                {"speaker": "Ayah", "text": "Ayah pulang agak terlambat."},
                {"speaker": "Anak", "text": "Aku sudah menunggu dari tadi."},
                {"speaker": "Ayah", "text": "Maaf, besok Ayah usahakan pulang cepat."},
            ],
        }
        examples = examples_for_conversation(conversation)
        target = examples[-1]["messages"]
        # Saat Ayah menjadi assistant, pesan Ibu dan Anak adalah konteks user.
        self.assertEqual(target[-1]["role"], "assistant")
        self.assertEqual(
            target[-1]["content"],
            "Maaf, besok Ayah usahakan pulang cepat.",
        )
        self.assertTrue(any(
            message["role"] == "user"
            and "Kita makan malam bersama." in message["content"]
            for message in target
        ))
        self.assertTrue(any(
            message["role"] == "user"
            and "Aku sudah menunggu dari tadi." in message["content"]
            for message in target
        ))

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
            self.assertTrue(all(
                row["messages"][-1]["role"] == "assistant"
                for row in train_rows + validation_rows
            ))
            self.assertTrue(source.exists())

    def test_format_memori_yang_salah_ditolak(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            source.write_text('{"format":"format-lain","conversations":[]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_conversations(source)


if __name__ == "__main__":
    unittest.main()
