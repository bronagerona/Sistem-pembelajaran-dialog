# Sistem Pembelajaran Dialog Joni

Repositori khusus untuk mengumpulkan, memproses, menyimpan, dan mencari pengetahuan dari dialog sehari-hari Joni.

## Fokus
- Belajar dari korpus dialog, termasuk percakapan multi-giliran.
- Mempertahankan urutan pembicara dan isi percakapan.
- Mencari percakapan utuh berdasarkan tema dan bukti isi dialog.
- Mengambil percakapan relevan sebagai **konteks pembelajaran**.
- Tidak mengubah contoh dialog menjadi bank jawaban atau template balasan.

Repositori ini adalah sistem pembelajaran dan pencarian pengetahuan. Ia **bukan mesin generatif percakapan** dan tidak otomatis menyalin respons dari korpus sebagai balasan.

## Struktur
- `data/dialog_alami_joni_500.txt` — korpus sumber lama yang tetap disimpan, bukan indeks pencarian.
- `data/dialog_keluarga_alami_joni_batch6.txt` — percakapan keluarga multi-giliran.
- `data/pengetahuan_dialog.json` — hasil indeks/memori yang dibangun dari sumber data.
- `scripts/belajar_dialog.py` — parser dan pembangun indeks memori.
- `src/theme_search.py` — pencarian percakapan berdasarkan tema dan konteks.
- `tests/` — pengujian format, proses belajar, dan pencarian.

## Menjalankan tes
Tidak memerlukan paket pihak ketiga:
```bash
python -m unittest discover -s tests -v
```

## Belajar ulang
Pembelajaran **tidak berjalan otomatis**. Workflow GitHub Actions `Belajar Dialog Joni` dijalankan secara manual dari tab Actions. Workflow dapat dijalankan kapan pun korpus valid tersedia; **tidak ada syarat minimal 5.000 entri dialog**. Setiap proses membangun ulang file memori dari seluruh sumber korpus yang terhubung.

## Prinsip pengembangan
Lihat [ATURAN_PENGEMBANGAN.md](ATURAN_PENGEMBANGAN.md).
