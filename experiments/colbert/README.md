# Eksperimen Jina-ColBERT-v2 untuk Joni

Eksperimen ini terpisah dari mesin utama. Tidak mengubah `src/theme_search.py`, format memori, workflow belajar, atau jawaban Joni.

## Mengapa model ini dipilih

Jina-ColBERT-v2 memakai *late interaction*: token query dan token dokumen direpresentasikan secara kontekstual, lalu dicocokkan dengan skor MaxSim. Model ini mendukung banyak bahasa; kartu model melaporkan hasil bahasa Indonesia pada MIRACL (NDCG@10 0.547). Itu alasan untuk mengujinya, bukan bukti bahwa ia pasti cocok untuk dialog Joni.

- Model: https://huggingface.co/jinaai/jina-colbert-v2
- Kode dan metode: https://github.com/stanford-futuredata/ColBERT
- Kartu model menyebut 0.6B parameter dan bobot model sekitar 1.1 GB.
- Lisensi model: CC-BY-NC-4.0 (non-komersial). Periksa kesesuaian lisensi sebelum pemakaian di luar eksperimen pribadi/non-komersial.
- Model besar; jangan menganggapnya cocok dijalankan di ponsel. Uji CPU/GPU dan penggunaan memori harus dicatat.

## Batas eksperimen

1. Korpus tetap berupa percakapan utuh. Setiap dokumen adalah judul + seluruh giliran percakapan dalam urutan asli.
2. Hasil retrieval hanya konteks/pengetahuan, bukan jawaban yang disalin.
3. Tidak ada perubahan atau ketergantungan baru pada jalur belajar standar Python.
4. Tidak ada perubahan pada mesin tema, BM25, semantic, atau workflow CI.
5. Tidak ada fine-tuning. Uji awal memakai checkpoint siap pakai.
6. Kueri uji lama dipakai untuk perbandingan awal, lalu harus ditambah kueri baru yang ditahan dan dinilai relevansinya secara manual.
7. Hasil pencarian semantik bisa tetap mengembalikan dokumen yang tidak relevan. Ukur precision@5 / hit@5 dengan label relevansi, jangan hanya melihat apakah ada hasil.

## Menjalankan

Di lingkungan eksperimen terpisah (bukan Termux/ponsel):

```bash
python -m pip install -r experiments/colbert/requirements.txt
python scripts/eksperimen_jina_colbert.py --memory data/pengetahuan_dialog.json --device cpu
```

Pertama kali berjalan, model diunduh dari Hugging Face. Ukur waktu unduh, waktu pemuatan, waktu pengindeksan, waktu per kueri, dan RAM/VRAM. Jalankan dengan `--device cuda` hanya bila GPU CUDA tersedia.

`--device` adalah pilihan perangkat untuk encoder; model tetap dapat gagal bila RAM/VRAM tidak cukup.

## Kriteria lanjut/tidak

Eksperimen belum boleh diintegrasikan ke Joni sampai:
- relevansi hasil pada kueri alami/parafrasa mengungguli baseline yang sama secara konsisten;
- pertanyaan di luar domain tidak menghasilkan hasil yang tampak meyakinkan tetapi salah (perlu ambang penolakan yang diuji);
- pemakaian memori, waktu indeks, dan waktu pencarian dapat diterima;
- lisensi model sesuai dengan tujuan pemakaian.

Tidak ada hasil performa yang diklaim sebelum skrip benar-benar dijalankan pada model dan korpus Joni.
