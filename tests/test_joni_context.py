import json
import tempfile
import unittest
from pathlib import Path

from src.joni_context import JoniContextProvider


class JoniContextProviderTests(unittest.TestCase):
    def make_provider(self, memory):
        handle = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix=".json", delete=False
        )
        try:
            json.dump(memory, handle, ensure_ascii=False)
            handle.close()
            return JoniContextProvider(handle.name)
        finally:
            Path(handle.name).unlink(missing_ok=True)

    def test_menggabungkan_konteks_percakapan_dan_pasangan_lama(self):
        provider = self.make_provider({
            "format": "joni-dialog-memory",
            "conversations": [{
                "id": 1,
                "title": "Musik tetangga pada malam hari",
                "theme": "Tetangga",
                "turns": [
                    {"speaker": "A", "text": "Tetangga berisik malam hari karena suara musik terlalu keras."},
                    {"speaker": "B", "text": "Sebaiknya bicarakan baik-baik agar volumenya dikurangi."},
                ],
            }],
            "pair_contexts": [{
                "record_id": "P000001",
                "theme": "Tetangga",
                "source_file": "pasangan_lama.txt",
                "instruction": "Tetangga berisik karena musik keras malam hari.",
                "response": "Warga membicarakan gangguan suara itu.",
                "use": "konteks_pengetahuan_bukan_jawaban",
            }],
        })

        result = provider.get_context(
            "Bagaimana menghadapi tetangga berisik karena musik keras malam hari?"
        )

        self.assertTrue(result["detected_themes"])
        self.assertTrue(result["conversation_contexts"])
        self.assertTrue(result["pair_contexts"])
        self.assertEqual(
            result["usage"], "konteks_pengetahuan_bukan_jawaban"
        )
        self.assertNotIn("answer", result)
        self.assertNotIn("response", result["pair_contexts"][0])

    def test_pesan_kosong_menghasilkan_konteks_kosong(self):
        provider = self.make_provider({
            "format": "joni-dialog-memory",
            "conversations": [],
            "pair_contexts": [],
        })
        result = provider.get_context("   ")
        self.assertEqual(result["conversation_contexts"], [])
        self.assertEqual(result["pair_contexts"], [])
        self.assertNotIn("answer", result)

    def test_pesan_bukan_teks_ditolak(self):
        provider = self.make_provider({
            "format": "joni-dialog-memory",
            "conversations": [],
            "pair_contexts": [],
        })
        with self.assertRaises(TypeError):
            provider.get_context(None)


if __name__ == "__main__":
    unittest.main()
