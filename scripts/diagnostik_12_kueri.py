"""Diagnostik ulang 12 kueri bahasa alami setelah perubahan pencarian tema."""
from pathlib import Path
from src.theme_search import ThemeSearch

CASES = [
    ("sehari-hari", "Anakku besok ada tes, tapi dari tadi kelihatan murung."),
    ("sehari-hari", "Adik sekarang kalau diajak ngomong selalu menjawab ketus."),
    ("sehari-hari", "Orang sebelah suka memutar suara keras ketika orang sudah mau tidur."),
    ("sehari-hari", "Di kantor aku sering kebagian pekerjaan yang bukan tugasku."),
    ("tersirat", "Sejak kejadian kemarin, mereka belum saling menyapa."),
    ("tersirat", "Setiap pulang kerja, anak-anak sudah tidur."),
    ("tersirat", "Aku sampai harus menutup jendela karena suara dari sebelah."),
    ("tersirat", "Harga yang ditawarkan masih belum cocok dengan uangku."),
    ("luar_domain", "Mengapa planet Saturnus memiliki cincin?"),
    ("luar_domain", "Bagaimana proses fotosintesis berlangsung?"),
    ("luar_domain", "Siapa penemu teori relativitas?"),
    ("luar_domain", "Bagaimana cara kerja mesin pembakaran?"),
]

def main():
    engine = ThemeSearch(Path("data/pengetahuan_dialog.json"))
    totals = {"sehari-hari": 0, "tersirat": 0, "luar_domain": 0}
    print(f"Memori: {len(engine.conversations)} percakapan")
    print("=" * 90)
    for group, query in CASES:
        detected = engine.detect_themes(query)
        results = engine.search(query, limit=3)
        themes = ", ".join(f"{x['theme']}({x['score']:.1f})" for x in detected[:3]) or "-"
        print(f"[{group}] {query}")
        print(f"  Tema terdeteksi: {themes}")
        print(f"  Hasil: {len(results)}")
        for i, item in enumerate(results, 1):
            print(f"    {i}. [{item['theme']}] {item.get('title')} ({item['match_type']})")
        totals[group] += bool(results)
    print("=" * 90)
    for group, count in totals.items():
        print(f"{group}: {count}/{sum(1 for g, _ in CASES if g == group)} kueri menghasilkan dialog")
    print("Catatan: hasil perlu dinilai relevansinya; adanya hasil bukan bukti pemahaman makna.")

if __name__ == "__main__":
    main()
