"""Uji parafrasa pada isi memori Joni yang sebenarnya, bukan korpus sintetis."""
from pathlib import Path

from src.theme_search import ThemeSearch

# Kueri ditulis dengan susunan kata berbeda dari dialog sumber.
# Ini diagnostik retrieval pada korpus, bukan label relevansi yang dianggap mutlak.
CASES = [
    {
        "name": "perselisihan saudara",
        "theme": "Saudara",
        "issue": "perselisihan_kakak_adik",
        "query": "Gimana biar mereka akur lagi setelah sering cekcok?",
    },
    {
        "name": "musik tetangga saat malam",
        "theme": "Tetangga",
        "issue": "gangguan_kebisingan",
        "query": "Musiknya terlalu keras sampai mengganggu waktu istirahat malam",
    },
    {
        "name": "pekerjaan dan pengasuhan",
        "theme": "Keluarga",
        "issue": "waktu_anak_pekerjaan",
        "query": "Sulit menyeimbangkan tuntutan kantor dengan mengasuh anak",
    },
]


def evaluate_case(engine, case, limit=5):
    """Kembalikan bukti deteksi isu dan retrieval dari memori nyata."""
    detected = engine.detect_themes(case["query"])
    detected_issue = any(
        item["theme"] == case["theme"] and case["issue"] in item["matched_issues"]
        for item in detected
    )
    results = engine.search(case["query"], limit=limit)
    matching = [
        item for item in results
        if item["theme"] == case["theme"] and case["issue"] in item["matched_issues"]
    ]
    return {
        "detected_issue": detected_issue,
        "results": results,
        "matching_results": matching,
    }


def main():
    engine = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    detected_count = 0
    retrieved_count = 0
    print(f"Percakapan dalam memori nyata: {len(engine.conversations)}")
    print(f"Jumlah uji parafrasa: {len(CASES)}")
    print("Catatan: hasil ini mengukur apakah kelompok isu ditemukan pada transkrip korpus,")
    print("bukan penilaian manusia bahwa isi dialog pasti relevan.")
    print("-" * 100)
    for case in CASES:
        outcome = evaluate_case(engine, case)
        detected_count += bool(outcome["detected_issue"])
        retrieved_count += bool(outcome["matching_results"])
        print(f"[{case['name']}]")
        print(f"  Tanya: {case['query']}")
        print(f"  Isu dikenali: {'YA' if outcome['detected_issue'] else 'TIDAK'}")
        print(f"  Dialog korpus dengan isu sama di top-5: {len(outcome['matching_results'])}")
        for rank, item in enumerate(outcome["results"], 1):
            issues = ",".join(item["matched_issues"]) or "-"
            print(f"  {rank}. [{item['theme']}] {item.get('title') or '(tanpa judul)'} "
                  f"| {item['match_type']} | isu={issues} | skor={item['score']:.4f}")
        if not outcome["results"]:
            print("  (tidak ada hasil)")
    print("-" * 100)
    print(f"Isu dikenali: {detected_count}/{len(CASES)}")
    print(f"Parafrasa menemukan dialog korpus dengan isu sama: {retrieved_count}/{len(CASES)}")
    print("CATATAN: tiga contoh ini masih terbatas; jangan ditafsirkan sebagai pemahaman bebas.")


if __name__ == "__main__":
    main()
