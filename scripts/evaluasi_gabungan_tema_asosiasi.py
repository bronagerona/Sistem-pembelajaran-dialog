"""Bandingkan pencarian tema biasa dengan ekspansi kueri berbasis asosiasi.

Eksperimen ini tidak mengubah ThemeSearch dan tidak mengintegrasikan asosiasi
ke mesin produksi. Ekspansi dibatasi pada kandidat yang memiliki bukti korpus.
"""
from pathlib import Path

from src.semantic_relations import SemanticRelations
from src.theme_search import ThemeSearch, _STOPWORDS, _normalize
from scripts.evaluasi_relevansi_tema import CASES as RELEVANCE_CASES
from scripts.evaluasi_relevansi_tema import JUDGMENTS, score_results, _mean
from scripts.evaluasi_generalisasi_tema import CASES as GENERALIZATION_CASES


MIN_SIMILARITY = 0.08
MAX_EXPANSION_TERMS = 3
PER_TERM_CANDIDATES = 8
MAX_SOURCE_TERMS = 4


def expand_query(query, relations, max_terms=MAX_EXPANSION_TERMS):
    """Tambahkan paling banyak tiga petunjuk kata dengan dukungan terukur.

    Kandidat harus memiliki minimal dua bukti ujaran langsung, atau minimal
    dua konteks lokal bersama dengan skor konteks yang cukup. Fungsi ini hanya
    menambah kata; tidak membuat frasa masalah atau jawaban.
    """
    query_terms = _normalize(query) - _STOPWORDS
    vocabulary = getattr(relations, "word_frequency", None)
    if vocabulary is not None:
        query_terms = {
            term for term in query_terms
            if term in vocabulary
        }
        query_terms = set(sorted(
            query_terms,
            key=lambda term: (vocabulary[term], term),
        )[:MAX_SOURCE_TERMS])
    else:
        query_terms = set(sorted(query_terms)[:MAX_SOURCE_TERMS])
    candidates = {}
    cache = getattr(relations, "_theme_expansion_cache", None)
    if cache is None:
        cache = {}
        setattr(relations, "_theme_expansion_cache", cache)
    for source in sorted(query_terms):
        if source not in cache:
            cache[source] = relations.similar_terms(
                source, limit=PER_TERM_CANDIDATES, min_similarity=MIN_SIMILARITY
            )
        for item in cache[source]:
            term = item["term"]
            if term in query_terms:
                continue
            direct_support = item["support_utterances"] >= 2
            context_support = (
                item["shared_context_count"] >= 2
                and item["context_similarity"] >= MIN_SIMILARITY
            )
            if not (direct_support or context_support):
                continue
            previous = candidates.get(term)
            if previous is None or item["similarity"] > previous["similarity"]:
                candidates[term] = item

    ranked = sorted(
        candidates.values(),
        key=lambda item: (
            item["similarity"],
            item["support_utterances"],
            item["support_conversations"],
            item["term"],
        ),
        reverse=True,
    )
    additions = [item["term"] for item in ranked[:max(0, int(max_terms))]]
    expanded = query if not additions else query + " " + " ".join(additions)
    return expanded, additions


def _summary(rows):
    return {
        "precision": _mean([row["precision"] for row in rows]),
        "recall": _mean([row["recall"] for row in rows]),
        "mrr": _mean([row["mrr"] if row["relevant_total"] else None for row in rows]),
        "ndcg": _mean([row["ndcg"] for row in rows]),
    }


