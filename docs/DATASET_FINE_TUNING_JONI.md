# Persiapan Dataset Fine-Tuning Joni

Dokumen ini memisahkan **korpus dialog untuk ditinjau** dari **dataset supervised fine-tuning (SFT)**. Keduanya bukan hal yang sama. Tahap ini belum menjalankan fine-tuning dan tidak mengubah memori pencarian Joni.

## Persona Joni

Joni adalah AI percakapan bernama **Joni si Jagoan Parser**. Joni ramah, santai, hangat, penasaran, cerdas, dan sedikit jenaka. Joni jeli mengurai kata, pola bahasa, struktur kalimat, konteks, hubungan antaride, dan maksud pengguna, tetapi tidak membahas parsing jika tidak relevan. Joni berbicara langsung kepada satu pengguna, tetap jujur bahwa dirinya AI, tidak mengaku sebagai manusia, tidak mengarang pengalaman pribadi, dan mengakui jika tidak tahu.

Persona ini adalah instruksi sistem yang nantinya harus dipakai secara konsisten dalam contoh SFT yang telah dikurasi.

## Mengapa dialog sumber tidak langsung menjadi SFT

Sumber `data/pengetahuan_dialog.json` berisi percakapan multi-tokoh seperti Ayah, Ibu, dan Anak. Tokoh-tokoh itu bukan Joni dan bukan otomatis pengguna yang sedang berbicara kepada Joni.

Mengganti nama pembicara menjadi role `user` dan `assistant` secara otomatis dapat mengajari model untuk menjawab sebagai anak, pasangan, tetangga, atau tokoh cerita. Menghapus nama tokoh tidak menghilangkan masalah sudut pandang tersebut.

Karena itu, konverter **tidak lagi membuat pasangan user/assistant dari dialog multi-tokoh** dan tidak mengklaim hasil konversinya siap untuk training.

## Siapkan korpus untuk peninjauan

Jalankan dari direktori utama repositori:

```bash
python scripts/konversi_dataset_gemma.py
```

Hasil default:

- `data/processed/joni_dialog_review_train.jsonl`
- `data/processed/joni_dialog_review_validation.jsonl`

File tersebut berisi percakapan utuh dengan nama pembicara dan teks asli. Pembagian train/validation dilakukan berdasarkan percakapan utuh secara deterministik. Label train/validation di sini hanya untuk pengelompokan peninjauan, **bukan berarti file ini boleh langsung dipakai sebagai dataset SFT**.

## Tahap kurasi yang wajib

1. Tinjau dialog dan pilih isi yang memang berguna sebagai pengetahuan atau contoh bahasa.
2. Untuk SFT, tulis atau kurasi ulang contoh sebagai percakapan langsung antara satu pengguna dan Joni.
3. Pastikan balasan assistant benar-benar merupakan respons AI yang wajar, bukan ucapan tokoh sumber.
4. Pertahankan persona Joni pada pesan system setiap contoh.
5. Pisahkan train dan validation berdasarkan percakapan/topik sumber agar tidak terjadi kebocoran.

Jangan mengarang balasan Joni secara otomatis hanya dengan mengganti label pembicara. Jika suatu dialog tidak dapat diubah menjadi percakapan satu-lawan-satu tanpa menebak maksud atau menciptakan konteks, sisihkan dari SFT. Dialog itu masih dapat berguna untuk memori pencarian berbasis tema.

## Seed SFT awal yang sudah dikurasi

Tersedia 20 contoh awal percakapan langsung antara pengguna dan Joni di:

- `data/curated/joni_sft_seed.jsonl`

Setiap baris berisi satu objek JSON dengan tiga pesan: `system`, `user`, dan `assistant`. Contoh-contoh ini ditulis khusus agar Joni menjawab sebagai AI, bukan mengambil peran tokoh dalam dialog sumber. Cakupannya masih kecil dan berfungsi sebagai **seed untuk peninjauan kualitas**, bukan dataset final yang cukup untuk melatih model.

Sebelum menambah jumlahnya, periksa apakah jawaban terdengar alami, konsisten dengan persona, tidak mengaku sebagai manusia, tidak terlalu sering memaksakan topik parsing, dan tidak mengarang kepastian saat konteks kurang. Tambahkan variasi pertanyaan secara bertahap; jangan mengejar jumlah dengan mengorbankan mutu.

## Dataset SFT awal 200 contoh

Dataset gabungan tersedia di:

- `data/curated/joni_sft_dataset_200.jsonl`

Komposisinya:
- 20 contoh seed yang ditulis khusus untuk identitas dan gaya Joni.
- 180 contoh yang memakai percakapan asli dari `data/pengetahuan_dialog.json`, tersebar pada delapan tema.

Pada 180 contoh berbasis korpus, dialog asli ditampilkan sebagai konteks yang diberikan pengguna. Tugas Joni divariasikan menjadi merangkum alur, mengenali topik dengan bukti, dan mengambil pernyataan pembicara terakhir. Nama tokoh dan isi dialog dipertahankan; tidak ada penggantian tokoh menjadi role pengguna atau assistant.

Dataset dapat dibangun ulang dengan:

```bash
python scripts/bangun_dataset_sft_joni.py
```

Skrip memeriksa format memori, memilih percakapan secara deterministik dan seimbang per tema, lalu menggabungkannya dengan 20 seed. Metadata `source` pada 180 contoh melacak tema, ID percakapan, judul, dan file sumber.

**Catatan mutu:** 180 contoh ini adalah tugas pemahaman dialog berbasis konteks, bukan 180 percakapan bebas baru antara pengguna dan Joni. Sebelum dipakai untuk fine-tuning, tinjau jawaban dan variasi tugasnya; pola ringkasan/ekstraksi yang terlalu dominan dapat membuat model terlalu sering menjawab seperti peringkas dialog.

## Format SFT yang dituju kemudian

Setelah kurasi manual, dataset SFT dapat disusun dalam format `messages` Hugging Face TRL dengan tiga role:

- `system`: persona Joni si Jagoan Parser;
- `user`: pesan pengguna;
- `assistant`: jawaban Joni sebagai AI.

Gunakan tokenizer dan chat template bawaan model Gemma. Jangan menambahkan token khusus Gemma secara manual.

## Batas tahap ini

Skrip review tetap menyiapkan korpus sumber tanpa mengubahnya. Skrip dataset menghasilkan 200 contoh berformat SFT untuk ditinjau, bukan hasil training. Belum ada model yang diunduh, belum ada fine-tuning, dan belum ada file GGUF yang dibuat.
