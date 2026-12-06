"""Evaluasi eksploratif asosiasi kata dari seluruh percakapan Joni."""
from pathlib import Path

from src.semantic_relations import SemanticRelations
from src.theme_search import ThemeSearch


# Semua kata acuan di bawah ini telah diperiksa keberadaannya di korpus.
# Pasangan menunjukkan asosiasi yang diharapkan, bukan klaim sinonim.
PAIRS = [
    ("takut", "khawatir"),
    ("musik", "berisik"),
    ("marah", "kesal"),
    ("pekerjaan", "kantor"),
    ("tugas", "belajar"),
    ("membeli", "belanja"),
    ("ujian", "nilai"),
]


def main():
    memory = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    relations = SemanticRelations(memory.conversations)
    print(f"Giliran kata yang dianalisis: {relations.document_count}")
    print(f"Kata dengan vektor konteks: {len(relations.vectors)}")
    print("Konteks dibatasi pada jendela kata lokal dan giliran sebelum/sesudah.")
    print("Bobot PPMI mengurangi pengaruh kata konteks yang terlalu umum.")
    print("Asosiasi konteks bukan otomatis sinonim atau makna yang sama.")
    print("-" * 88)
    for left, right in PAIRS:
        if left not in relations.word_frequency:
            print(f"{left} -> {right}: kata sumber tidak ada di korpus")
            continue
        if right not in relations.word_frequency:
            print(f"{left} -> {right}: kata acuan tidak ada di korpus")
            continue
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
