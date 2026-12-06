# Sistem Pembelajaran Dialog Joni

Repositori khusus untuk mengumpulkan, memproses, menyimpan, dan mencari pengetahuan dari dialog sehari-hari Joni.

## Fokus
- Belajar dari korpus dialog, termasuk percakapan multi-giliran.
- Mempertahankan urutan pembicara dan isi percakapan.
- Membentuk indeks pencarian BM25 dari pasangan Instruction/Response.
- Mengambil contoh dan percakapan relevan sebagai **konteks pembelajaran**.
- Menyediakan eksperimen Neural Mini berbasis embedding skip-gram ringan, tanpa paket pihak ketiga atau model eksternal.
- Tidak mengubah contoh dialog menjadi bank jawaban atau template balasan.

Repositori ini adalah sistem pembelajaran dan pencarian pengetahuan. Neural Mini menjadi format memori utama yang menyimpan seluruh pengetahuan dialog dan embedding. BM25 tetap menjadi pencarian leksikal di atas memori yang sama. Neural Mini bukan model bahasa generatif dan tidak otomatis menyalin respons dari korpus sebagai balasan. Hasilnya masih eksperimental dan perlu evaluasi sebelum dipakai untuk menentukan konteks utama.

## Struktur
- `data/dialog_alami_joni_500.txt` — pasangan dialog pembelajaran.
- `data/dialog_keluarga_alami_joni_batch6.txt` — percakapan keluarga multi-giliran.
- `data/pengetahuan_dialog.json` — satu-satunya memori utama Neural Mini; menyimpan embedding sekaligus seluruh pengetahuan dialog Joni.
- `scripts/belajar_dialog.py` — parser dan pembangun indeks memori.
- `src/dialog_retriever.py` — membaca satu memori Neural Mini; BM25 mencari kata dan embedding mencari kemiripan makna dari data yang sama.
- `src/neural_mini.py` — Neural Mini untuk mempelajari embedding kata dari korpus.
- `tests/` — pengujian format, proses belajar, dan pencarian.

## Menjalankan tes
Tidak memerlukan paket pihak ketiga:
```bash
python -m unittest discover -s tests -v
```

## Belajar ulang
Pembelajaran **tidak berjalan otomatis**. Workflow GitHub Actions `Belajar Dialog Joni` hanya dapat dijalankan manual dari tab Actions. Workflow menjaga ambang minimal 5.000 entri dialog sebelum hasil baru disimpan.

## Prinsip pengembangan
Lihat [ATURAN_PENGEMBANGAN.md](ATURAN_PENGEMBANGAN.md).
