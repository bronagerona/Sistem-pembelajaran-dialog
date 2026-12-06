"""Perbandingan adil BM25 lama dan pencarian tema baru pada kueri/qrels yang sama.

BM25 hanya diimpor sebagai baseline evaluasi; mesin ThemeSearch tetap mandiri.
Kedua mesin memakai korpus percakapan yang sama dan dinilai dengan qrels manual
yang sama. Tidak ada filter tema tambahan pada baseline BM25.
"""
from pathlib import Path

from src.dialog_retriever import DialogRetriever
from src.theme_search import ThemeSearch
from scripts.evaluasi_relevansi_tema import CASES, JUDGMENTS, score_results, _mean


def evaluate_engine(search, name: str) -> dict:
    """Jalankan callable pencarian untuk semua kueri dan hitung metrik top-3."""
    rows = []
    details = []
    for index, (expected_theme, query) in enumerate(CASES):
        results = search(query, limit=3)
        judgments = JUDGMENTS.get(index, {})
        metrics = score_results(results, judgments, k=3)
        rows.append(metrics)
        details.append({
            "query_id": index + 1,
            "expected_theme": expected_theme,
            "query": query,
            "results": results,
            "metrics": metrics,
        })
    return {"name": name, "rows": rows, "details": details}


def summarize(result: dict) -> dict:
    rows = result["rows"]
    return {
        "precision": _mean([row["precision"] for row in rows]),
        "recall": _mean([row["recall"] for row in rows]),
        "mrr": _mean([
            row["mrr"] if row["relevant_total"] else None for row in rows
        ]),
        "ndcg": _mean([row["ndcg"] for row in rows]),
        "queries_with_hits": sum(bool(item["results"]) for item in result["details"]),
        "relevant_in_top3": sum(row["relevant_found"] for row in rows),
        "judged_relevant_total": sum(
            row["relevant_total"] for row in rows
        ),
    }


def main() -> int:
    memory_path = Path("data/pengetahuan_dialog.json")
    bm25 = DialogRetriever(memory_path)
    theme = ThemeSearch(memory_path)

    # Keduanya mencari transkrip penuh dari memori yang sama.
    bm25_result = evaluate_engine(bm25.search_conversations, "BM25 lama")
    theme_result = evaluate_engine(theme.search, "Pencarian tema baru")

    print(f"Percakapan dalam korpus: {len(theme.conversations)}")
    print(f"Jumlah kueri identik: {len(CASES)}")
    print("Keduanya dinilai dengan qrels manual dan cutoff top-3 yang sama.")
    print("BM25 di sini hanya baseline pembanding, bukan dependensi ThemeSearch.")
    print("-" * 104)
    print(f"{'Metrik':<24}{'BM25 lama':>18}{'Pencarian tema baru':>26}")
    summaries = [summarize(bm25_result), summarize(theme_result)]
    labels = [
        ("Precision@3", "precision"),
        ("Recall@3", "recall"),
        ("MRR@3", "mrr"),
        ("nDCG@3", "ndcg"),
    ]
    for label, key in labels:
        print(f"{label:<24}{summaries[0][key]:>18.3f}{summaries[1][key]:>26.3f}")
    print(
        f"{'Kueri menghasilkan hasil':<24}"
        f"{summaries[0]['queries_with_hits']:>18}/16"
        f"{summaries[1]['queries_with_hits']:>26}/16"
    )
    print(
        f"{'Dialog relevan di top-3':<24}"
        f"{summaries[0]['relevant_in_top3']:>18}"
        f"{summaries[1]['relevant_in_top3']:>26}"
    )
    print("-" * 104)

    for left, right in zip(bm25_result["details"], theme_result["details"]):
        qid = left["query_id"]
        print(f"Q{qid:02d} [{left['expected_theme']}] {left['query']}")
        for label, item in (("BM25", left), ("Tema", right)):
            found = []
            for rank, result in enumerate(item["results"], 1):
                grade = JUDGMENTS.get(qid - 1, {}).get(
                    (result.get("theme"), result.get("title")), 0
                )
                found.append(
                    f"{rank}. {result.get('title')} [{result.get('theme')}; "
                    f"grade={grade}; score={result.get('score', 0):.4f}]"
                )
            print(f"  {label}: " + (" | ".join(found) if found else "(tidak ada hasil)"))
        print(
            f"  P@3 BM25={left['metrics']['precision']:.3f}, "
            f"Tema={right['metrics']['precision']:.3f} | "
            f"MRR BM25={left['metrics']['mrr']:.3f}, "
            f"Tema={right['metrics']['mrr']:.3f}"
        )

    print("-" * 104)
    print("CATATAN PENTING:")
    print("- Label relevansi adalah penilaian manual awal, bukan kebenaran mutlak.")
    print("- Korpus dan 16 kueri yang sama mengurangi perbedaan kondisi pengujian.")
    print("- BM25 dan ThemeSearch memakai mekanisme ranking yang berbeda; skor mentah")
    print("  keduanya tidak dibandingkan langsung, hanya urutan dan metrik relevansinya.")
    print("- Kueri tanpa qrels relevan terkonfirmasi tidak menyumbang Recall/MRR/nDCG.")
    print("- Hasil ini berlaku untuk korpus dan kumpulan kueri saat ini, bukan bukti")
    print("  bahwa salah satu mesin selalu lebih baik pada semua pertanyaan.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
