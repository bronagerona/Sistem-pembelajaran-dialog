"""Evaluasi eksploratif asosiasi kata dari seluruh percakapan Joni."""
from pathlib import Path

from src.semantic_relations import SemanticRelations
from src.theme_search import _root_tokens
from src.theme_search import ThemeSearch


PAIRS = [
    ("takut", "cemas"),
    ("musik", "berisik"),
    ("marah", "kesal"),
    ("pekerjaan", "bekerja"),
    ("tugas", "tanggung"),
    ("membeli", "belanja"),
    ("ujian", "ulangan"),
]


def main():
    memory = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    relations = SemanticRelations(memory.conversations)
    print(f"Percakapan dianalisis: {relations.document_count}")
    print(f"Kata dengan vektor konteks: {len(relations.vectors)}")
    print("Pasangan acuan adalah contoh untuk pemeriksaan, bukan daftar sinonim mutlak.")
    print("-" * 88)
    for left, right in PAIRS:
        source = next(iter(_root_tokens(left)), left)
        expected = next(iter(_root_tokens(right)), right)
        results = relations.similar_terms(left, limit=10)
        ranked = next(
            (index for index, item in enumerate(results, 1)
             if item["term"] == expected),
            None,
        )
        print(f"{left} -> {right}: " +
              (f"terdeteksi di peringkat {ranked}" if ranked else "belum ditemukan di top-10"))
        print("  Kandidat:", ", ".join(
            f"{item['term']}({item['similarity']:.3f})" for item in results[:8]
        ) or "(tidak ada)")
    print("-" * 88)
    print("CATATAN: asosiasi konteks tidak otomatis berarti sinonim atau makna sama.")


if __name__ == "__main__":
    main()
