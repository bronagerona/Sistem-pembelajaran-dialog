# Mesin Pencarian Tema Joni (eksperimen)

Branch ini menyediakan mesin pencarian mandiri di `src/theme_search.py`.
Mesin pencari ini **tidak menggunakan BM25**, tidak memanggil `DialogRetriever`,
dan tidak membutuhkan model atau layanan eksternal.

## Alur pencarian

1. Kenali tema dari istilah, kelompok konsep, dan bukti masalah yang spesifik.
2. Kenali masalah/tujuan yang sedang dibicarakan melalui kelompok ungkapan terkait.
3. Cari percakapan yang memiliki tema sesuai.
4. Utamakan kecocokan masalah, lalu kecocokan istilah berbobot frekuensi dokumen dan konsep.
5. Kembalikan transkrip percakapan utuh sebagai konteks, bukan jawaban siap pakai.

Delapan tema awal: Keluarga, Saudara, Tetangga, Pekerjaan, Sekolah, Kampus,
Perdagangan, dan Umum.

## Batasan yang diketahui

- Kelompok masalah dan variasi ungkapannya masih berupa pengetahuan linguistik eksplisit
  yang disusun dan diperbaiki berdasarkan pengujian.
- Jika pertanyaan menyebut masalah spesifik, hasil yang tidak memiliki bukti masalah
  yang sama akan ditolak. Ini mengurangi hasil yang melenceng, tetapi dapat membuat
  pencarian tidak mengembalikan hasil ketika korpus belum memiliki contoh yang sesuai.
- Pengenalan tema bukan bukti bahwa isi dialog relevan. Hasil top-3 perlu diperiksa
  manusia; skrip diagnostik tidak mengklaim metrik relevansi otomatis.
- Normalisasi imbuhan masih ringan dan belum memahami seluruh parafrasa atau konteks
  bahasa Indonesia.

## Pengujian

Jalankan `python -m unittest discover -s tests -v`.

Workflow CI juga menjalankan `scripts/evaluasi_mesin_tema.py` terhadap seluruh
memori dialog. Skrip tersebut mencetak top-3 judul, istilah, dan kelompok masalah
yang cocok untuk memudahkan pemeriksaan manual.
