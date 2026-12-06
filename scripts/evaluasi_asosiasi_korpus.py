"""Evaluasi eksploratif asosiasi kata dari seluruh percakapan Joni."""
from pathlib import Path

from src.semantic_relations import SemanticRelations
from src.theme_search import ThemeSearch


PAIRS = [
    ("takut", "cemas"),
    ("musik", "berisik"),
    ("marah", "kesal"),
    ("pekerjaan", "kantor"),
    ("tugas", "deadline"),
    ("membeli", "belanja"),
    ("ujian", "ulangan"),
]


def main():
    memory = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    relations = SemanticRelations(memory.conversations)
    print(f"Konteks ujaran/dialog dianalisis: {relations.document_count}")
    print(f"Kata dengan vektor konteks: {len(relations.vectors)}")
    print("Pasangan acuan diperiksa dalam bentuk kata asli, bukan hasil stemming.")
    print("Asosiasi konteks bukan otomatis sinonim atau makna yang sama.")
    print("-" * 88)
    for left, right in PAIRS:
        results = relations.similar_terms(left, limit=10)
        ranked = next(
            (index for index, item in enumerate(results, 1)
             if item["term"] == right),
            None,
        )
        print(f"{left} -> {right}: " +
              (f"terdeteksi di peringkat {ranked}" if ranked else "belum ditemukan di top-10"))
        for item in results[:8]:
            evidence = ", ".join(item["shared_contexts"][:6])
            print(
                f"  {item['term']} ({item['similarity']:.3f}; "
                f"bukti={item['shared_context_count']}): {evidence}"
            )
    print("-" * 88)
    print("Hasil ini bersifat eksploratif; relevansi setiap pasangan tetap perlu ditinjau.")


if __name__ == "__main__":
    main()
