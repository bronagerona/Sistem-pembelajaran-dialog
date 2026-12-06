"""Evaluasi asosiasi kata dengan skor dan bukti dari korpus percakapan."""
from pathlib import Path

from src.semantic_relations import SemanticRelations
from src.theme_search import ThemeSearch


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
    print(f"Ujaran berisi kata: {relations.utterance_count}")
    print(f"Kemunculan kata yang dianalisis: {relations.document_count}")
    print(f"Kata dengan vektor konteks: {len(relations.vectors)}")
    print("Skor memisahkan kedekatan langsung dan kemiripan distribusi konteks.")
    print("Setiap kandidat menyertakan bukti ujaran yang dapat diperiksa.")
    print("Asosiasi bukan otomatis sinonim atau kesamaan makna.")
    print("-" * 96)
    for left, expected in PAIRS:
        if left not in relations.word_frequency:
            print(f"{left} -> {expected}: kata sumber tidak ada di korpus")
            continue
        if expected not in relations.word_frequency:
            print(f"{left} -> {expected}: kata acuan tidak ada di korpus")
            continue
        results = relations.similar_terms(left, limit=10)
        ranked = next(
            (index for index, item in enumerate(results, 1)
             if item["term"] == expected),
            None,
        )
        print(f"{left} -> {expected}: " +
              (f"peringkat {ranked}" if ranked else "belum ditemukan di top-10"))
        for item in results[:6]:
            print(
                f"  {item['term']} (skor={item['similarity']:.3f}; "
                f"langsung={item['direct_association']:.3f}; "
                f"konteks={item['context_similarity']:.3f}; "
                f"ujaran={item['support_utterances']}; "
                f"percakapan={item['support_conversations']})"
            )
            if item["evidence"]:
                evidence = item["evidence"][0]
                print(f"    bukti [{evidence['title']}]: {evidence['text']}")
    print("-" * 96)
    print("Evaluasi ini diagnostik; mutu relevansi tetap perlu ditinjau manusia.")


if __name__ == "__main__":
    main()
