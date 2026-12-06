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

    def test_mengenali_tema_perdagangan(self):
        search = self.make_search([])
        result = search.detect_themes("Di mana saya bisa membeli sayuran dengan harga murah?")
        self.assertEqual(result[0]["theme"], "Perdagangan")

    def test_mencari_dialog_dari_tema_dan_konsep(self):
        search = self.make_search([
            {
                "id": 1, "title": "Dua saudara berbeda pendapat", "theme": "Saudara",
                "turns": [
                    {"speaker": "A", "text": "Adik dan kakak sering cekcok."},
                    {"speaker": "B", "text": "Mereka perlu saling memahami dan berdamai."},
                ],
            },
            {
                "id": 2, "title": "Belanja sayuran", "theme": "Perdagangan",
                "turns": [
                    {"speaker": "A", "text": "Pembeli menanyakan harga sayuran di pasar."},
                    {"speaker": "B", "text": "Pedagang memberi harga yang murah."},
                ],
            },
        ])
        results = search.search("Kenapa adikku sering bertengkar?", limit=2)
        self.assertTrue(results)
        self.assertEqual(results[0]["theme"], "Saudara")
        self.assertGreaterEqual(len(results[0]["turns"]), 2)

    def test_tidak_memakai_metadata_tema_sebagai_pengganti_isi(self):
        search = self.make_search([{
            "id": 1, "title": "Tanaman cabai", "theme": "Saudara",
            "turns": [
                {"speaker": "A", "text": "Tanaman cabai tumbuh subur."},
                {"speaker": "B", "text": "Besok kita menyiram tanaman."},
            ],
        }])
        self.assertEqual(search.search("Kenapa adikku sering bertengkar?"), [])

    def test_pertanyaan_tanpa_tema_dikenal_tidak_mengarang_hasil(self):
        search = self.make_search([{
            "id": 1, "title": "Percakapan keluarga", "theme": "Keluarga",
            "turns": [{"speaker": "A", "text": "Ayah pulang."}, {"speaker": "B", "text": "Baik."}],
        }])
        self.assertEqual(search.search("zxqv blorpt krzzn"), [])


if __name__ == "__main__":
    unittest.main()
