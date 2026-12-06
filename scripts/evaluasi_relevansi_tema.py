"""Evaluasi relevansi retrieval memakai penilaian judul dialog yang dikurasi manual.

Label relevansi: 2 = langsung sesuai, 1 = berkaitan tetapi tidak sepenuhnya menjawab,
0/tidak tercantum = tidak dinilai relevan. Judul dan tema dipasangkan karena ID
percakapan dapat berulang pada batch yang berbeda.
"""
from math import log2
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

# Penilaian manual berdasarkan isi dialog dalam korpus. Label 2 berarti contoh
# langsung; 1 berarti masih berkaitan tetapi konteks/masalahnya tidak identik.
JUDGMENTS = {
    0: {("Saudara", "Adik merasa dibandingkan"): 1},
    1: {("Saudara", "Pulang setelah bertengkar"): 2},
    2: {("Keluarga", "Membagi waktu saat salah satu sibuk"): 1,
        ("Keluarga", "Pasangan kelelahan"): 1,
        ("Keluarga", "Raka bertanya kenapa orang tua bekerja"): 1},
    # Belum ditemukan dialog yang secara jelas membahas komunikasi masalah pasangan.
    4: {("Tetangga", "Suara musik terlalu keras"): 2,
        ("Tetangga", "Meminta maaf karena berisik"): 1,
        ("Tetangga", "Suara alat musik dari rumah belakang"): 1},
    5: {("Tetangga", "Jadwal kerja bakti"): 2,
        ("Tetangga", "Kerja bakti dimulai"): 2,
        ("Tetangga", "Menyiapkan konsumsi kerja bakti"): 1},
    6: {("Pekerjaan", "Membagi tugas proyek"): 1,
        ("Pekerjaan", "Menghadapi tugas yang menumpuk"): 1},
    7: {("Pekerjaan", "Menangani keluhan rekan kerja"): 1,
        ("Pekerjaan", "Menyelesaikan salah paham"): 1},
    8: {("Sekolah", "Tidak paham pelajaran"): 1},
    9: {("Sekolah", "Nilai ulangan turun"): 1,
        ("Sekolah", "Membuat jadwal belajar menjelang ujian"): 1},
    10: {("Kampus", "Memilih topik skripsi"): 2},
    11: {("Kampus", "Mengatur jadwal bimbingan"): 2},
    12: {("Perdagangan", "Meminta potongan harga karena membeli banyak"): 2},
    13: {("Perdagangan", "Menawar ikan"): 2,
         ("Perdagangan", "Menawar harga tas"): 2,
         ("Perdagangan", "Menawar alat dapur"): 2},
    14: {("Keluarga", "Menentukan tujuan liburan"): 2,
         ("Keluarga", "Rencana liburan yang berubah"): 1},
    15: {("Keluarga", "Mengganti jadwal olahraga bersama"): 1},
}


def score_results(results, judgments, k=3):
    """Hitung P@k, Recall@k, MRR@k, dan nDCG@k untuk satu kueri."""
    top = results[:k]
    grades = [judgments.get((item.get("theme"), item.get("title")), 0) for item in top]
    relevant_total = sum(1 for grade in judgments.values() if grade > 0)
    relevant_found = sum(1 for grade in grades if grade > 0)
    precision = relevant_found / k
    recall = relevant_found / relevant_total if relevant_total else None
    reciprocal_rank = next((1 / rank for rank, grade in enumerate(grades, 1) if grade > 0), 0.0)
    dcg = sum((2 ** grade - 1) / log2(rank + 1) for rank, grade in enumerate(grades, 1))
    ideal = sorted(judgments.values(), reverse=True)[:k]
    idcg = sum((2 ** grade - 1) / log2(rank + 1) for rank, grade in enumerate(ideal, 1))
    ndcg = dcg / idcg if idcg else None
    return {
        "precision": precision,
        "recall": recall,
        "mrr": reciprocal_rank,
        "ndcg": ndcg,
        "relevant_found": relevant_found,
        "relevant_total": relevant_total,
        "grades": grades,
    }


def _mean(values):
    values = [value for value in values if value is not None]
    return sum(values) / len(values) if values else 0.0


def main():
    engine = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    rows = []
    print(f"Percakapan dalam memori: {len(engine.conversations)}")
    print("Evaluasi relevansi manual untuk 16 kueri (top-3)")
    print("Skala label: 2=langsung sesuai, 1=berkaitan, 0=tidak dinilai relevan")
    print("-" * 100)
    for index, (expected_theme, query) in enumerate(CASES):
        judgments = JUDGMENTS.get(index, {})
        results = engine.search(query, limit=3)
        metrics = score_results(results, judgments, k=3)
        rows.append(metrics)
        print(f"Q{index + 1:02d} [{expected_theme}] {query}")
        if not judgments:
            print("  Label acuan: belum ada dialog relevan yang dikonfirmasi")
        for rank, item in enumerate(results, 1):
            grade = judgments.get((item.get("theme"), item.get("title")), 0)
            print(f"  {rank}. grade={grade} [{item.get('theme')}] {item.get('title')} "
                  f"| skor={item['score']:.4f}")
        if not results:
            print("  (tidak ada hasil)")
        print(f"  P@3={metrics['precision']:.3f} "
              f"Recall@3={metrics['recall'] if metrics['recall'] is not None else 'n/a'} "
              f"MRR@3={metrics['mrr']:.3f} "
              f"nDCG@3={metrics['ndcg'] if metrics['ndcg'] is not None else 'n/a'}")
    print("-" * 100)
    print(f"Rata-rata P@3: {_mean([r['precision'] for r in rows]):.3f}")
    print(f"Rata-rata Recall@3 (kueri berlabel): {_mean([r['recall'] for r in rows]):.3f}")
    print(f"Rata-rata MRR@3 (kueri berlabel): {_mean([r['mrr'] if r['relevant_total'] else None for r in rows]):.3f}")
    print(f"Rata-rata nDCG@3 (kueri berlabel): {_mean([r['ndcg'] for r in rows]):.3f}")
    print(f"Kueri tanpa contoh relevan terkonfirmasi: {sum(not JUDGMENTS.get(i) for i in range(len(CASES)))}/{len(CASES)}")
    print("CATATAN: label adalah penilaian manual awal, bukan kebenaran mutlak. Perlu ditinjau dan diperluas.")


if __name__ == "__main__":
    main()
