"""Lihat asosiasi kata yang dipelajari dari korpus, tanpa mengubah retrieval."""
import json
from pathlib import Path

from src.semantic_relations import SemanticRelations


def main():
    memory = json.loads(Path("data/pengetahuan_dialog.json").read_text(encoding="utf-8"))
    model = SemanticRelations(memory.get("conversations", []))
    print(f"Percakapan untuk belajar asosiasi: {model.document_count}")
    for term in ("bertengkar", "marah", "berisik", "musik", "penelitian",
                 "skripsi", "ide", "menawar", "harga", "tugas", "cemas", "takut"):
        related = model.similar_terms(term, limit=8)
        print(f"\\n[{term}]")
        if not related:
            print("  (belum cukup bukti konteks)")
        for item in related:
            print(
                f"  {item['term']}: {item['similarity']:.3f} "
                f"| konteks: {', '.join(item['shared_contexts'][:8])}"
            )


if __name__ == "__main__":
    main()
