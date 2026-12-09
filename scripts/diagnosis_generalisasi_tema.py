"""Diagnosis kegagalan kueri tertahan tanpa mengubah mesin pencari.

Menelusuri bukti yang dimiliki mesin untuk setiap dialog acuan: tema aktif,
kelompok konsep, istilah isi, kelompok masalah, dan alasan kandidat ditolak.
"""
from pathlib import Path

from src.theme_search import ThemeSearch
from src.theme_search import (
    THEMES, _STOPWORDS, _concepts_for, _issues_for, _normalize, _root_tokens,
)


def diagnose(engine, case):
    query = case["query"]
    tokens = _normalize(query)
    detected = engine.detect_themes(query)
    best_score = detected[0]["score"] if detected else 0.0
    active = {
        item["theme"] for item in detected
        if item["score"] >= max(1.5, best_score * 0.75)
    }
    query_issues = {theme: _issues_for(tokens, theme) for theme in THEMES}
    active.update(theme for theme, issues in query_issues.items() if issues)
    informative = _root_tokens(query) - _STOPWORDS
    output = []
    for theme, title in case["relevant"]:
        conversation = next(
            (item for item in engine.conversations
             if item.get("theme") == theme and item.get("title") == title),
            None,
        )
        if conversation is None:
            output.append({"theme": theme, "title": title, "reason": "dialog_acuan_tidak_ditemukan"})
            continue
        content = engine._content(conversation)
        content_tokens = _normalize(content)
        shared_issues = query_issues[theme].intersection(_issues_for(content_tokens, theme))
        query_concepts = _concepts_for(tokens, THEMES[theme])
        content_concepts = _concepts_for(content_tokens, THEMES[theme])
        shared_concepts = query_concepts.intersection(content_concepts)
        content_hits = informative.intersection(_root_tokens(content))
        weighted_total = sum(
            1.0 / (1.0 + engine._document_frequency.get(term, 0))
            for term in informative
        )
        weighted_hits = sum(
            1.0 / (1.0 + engine._document_frequency.get(term, 0))
            for term in content_hits
        )
        word_score = weighted_hits / weighted_total if weighted_total else 0.0
        if theme not in active:
            reason = "tema_tidak_aktif"
        elif query_issues[theme] and not shared_issues:
            reason = "ditolak_gerbang_masalah_spesifik"
        elif not content_hits and not shared_concepts and not shared_issues:
            reason = "tidak_ada_bukti_kata_konsep_atau_masalah"
        elif not shared_issues and not (
            shared_concepts and len(content_hits) >= 2 and word_score >= 0.10
        ):
            reason = "bukti_berkaitan_di_bawah_ambang"
        else:
            reason = "seharusnya_lolos"
        output.append({
            "theme": theme,
            "title": title,
            "reason": reason,
            "theme_active": theme in active,
            "query_concepts": sorted(query_concepts),
            "shared_concepts": sorted(shared_concepts),
            "shared_issues": sorted(shared_issues),
            "query_issue_groups": sorted(query_issues[theme]),
            "shared_terms": sorted(content_hits),
            "word_score": round(word_score, 4),
        })
    return detected, sorted(active), output


def main():
    engine = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    # Import kasus yang sama dengan evaluasi holdout agar tidak ada duplikasi label.
    from scripts.evaluasi_generalisasi_tema import CASES

    for case in CASES:
        detected, active, targets = diagnose(engine, case)
        print(f"\n[{case['name']}] {case['query']}")
        print("  Deteksi:", ", ".join(
            f"{item['theme']}={item['score']:.2f}" for item in detected
        ) or "(tidak ada)")
        print("  Tema aktif:", ", ".join(active) or "(tidak ada)")
        for target in targets:
            print(
                f"  ACUAN {target['theme']} / {target['title']}: "
                f"{target['reason']} | konsep={target.get('shared_concepts', [])} "
                f"| kata={target.get('shared_terms', [])} "
                f"| isu={target.get('shared_issues', [])} "
                f"| word_score={target.get('word_score', 0):.4f}"
            )


if __name__ == "__main__":
    main()
