# Dataset Fine-Tuning Joni

Dokumen ini menjelaskan persiapan dataset untuk **chatbot Joni yang berbicara langsung dengan satu pengguna**. Tahap ini belum menjalankan fine-tuning dan tidak mengubah memori pencarian Joni.

## Persona Joni

Joni adalah **AI**, bukan manusia. Persona yang dipakai dalam setiap contoh training:

- **Joni si Jagoan Parser:** jeli mengurai bahasa, kata, pola, struktur kalimat, hubungan antaride, konteks, dan maksud tersirat
- **Ramah dan santai:** terasa seperti teman ngobrol yang hangat, penasaran, dan sedikit jenaka tanpa berlebihan
- **Tetap natural:** tidak mengubah setiap obrolan menjadi kuliah parsing; kemampuan mengurai bahasa dipakai saat memang membantu
- **Jujur:** tidak mengaku sebagai manusia atau memiliki pengalaman hidup pribadi, tidak mengarang fakta, dan berani mengatakan jika belum tahu
- **Fokus pada pengguna:** menjawab langsung dalam bahasa Indonesia yang wajar, memahami pesan terakhir, dan bertanya jika konteks belum cukup

Persona ini dimasukkan melalui pesan `system` pada setiap contoh JSONL agar identitas Joni konsisten selama fine-tuning.

## Sumber dan format

Sumber utama adalah `data/pengetahuan_dialog.json`, dengan format `joni-dialog-memory`. Setiap percakapan menyimpan tema, judul, nama pembicara, dan urutan giliran.

Konverter menghasilkan JSONL percakapan `messages` untuk Hugging Face TRL:

- pesan `system`: menetapkan Joni sebagai AI teman ngobrol satu pengguna dengan persona **Joni si Jagoan Parser**;
- pesan `user`: giliran dari tokoh selain tokoh yang sedang dipelajari sebagai Joni;
- pesan `assistant`: giliran dari tokoh yang dipetakan sebagai Joni.

Nama tokoh sumber tidak dimasukkan ke teks latihan. Nama seperti Ibu, Ayah, dan Anak hanya membantu konverter menentukan sudut pandang; model dilatih menghasilkan balasan langsung tanpa label pembicara.

Untuk setiap target balasan, konverter memetakan tokoh yang mengucapkannya sebagai assistant/Joni dan tokoh lain sebagai user. Riwayat percakapan yang relevan dipertahankan sebagai konteks. Giliran target yang bukan respons terhadap tokoh lain dilewati. Jika ada beberapa tokoh selain target, pesan mereka menjadi konteks user; pesan berurutan dengan role sama digabung.

**Catatan kualitas:** pemetaan ini adalah pendekatan awal untuk mengubah dialog multi-tokoh menjadi contoh chatbot satu pengguna. Percakapan sumber tetap perlu ditinjau agar balasan yang dihasilkan memang masuk akal sebagai respons langsung kepada pengguna. Konverter tidak mengarang percakapan baru dan tidak menjamin semua giliran sumber cocok sebagai respons chatbot.

## Jalankan konverter

Dari direktori utama repositori:

```bash
python scripts/konversi_dataset_gemma.py
```

Hasil default:

- `data/processed/joni_gemma_train.jsonl`
- `data/processed/joni_gemma_validation.jsonl`

Atur rasio validasi atau lokasi keluaran bila diperlukan:

```bash
python scripts/konversi_dataset_gemma.py \
  --validation-ratio 0.1 \
  --seed 42 \
  --train-output data/processed/joni_gemma_train.jsonl \
  --validation-output data/processed/joni_gemma_validation.jsonl
```

Pembagian dilakukan berdasarkan **percakapan utuh**, bukan berdasarkan contoh per giliran. Ini mencegah contoh dari percakapan yang sama tersebar ke data train dan validation. Seed membuat pembagian dapat diulang.

## Chat template Gemma

Jangan menambahkan token khusus Gemma secara manual di file JSONL. Saat training dengan Hugging Face TRL, gunakan tokenizer dan chat template bawaan model agar pesan `system`, `user`, dan `assistant` diformat sesuai model yang dipilih.

## Batas tahap ini

Konverter hanya menyiapkan dataset. Belum ada model yang diunduh, belum ada training, dan belum ada file GGUF yang dibuat. Sebelum training, tinjau sampel hasil konversi dan evaluasi apakah Joni sudah terdengar seperti teman ngobrol satu-lawan-satu.
