# Dokumen Pengembangan Sistem Joni

Tanggal pembaruan: 10 Desember 2026  
Repositori: [bronagerona/Sistem-pembelajaran-dialog](https://github.com/bronagerona/Sistem-pembelajaran-dialog)  
Baseline dokumentasi: `main` pada commit `815d8a24699ec44d806ea8807c98e0639eee668c`.

Dokumen ini menjadi catatan kerja berkelanjutan: menjelaskan tujuan sistem, arsitektur yang benar-benar ada di `main`, riwayat perubahan yang telah digabung, eksperimen yang belum menjadi bagian Joni, hasil validasi yang diketahui, dan pekerjaan berikutnya. Status PR dapat berubah; periksa GitHub sebelum mengambil keputusan berdasarkan status terbaru.

## 1. Tujuan dan posisi Joni

Joni adalah proyek mandiri untuk membangun pengetahuan dari korpus dialog sehari-hari, menyimpan percakapan secara utuh, dan menemukan konteks yang relevan ketika dibutuhkan.

Fokus sistem saat ini adalah **pembelajaran korpus dan pencarian konteks**, bukan mesin generatif percakapan. Hasil pencarian adalah bahan pengetahuan/konteks untuk proses lain. Hasil tersebut tidak boleh langsung disalin sebagai jawaban kepada pengguna.

Joni tidak bergantung pada NLP-Chat, LLM, Gemma, GRU, model neural, GPU, atau layanan model eksternal. Kedua repositori harus tetap berdiri sendiri dan tidak saling mengimpor atau menggabungkan runtime.

## 2. Aturan arsitektur yang wajib dipertahankan

1. Tidak membuat bank jawaban, dialog template, skrip percakapan tetap, atau mekanisme memilih balasan siap pakai dari korpus.
2. Percakapan dalam korpus adalah data pembelajaran dan konteks, bukan template respons.
3. Satu korpus inti menjadi sumber data utama setelah migrasi: `data/korpus_inti_joni.txt`.
4. Indeks/memori hasil belajar disimpan di `data/pengetahuan_dialog.json`; indeks dapat dibangun ulang dari korpus inti.
5. Tetap gunakan satu mesin pencari tema utama. Jangan menambah mesin pencari kedua atau parser/mesin semantik paralel tanpa keputusan arsitektur baru.
6. Jalur pembelajaran harus dapat berjalan dengan Python standar. Tidak mewajibkan model eksternal, GPU, atau layanan berbayar.
7. Pembelajaran korpus dijalankan secara manual melalui GitHub Actions, bukan otomatis setiap ada perubahan.
8. Perubahan kode/data harus disertai tes. GitHub Actions menjadi pemeriksaan utama sebelum perubahan digabung.
9. Jangan menganggap eksperimen terisolasi sebagai kemampuan runtime Joni sebelum ada keputusan integrasi dan pengujian end-to-end.
10. Termux hanya untuk menjalankan dan menguji percakapan Joni secara langsung; bukan untuk mengedit atau mengelola kode proyek.

Rujukan aturan lengkap: [ATURAN_PENGEMBANGAN.md](ATURAN_PENGEMBANGAN.md).

## 3. Arsitektur yang sudah ada di main

### 3.1 Sumber korpus

- `data/korpus_inti_joni.txt`: sumber tunggal setelah migrasi, mencakup pasangan Instruction/Response dan percakapan multi-giliran.
- Metadata jenis data, tema, sumber, judul, isi, dan urutan pembicara dipertahankan.
- Percakapan multi-giliran harus tetap utuh dan urutan pembicaranya tidak boleh berubah.
- Inventaris yang tercatat pada pekerjaan sebelumnya: 1.226 pasangan Instruction/Response dan 496 percakapan keluarga Batch 6. Angka ini adalah catatan inventaris saat pekerjaan tersebut dilakukan, bukan hasil penghitungan ulang pada setiap commit.

### 3.2 Validasi dan pembelajaran

- `scripts/korpus_inti.py`: membaca dan memvalidasi format korpus inti.
- `scripts/belajar_dialog.py`: membangun indeks/memori dari sumber korpus.
- `data/pengetahuan_dialog.json`: hasil indeks/memori yang digunakan oleh mesin pencari.
- Proses belajar tidak mengubah korpus sumber. Kegagalan validasi harus menghentikan penyimpanan hasil.

### 3.3 Mesin pencari tema

- `src/theme_search.py`: mesin pencari tema utama yang sudah masuk ke `main`.
- Pengenalan tema menggunakan istilah eksplisit, kelompok konsep, dan kelompok masalah/isu yang dirumuskan serta diuji.
- Hasil diklasifikasikan sebagai langsung, berkaitan, atau ditolak berdasarkan bukti isi; kesamaan tema atau kata umum saja tidak cukup.
- Mesin mengembalikan percakapan utuh sebagai konteks pengetahuan.
- Mesin ini bukan BM25, bukan DialogRetriever, dan tidak membutuhkan model/layanan eksternal.

Delapan tema awal yang didokumentasikan: Keluarga, Saudara, Tetangga, Pekerjaan, Sekolah, Kampus, Perdagangan, dan Umum.

Dokumentasi rinci: [DOKUMENTASI_PENCARIAN_TEMA.md](DOKUMENTASI_PENCARIAN_TEMA.md).

### 3.4 Penghubung konteks

- `src/joni_context.py` menyediakan `JoniContextProvider`.
- `get_context(pesan)` menjadi pintu masuk untuk meminta tema terdeteksi, percakapan relevan, dan pasangan lama yang relevan.
- Hasil pencarian percakapan maupun pasangan lama tetap ditandai sebagai konteks pengetahuan, bukan balasan siap pakai.
- Batas penting: provider ini belum terhubung ke aplikasi/runtime percakapan eksternal. Repositori belum memiliki runtime percakapan utama yang memproses pesan dan menyusun respons.

Dokumentasi rinci: [DOKUMENTASI_PENGHUBUNG_KONTEKS.md](DOKUMENTASI_PENGHUBUNG_KONTEKS.md).

## 4. Catatan pengembangan yang sudah digabung ke main

Daftar berikut merangkum PR yang tercatat sudah di-merge. PR yang hanya dibuat, ditutup tanpa merge, atau masih terbuka tidak dihitung sebagai fitur aktif.

| PR | Pengembangan yang digabung | Dampak |
|---|---|---|
| #1 | Migrasi sistem pembelajaran dialog Joni ke repositori khusus | Memisahkan komponen pembelajaran, korpus, pencarian, tes, dan workflow dari repo sumber. Hasil retrieval tidak dijadikan jawaban siap pakai. |
| #2 | Perbaikan presisi pencarian konteks | Menolak kecocokan multi-kata yang hanya bertumpu pada satu istilah; menambah tes regresi untuk kasus salah tarik konteks. |
| #4 | Eksperimen penyatuan memori ke Neural Mini (tahap historis) | Pernah menjadi langkah sementara; kemudian arah ini dibatalkan melalui penghapusan Neural Mini pada PR #6. Jangan dianggap sebagai arsitektur sekarang. |
| #6 | Menghapus Neural Mini dan mengembalikan memori BM25 | Menghapus eksperimen neural beserta integrasinya dan memulihkan data dialog. Ini keputusan historis sebelum mesin pencari tema mandiri masuk ke main. |
| #7 | Menggabungkan mesin pencari tema ke main | Memasukkan mesin pencari tema mandiri, tes, evaluasi, dokumentasi, dan workflow; BM25 serta mesin asosiasi semantik dibersihkan dari jalur utama. |
| #10 | Menambahkan Batch 30 dialog alami | Menambahkan 18 percakapan baru pada enam tema, masing-masing delapan giliran, dan validasi batch dalam workflow belajar manual. |
| #13 | Memulihkan Batch 14 dan mencegah duplikasi transkrip | Memulihkan 500 transkrip unik, 100 topik, dan lima variasi judul per topik; menambah tes regresi keunikan. |
| #14 | Menyiapkan format migrasi ke satu korpus inti | Menambahkan format/parser korpus inti, validasi migrasi, dan workflow migrasi terpisah. |
| #15 | Memperbaiki impor skrip migrasi | Menambahkan root repo ke PYTHONPATH agar modul migrasi ditemukan oleh Actions. |
| #16 | Memperbaiki impor saat membangun ulang indeks | Memperbaiki PYTHONPATH pada proses pembangunan indeks setelah migrasi. |
| #17 | Migrasi seluruh korpus ke satu korpus inti | Menggabungkan pasangan Instruction/Response dan percakapan multi-giliran, mempertahankan metadata dan urutan pembicara. |
| #18 | Menyimpan pasangan lama sebagai konteks pengetahuan | Menambahkan `pair_contexts` dan pencarian pasangan; hasil diberi penanda bukan jawaban. |
| #19 | Memperbaiki workflow pembangunan memori | Memperbaiki impor modul saat membangun ulang `data/pengetahuan_dialog.json`. |
| #20 | Menambahkan penghubung konteks Joni | Menambahkan `JoniContextProvider`, tes penggabungan konteks/validasi input, dan dokumentasi cara pemanggilan provider. |

Catatan interpretasi:
- PR #4 adalah tahap historis yang disusul keputusan menghapus Neural Mini pada PR #6. Ia bukan alasan untuk menghidupkan kembali model neural.
- PR #6 mengembalikan BM25 untuk tahap tersebut; PR #7 kemudian membawa mesin pencari tema mandiri ke `main` dan membersihkan BM25 dari jalur utama.
- PR #14–#17 adalah rangkaian persiapan dan pelaksanaan migrasi. Sumber lama hanya dipensiunkan setelah validasi dan perbandingan data dilakukan.
- PR #20 menyediakan adaptor konteks, bukan runtime percakapan lengkap.

## 5. Eksperimen/PR yang belum menjadi fitur Joni

Status di bawah adalah snapshot ketika dokumen ini disusun, 10 Desember 2026. Periksa halaman PR untuk status terkini.

| PR | Eksperimen | Status/catatan |
|---|---|---|
| #8 | Mengurangi salah deteksi tema dari kata generik | Masih terbuka pada snapshot; belum dihitung sebagai perubahan main. |
| #9 | Uji Jina-ColBERT-v2 | Eksperimen terpisah; tidak boleh menggantikan mesin tema. Membutuhkan evaluasi sumber daya, relevansi, dan lisensi; belum dinyatakan layak. |
| #11 | Perbaikan parafrasa keluarga/saudara | Ditutup tanpa merge; jangan dihitung sebagai fitur aktif. |
| #12 | Konverter dataset fine-tuning | Eksperimen dataset di branch; fine-tuning belum dijalankan dan bukan bagian arsitektur Joni. Jangan menganggapnya fitur runtime. |
| #21 | Eksperimen trigram | PR terbuka dan terisolasi; alat ukur kelanjutan teks, bukan mesin dialog. |
| #22 | Eksperimen penyusunan kalimat | PR terbuka dan terisolasi; belum terhubung ke runtime Joni. |
| #23 | Eksperimen pengenalan kerangka makna | PR terbuka dan terisolasi; parser heuristik, bukan pemahaman bahasa umum. |
| #24 | Eksperimen pengenalan makna V2 | PR terbuka dan terisolasi; tidak mengubah mesin utama, korpus, pencarian tema, atau provider. |
| #25 | Perbaikan generalisasi pencarian tema | PR terbuka pada snapshot; menambah variasi isu perselisihan saudara dan melonggarkan bukti konsep secara terukur. Belum menjadi bagian `main` sampai di-merge. |

Jangan memasukkan eksperimen di atas ke daftar kemampuan aktif hanya karena kodenya tersedia pada branch atau PR.

## 6. Pengujian dan validasi

Pengujian yang sudah dibangun dalam repo mencakup:
- validasi format dan isi korpus inti;
- proses belajar/pembangunan indeks;
- pencarian dan deteksi tema;
- cakupan deteksi tema;
- evaluasi relevansi hasil pencarian;
- evaluasi parafrasa terhadap korpus nyata;
- evaluasi generalisasi kueri tertahan;
- penghubung konteks Joni.

Perintah tes lokal yang terdokumentasi:

```bash
python -m unittest discover -s tests -v
```

Workflow GitHub Actions menjalankan unit test dan evaluasi pencarian. Catatan historis yang tersedia menunjukkan workflow run #192 sukses pada commit `1a2c321` tanggal 7 Desember 2026, dengan 9 dari 9 tahap lolos. Hasil tersebut tidak otomatis membuktikan bahwa setiap commit sesudahnya sudah lolos; status harus selalu diperiksa pada SHA yang sedang dinilai.

## 7. Kondisi sistem saat ini

Berdasarkan struktur `main` pada baseline dokumen ini:
- Sistem pembelajaran korpus sudah ada.
- Korpus inti tunggal dan indeks/memori sudah menjadi struktur data utama.
- Mesin pencari tema sudah terintegrasi.
- Pasangan lama dan percakapan multi-giliran dapat disediakan sebagai konteks pengetahuan.
- `JoniContextProvider` sudah tersedia sebagai antarmuka pengambilan konteks.
- Runtime percakapan end-to-end yang menerima pesan, mengelola giliran, memutuskan tindakan, dan menghasilkan respons belum tersedia di repo ini.
- Karena runtime belum ada, Joni belum boleh diklaim sudah menjadi asisten percakapan yang mampu menjawab secara mandiri.

## 8. Pekerjaan berikutnya

Urutan kerja yang disarankan berdasarkan batas arsitektur saat ini:

1. Selesaikan evaluasi PR pencarian tema yang masih terbuka. Pastikan perubahan tidak membuat pencarian terlalu longgar dan tidak mengurangi kemampuan abstain.
2. Tetapkan kontrak data keluaran `JoniContextProvider` agar pemanggil dapat memahami tema, bukti, transkrip, pasangan, dan alasan hasil diterima/ditolak.
3. Rancang runtime percakapan Joni sebagai komponen tersendiri yang menggunakan provider sebagai sumber konteks, bukan menyalin respons korpus.
4. Tentukan bagaimana runtime mengelola giliran, identitas pembicara, konteks percakapan, ketidakpastian, dan kondisi ketika informasi tidak tersedia.
5. Buat evaluasi end-to-end yang mengukur apakah respons benar-benar didukung konteks dan apakah sistem abstain saat bukti tidak cukup.
6. Pertahankan tes regresi dan jalankan GitHub Actions pada commit terbaru sebelum merge.

Pekerjaan tersebut adalah rencana, bukan klaim bahwa fitur-fitur itu sudah selesai.

## 9. Format pencatatan perubahan selanjutnya

Setiap pengembangan baru harus menambahkan catatan dengan format berikut:

- **Tanggal:**
- **PR/commit:**
- **Tujuan:**
- **Berkas/modul yang diubah:**
- **Perilaku yang ditambahkan/diperbaiki:**
- **Tes yang ditambahkan/dijalankan:**
- **Hasil CI dan SHA yang diperiksa:**
- **Status:** merged / terbuka / ditutup tanpa merge
- **Dampak terhadap arsitektur:**
- **Batasan yang masih ada:**

Perbarui tabel riwayat pada Bagian 4 hanya setelah PR benar-benar digabung ke `main`. Catat eksperimen pada Bagian 5 sampai ada keputusan eksplisit untuk mengintegrasikannya.

---

**Prinsip utama:** Joni belajar dan mencari konteks dari korpus. Korpus bukan bank jawaban. Mesin pencari tema bukan generator respons. Eksperimen bukan fitur utama sebelum diuji dan diintegrasikan. Joni tetap proyek mandiri.