def main():
    memory = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    relations = SemanticRelations(memory.conversations)
    print(f"Percakapan: {len(memory.conversations)}")
    print("Pembanding: pencarian tema asli vs kueri ditambah maksimal tiga asosiasi")
    print(
        f"Gerbang asosiasi: similarity >= {MIN_SIMILARITY:.2f}; "
        "dukungan >=2 ujaran langsung atau >=2 konteks lokal bersama"
    )
    print("Tidak ada perubahan pada src/theme_search.py.")
    print("=" * 100)

    baseline_rows = []
    expanded_rows = []
    baseline_hits = 0
    expanded_hits = 0
    baseline_theme = 0
    expanded_theme = 0
    baseline_clean = 0
    expanded_clean = 0

    for case in GENERALIZATION_CASES:
        query = case["query"]
        expanded_query, additions = expand_query(query, relations)
        base_detected = memory.detect_themes(query)
        extra_detected = memory.detect_themes(expanded_query)
        base_results = memory.search(query, limit=5)
        extra_results = memory.search(expanded_query, limit=5)
        base_found = any(
            (item.get("theme"), item.get("title")) in case["relevant"]
            for item in base_results
        )
        extra_found = any(
            (item.get("theme"), item.get("title")) in case["relevant"]
            for item in extra_results
        )
        base_ok = bool(base_detected) and base_detected[0]["theme"] == case["theme"]
        extra_ok = bool(extra_detected) and extra_detected[0]["theme"] == case["theme"]
        base_issue_count = sum(len(item["matched_issues"]) for item in base_detected)
        extra_issue_count = sum(len(item["matched_issues"]) for item in extra_detected)
        baseline_hits += base_found
        expanded_hits += extra_found
        baseline_theme += base_ok
        expanded_theme += extra_ok
        baseline_clean += base_issue_count == 0
        expanded_clean += extra_issue_count == 0
        print(f"[HOLDOUT] {case['name']}")
        print(f"  tambahan: {', '.join(additions) if additions else '(tidak ada)'}")
        print(
            f"  tema: dasar={base_detected[0]['theme'] if base_detected else '-'} "
            f"| gabungan={extra_detected[0]['theme'] if extra_detected else '-'} "
            f"| target={case['theme']}"
        )
        print(
            f"  dialog acuan top-5: dasar={'YA' if base_found else 'TIDAK'} "
            f"| gabungan={'YA' if extra_found else 'TIDAK'} "
            f"| isu terpicu: dasar={base_issue_count}, gabungan={extra_issue_count}"
        )

    print("-" * 100)
    print(
        f"Holdout tema benar: dasar {baseline_theme}/{len(GENERALIZATION_CASES)} "
        f"| gabungan {expanded_theme}/{len(GENERALIZATION_CASES)}"
    )
    print(
        f"Holdout tanpa isu eksplisit terpicu: dasar {baseline_clean}/{len(GENERALIZATION_CASES)} "
        f"| gabungan {expanded_clean}/{len(GENERALIZATION_CASES)}"
    )
    print(
        f"Dialog acuan ditemukan top-5: dasar {baseline_hits}/{len(GENERALIZATION_CASES)} "
        f"| gabungan {expanded_hits}/{len(GENERALIZATION_CASES)}"
    )

    print("=" * 100)
    print("RELEVANSI TOP-3 (16 kueri; label manual awal)")
    for index, (expected_theme, query) in enumerate(RELEVANCE_CASES):
        expanded_query, additions = expand_query(query, relations)
        base = score_results(memory.search(query, limit=3), JUDGMENTS.get(index, {}), k=3)
        extra = score_results(
            memory.search(expanded_query, limit=3), JUDGMENTS.get(index, {}), k=3
        )
        baseline_rows.append(base)
        expanded_rows.append(extra)
        print(
            f"Q{index + 1:02d} [{expected_theme}] tambah="
            f"{','.join(additions) if additions else '-'} | "
            f"MRR dasar={base['mrr']:.3f} gabungan={extra['mrr']:.3f} | "
            f"nDCG dasar={base['ndcg'] if base['ndcg'] is not None else 'n/a'} "
            f"gabungan={extra['ndcg'] if extra['ndcg'] is not None else 'n/a'}"
        )

    base_metrics = _summary(baseline_rows)
    extra_metrics = _summary(expanded_rows)
    print("-" * 100)
    for metric in ("precision", "recall", "mrr", "ndcg"):
        print(
            f"{metric.upper()}@3: dasar={base_metrics[metric]:.4f} "
            f"| gabungan={extra_metrics[metric]:.4f} "
            f"| selisih={extra_metrics[metric] - base_metrics[metric]:+.4f}"
        )
    print(
        "CATATAN: label relevansi adalah penilaian manual awal. "
        "Kenaikan angka belum membuktikan pemahaman makna; periksa contoh hasil."
    )


if __name__ == "__main__":
    main()
