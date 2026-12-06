"""Diagnostik pencarian tema dan masalah pada seluruh memori dialog."""
from pathlib import Path

from src.theme_search import ThemeSearch

CASES = [
    ("Saudara", "Kenapa adikku gampang tersinggung kalau aku menasihatinya?"),
    ("Saudara", "Bagaimana supaya kakak dan adik tidak terus berselisih?"),
    ("Keluarga", "Cara membagi waktu antara pekerjaan dan mengurus anak di rumah"),
    ("Keluarga", "Bagaimana membicarakan masalah rumah tangga dengan pasangan?"),
    ("Tetangga", "Apa cara baik menegur warga yang sering membuat kebisingan malam hari?"),
    ("Tetangga", "Bagaimana mengajak orang sekitar ikut kerja bakti?"),
    ("Pekerjaan", "Bagaimana menghadapi pimpinan yang memberi tugas mendadak?"),
    ("Pekerjaan", "Aku kesulitan bekerja sama dengan kolega di kantor"),
    ("Sekolah", "Bagaimana membantu anak memahami materi yang diajarkan wali kelas?"),
    ("Sekolah", "Murid itu takut menghadapi ulangan minggu depan"),
    ("Kampus", "Mahasiswi bingung menentukan topik penelitian untuk tugas akhir"),
    ("Kampus", "Bagaimana meminta arahan pembimbing akademik?"),
    ("Perdagangan", "Apakah pedagang bisa memberi potongan jika membeli banyak?"),
    ("Perdagangan", "Pembeli ingin menawar barang di lapak pasar"),
    ("Umum", "Kami berencana bepergian bersama saat libur panjang"),
    ("Umum", "Hujan deras membuat rencana olahraga pagi tertunda"),
]


def main():
    engine = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    correct = 0
    has_results = 0
    print(f"Percakapan dalam memori: {len(engine.conversations)}")
    print(f"Jumlah kueri diagnostik: {len(CASES)}")
    print("-" * 100)
    for expected, query in CASES:
        detected = engine.detect_themes(query)
        predicted = detected[0]["theme"] if detected else "(tidak dikenal)"
        results = engine.search(query, limit=3)
        correct += predicted == expected
        has_results += bool(results)
        print(f"[{'OK' if predicted == expected else 'CEK'}] {expected} -> {predicted}")
        print(f"  Tanya: {query}")
        for rank, item in enumerate(results, 1):
            issues = ",".join(item["matched_issues"]) or "-"
            terms = ",".join(item["matched_terms"][:8]) or "-"
            print(f"  {rank}. [{item['theme']}] {item.get('title') or '(tanpa judul)'} "
                  f"| skor={item['score']:.4f} | masalah={issues} | istilah={terms}")
        if not results:
            print("  (tidak ada hasil)")
    print("-" * 100)
    print(f"Pengenalan tema top-1: {correct}/{len(CASES)}")
    print(f"Kueri dengan hasil: {has_results}/{len(CASES)}")
    print("CATATAN: ini diagnostik otomatis, bukan ukuran relevansi. Hasil top-3 tetap perlu dinilai manusia.")


if __name__ == "__main__":
    main()
