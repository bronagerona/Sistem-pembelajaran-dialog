import json
import tempfile
import unittest
from pathlib import Path

from scripts.eksperimen_jina_colbert import conversation_text, load_memory


class ColBERTPreparationTests(unittest.TestCase):
    def test_conversation_text_keeps_title_and_turn_order(self):
        conversation = {
            "title": "Obrolan sore",
            "turns": [
                {"speaker": "Ibu", "text": "Sudah makan?"},
                {"speaker": "Anak", "text": "Sudah, Bu."},
            ],
        }
        self.assertEqual(
            conversation_text(conversation),
            "Obrolan sore\nIbu: Sudah makan?\nAnak: Sudah, Bu.",
        )

    def test_load_memory_rejects_unknown_format(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.json"
            path.write_text(json.dumps({"format": "format-lain"}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Format memori"):
                load_memory(path)

    def test_load_memory_accepts_joni_dialog_memory(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.json"
            path.write_text(
                json.dumps({
                    "format": "joni-dialog-memory",
                    "conversations": [{"id": 1, "title": "Tes", "turns": []}],
                }),
                encoding="utf-8",
            )
            self.assertEqual(load_memory(path)[0]["id"], 1)


if __name__ == "__main__":
    unittest.main()
