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
- `data/korpus_inti_joni.txt` — satu-satunya sumber korpus setelah migrasi; memuat pasangan Instruction/Response dan seluruh percakapan multi-giliran beserta metadata jenis, tema, sumber, judul, dan urutan pembicara.
- `data/pengetahuan_dialog.json` — indeks/memori yang dibangun dari korpus inti.
- `scripts/korpus_inti.py` — pembaca dan validator format korpus inti.
- `scripts/migrasi_korpus_inti.py` — migrasi satu kali dari seluruh berkas sumber lama.
- `scripts/belajar_dialog.py` — pembangun indeks memori.
- `src/theme_search.py` — pencarian percakapan berdasarkan tema dan konteks.
- `tests/` — pengujian format, proses belajar, dan pencarian.

## Migrasi satu kali
Jalankan workflow GitHub Actions **Migrasi Korpus Inti Joni** secara manual. Workflow akan:
1. Memuat seluruh pasangan Instruction/Response dan semua berkas percakapan yang terdaftar.
2. Menggabungkannya tanpa mengubah isi, tema, sumber, judul, atau urutan giliran.
3. Membaca ulang korpus inti dan membandingkan setiap pasangan serta transkrip dengan sumber.
4. Hanya jika seluruh validasi dan tes lolos, memensiunkan berkas sumber lama dan agregat `semua_dialog.txt`.
5. Membangun ulang indeks dan membuat pull request agar hasil migrasi dapat ditinjau sebelum digabungkan.

Berkas `semua_dialog.txt` lama adalah agregat dari sumber-sumber tersebut, bukan sumber tambahan; memasukkannya lagi akan menggandakan data.

## Belajar ulang
Setelah PR migrasi digabung, workflow **Belajar Dialog Joni** dijalankan secara manual dari tab Actions. Workflow ini hanya membaca `data/korpus_inti_joni.txt`. Pembelajaran tidak berjalan otomatis dan tidak memiliki batas minimal jumlah entri. Jalur pembelajaran menggunakan Python standar.

## Menjalankan tes
Tidak memerlukan paket pihak ketiga:
```bash
python -m unittest discover -s tests -v
```

## Prinsip pengembangan
Lihat [ATURAN_PENGEMBANGAN.md](ATURAN_PENGEMBANGAN.md).
