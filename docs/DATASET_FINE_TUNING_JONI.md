# Dataset Fine-Tuning Joni

Dokumen ini menjelaskan tahap persiapan dataset. Tahap ini **belum menjalankan fine-tuning** dan tidak mengubah memori pencarian Joni.

## Sumber dan format

Sumber utama adalah `data/pengetahuan_dialog.json`, dengan format `joni-dialog-memory`. Setiap percakapan menyimpan tema, judul, nama pembicara, dan urutan giliran.

Konverter menghasilkan JSONL percakapan yang kompatibel dengan format `messages` Hugging Face TRL:

- pesan `user`: instruksi untuk melanjutkan transkrip beserta seluruh konteks sebelumnya;
- pesan `assistant`: tepat satu giliran berikutnya, termasuk nama pembicara.

Satu percakapan menghasilkan satu contoh untuk setiap giliran setelah giliran pertama. Dengan demikian, model belajar melanjutkan percakapan sambil mempertahankan konteks dan identitas pembicara.

## Jalankan konverter

Dari direktori utama repositori:

```bash
python scripts/konversi_dataset_gemma.py
```

Secara default, hasil disimpan ke:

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

Pembagian dilakukan berdasarkan **percakapan utuh**, bukan berdasarkan giliran. Ini mencegah giliran dari percakapan yang sama tersebar ke data train dan validation. Seed membuat pembagian dapat diulang.

## Batas tujuan dataset

Format ini melatih tugas **melanjutkan transkrip dialog multi-pembicara**. Model akan belajar menghasilkan giliran dengan label pembicara, misalnya `Ibu: ...`. Ini belum sama dengan model asisten satu-lawan-satu yang menjawab pengguna tanpa label pembicara.

Sebelum fine-tuning, contoh hasil perlu ditinjau dan tujuan perilaku model perlu dipastikan. Jangan langsung menganggap hasil konversi sebagai dataset final untuk semua bentuk percakapan.

## Chat template

Jangan menambahkan token khusus Gemma secara manual di file JSONL. Saat training dengan Hugging Face TRL, gunakan tokenizer dan chat template bawaan model agar pesan diformat sesuai model yang dipilih.
