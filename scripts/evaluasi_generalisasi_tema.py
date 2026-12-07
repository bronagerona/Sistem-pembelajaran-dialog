"""Uji generalisasi: kueri ditahan dari kamus frasa ISSUE_GROUPS.

Setiap kueri ditulis dengan ungkapan berbeda dan wajib tidak memicu kelompok isu
eksplisit. Evaluasi memeriksa deteksi tema serta apakah dialog acuan yang ditinjau
manual muncul di top-5. Ini diagnostik kecil, bukan bukti pemahaman bahasa umum.
"""
from pathlib import Path

from src.theme_search import ThemeSearch

CASES = [
    {
        "name": "diam setelah adu mulut",
        "theme": "Saudara",
        "query": "Kakak dan adik masih saling diam sejak adu mulut kemarin",
        "relevant": [("Saudara", "Pulang setelah bertengkar")],
    },
    {
        "name": "waktu orang tua dan anak",
        "theme": "Keluarga",
        "query": "Orang tua sulit menyediakan waktu untuk anak karena pekerjaan",
        "relevant": [
            ("Keluarga", "Membagi waktu saat salah satu sibuk"),
            ("Keluarga", "Raka bertanya kenapa orang tua bekerja"),
        ],
    },
    {
        "name": "suara dari rumah sebelah",
        "theme": "Tetangga",
        "query": "Suara dari rumah sebelah mengusik ketenangan warga pada malam hari",
        "relevant": [("Tetangga", "Suara musik terlalu keras")],
    },
    {
        "name": "pembagian tanggung jawab kantor",
        "theme": "Pekerjaan",
        "query": "Rekan satu kantor tidak sepakat mengenai pembagian tanggung jawab",
        "relevant": [
            ("Pekerjaan", "Menyelesaikan salah paham"),
            ("Pekerjaan", "Membagi tugas proyek"),
        ],
    },
    {
        "name": "cemas menghadapi tes",
        "theme": "Sekolah",
        "query": "Siswa merasa cemas saat menghadapi tes di kelas",
        "relevant": [
            ("Sekolah", "Nilai ulangan turun"),
            ("Sekolah", "Membuat jadwal belajar menjelang ujian"),
        ],
    },
    {
        "name": "gagasan penelitian akhir",
        "theme": "Kampus",
        "query": "Mahasiswa mencari gagasan untuk penelitian akhir",
        "relevant": [("Kampus", "Memilih topik skripsi")],
    },
    {
        "name": "meminta harga lebih rendah",
        "theme": "Perdagangan",
        "query": "Pembeli mencoba meminta harga lebih rendah di pasar",
        "relevant": [
            ("Perdagangan", "Menawar ikan"),
            ("Perdagangan", "Menawar harga tas"),
        ],
    },
    {
        "name": "jadwal olahraga dan cuaca",
        "theme": "Umum",
        "query": "Cuaca buruk membuat kegiatan olahraga pagi harus dijadwalkan ulang",
        "relevant": [("Keluarga", "Mengganti jadwal olahraga bersama")],
    },
]


def evaluate(engine, case, limit=5):
    detected = engine.detect_themes(case["query"])
    predicted = detected[0]["theme"] if detected else None
    matched_issue_count = sum(len(item["matched_issues"]) for item in detected)
    results = engine.search(case["query"], limit=limit)
    found = [
        item for item in results
        if (item.get("theme"), item.get("title")) in case["relevant"]
    ]
    return {
        "predicted": predicted,
        "matched_issue_count": matched_issue_count,
        "results": results,
        "found": found,
    }


def main():
    engine = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    correct_theme = 0
    clean_queries = 0
    relevant_found = 0
    print(f"Percakapan dalam memori: {len(engine.conversations)}")
    print(f"Kueri parafrasa tertahan: {len(CASES)}")
    print("Syarat: tidak satu pun kueri boleh memicu frasa ISSUE_GROUPS.")
    print("-" * 100)
    for case in CASES:
        outcome = evaluate(engine, case)
        theme_ok = outcome["predicted"] == case["theme"]
        clean = outcome["matched_issue_count"] == 0
        hit = bool(outcome["found"])
        correct_theme += theme_ok
        clean_queries += clean
        relevant_found += hit
        print(f"[{case['name']}]")
        print(f"  Tanya: {case['query']}")
        print(f"  Tema: {outcome['predicted']} | target: {case['theme']} "
              f"| {'BENAR' if theme_ok else 'SALAH'}")
        print(f"  Isu eksplisit terpicu: {outcome['matched_issue_count']} "
              f"| {'BERSIH' if clean else 'TERKONTAMINASI'}")
        print(f"  Dialog acuan di top-5: {len(outcome['found'])}/{len(case['relevant'])}")
        for rank, item in enumerate(outcome["results"], 1):
            marker = "ACUAN" if (item.get("theme"), item.get("title")) in case["relevant"] else "-"
            print(f"    {rank}. [{marker}] [{item['theme']}] {item.get('title')} "
                  f"| {item['match_type']} | {item['score']:.4f}")
        if not outcome["results"]:
            print("    (tidak ada hasil)")
    print("-" * 100)
    print(f"Deteksi tema benar: {correct_theme}/{len(CASES)}")
    print(f"Kueri bebas frasa isu eksplisit: {clean_queries}/{len(CASES)}")
    print(f"Kueri menemukan minimal satu dialog acuan di top-5: {relevant_found}/{len(CASES)}")
    print("CATATAN: dialog acuan adalah label manual awal; hasil gagal menunjukkan batas generalisasi.")


if __name__ == "__main__":
    main()
