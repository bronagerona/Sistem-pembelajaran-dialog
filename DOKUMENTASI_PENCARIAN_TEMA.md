# Mesin Pencarian Tema Joni (eksperimen)

Branch ini menambahkan mesin pencarian mandiri di `src/theme_search.py`.
Mesin ini **tidak menggunakan BM25**, tidak memanggil `DialogRetriever`, dan tidak membutuhkan model eksternal.

## Alur
1. Kenali tema pertanyaan dari istilah pengenal.
2. Hubungkan variasi kata melalui kelompok konsep yang eksplisit.
3. Cari hanya pada percakapan dengan tema yang dikenali.
4. Nilai kecocokan konsep dan isi percakapan, lalu kembalikan transkrip utuh.

Delapan tema awal: Keluarga, Saudara, Tetangga, Pekerjaan, Sekolah, Kampus, Perdagangan, Umum.

Kamus konsep adalah pengetahuan linguistik yang perlu dikembangkan berdasarkan hasil uji. Sistem tidak mengklaim memahami semua parafrasa; ungkapan yang belum ada dalam kamus dapat belum dikenali. Hasil pencarian adalah konteks untuk proses percakapan, bukan jawaban siap pakai.

## Pengujian
Jalankan `python -m unittest discover -s tests -v`.
