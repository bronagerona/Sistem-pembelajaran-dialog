#!/usr/bin/env python3
"""Bandingkan retrieval percakapan sebelum dan sesudah metadata tema."""
from __future__ import annotations

import argparse
import copy
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.dialog_retriever import DialogRetriever


QUERIES = [
    ("Keluarga", "mengurus anak orang tua dan urusan rumah tangga"),
    ("Saudara", "hubungan abang kakak adik"),
    ("Tetangga", "kerja bakti antar warga rukun lingkungan"),
    ("Pekerjaan", "rekan kantor atasan bawahan rapat karier"),
    ("Sekolah", "murid guru kelas pelajaran ujian belajar"),
    ("Kampus", "mahasiswa dosen kuliah skripsi universitas"),
    ("Perdagangan", "pasar penjual pembeli harga tawar menawar"),
    ("Umum", "aktivitas sehari hari beragam kegiatan kehidupan"),
]


def make_retriever(memory: dict, include_theme_terms: bool) -> DialogRetriever:
    data = copy.deepcopy(memory)
    if not include_theme_terms:
        for conversation in data.get("conversations", []):
            conversation["theme_terms"] = ""
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", suffix=".json", delete=False
    ) as temporary:
        json.dump(data, temporary, ensure_ascii=False)
        path = Path(temporary.name)
    try:
        return DialogRetriever(path)
    finally:
        path.unlink(missing_ok=True)


def evaluate(retriever: DialogRetriever) -> tuple[int, int, list[dict]]:
    hit1 = 0
    hit3 = 0
    rows = []
    for expected_theme, query in QUERIES:
        results = retriever.search_conversations(query, limit=3)
        themes = [item.get("theme", "Umum") for item in results]
        first_theme = themes[0] if themes else "-"
        hit1 += first_theme == expected_theme
        hit3 += expected_theme in themes
        rows.append({
            "expected": expected_theme,
            "top1": first_theme,
            "top3": themes,
            "title": results[0].get("title") if results else "-",
        })
    return hit1, hit3, rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--memory", default="data/pengetahuan_dialog.json",
        help="Path ke memori dialog hasil pembelajaran.",
    )
    args = parser.parse_args()
    memory = json.loads(Path(args.memory).read_text(encoding="utf-8"))
    if not memory.get("conversations"):
        raise SystemExit("Memori tidak berisi percakapan untuk dievaluasi.")

    baseline = make_retriever(memory, include_theme_terms=False)
    themed = make_retriever(memory, include_theme_terms=True)
    base1, base3, base_rows = evaluate(baseline)
    theme1, theme3, theme_rows = evaluate(themed)

    print("Evaluasi pencarian tema (8 kueri, korpus sama)")
    print(f"Tanpa theme_terms : Hit@1 {base1}/8 | Hit@3 {base3}/8")
    print(f"Dengan theme_terms: Hit@1 {theme1}/8 | Hit@3 {theme3}/8")
    print("\nRincian:")
    for base, current in zip(base_rows, theme_rows):
        print(
            f"- {current['expected']}: "
            f"tanpa={base['top1']} | dengan={current['top1']} "
            f"| Top-3={current['top3']} | {current['title']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
