# Eksperimen Pengenalan Makna V2

Modul `src/meaning_frame_v2_experiment.py` menguji penguraian pernyataan
Indonesia dengan aturan yang sengaja konservatif.

## Perilaku yang diuji

- Subjek multi-kata diterima jika diikuti penanda aspek, negasi, atau modal
  yang dikenali.
- Keterangan waktu awal dikenali dari daftar eksplisit, misalnya
  "Besok", "Hari ini", dan "Malam ini".
- "Lagi" diterima sebagai penanda aspek setelah subjek, misalnya "Aku lagi belajar".
- Kalimat perintah yang diawali "Jangan", "Tolong", atau "Silakan" ditolak.
- Pertanyaan dengan atau tanpa tanda tanya ditolak, termasuk "Kamu lagi apa",
  "Siapa nama kamu", "Apakah kamu sudah makan", dan "Berapa harga tiket".
- Variasi pernyataan sehari-hari dan pernyataan emosi sederhana ikut diuji,
  misalnya "Gue nggak ngerti", "Anak itu sedang tidur", dan "Aku sedih banget".
- Perintah dan fragmen umum seperti "Tolong ambilkan air", "Ayo kita makan",
  dan "Capek banget" harus ditolak oleh parser pernyataan.
- Ungkapan santai terbatas seperti "Makasih ya", "Wah keren", "Aduh sakit",
  dan "Hehe lucu" ditolak jika tidak cocok dengan pola pernyataan.
- Tanpa penanda gramatikal, kalimat hanya diterima jika subjek awal adalah
  pronomina dari daftar terbatas. Contoh "Mereka bekerja" diterima.
- Subjek nomina tanpa penanda ditolak, misalnya "Adik saya sakit",
  "Ibu saya memasak", dan "Anak tetangga bermain bola".

## Batasan

- Daftar pronomina, keterangan waktu, kata tanya, dan ungkapan santai terbatas.
- Penolakan setiap kata tanya di dalam kalimat dapat menolak pernyataan yang
  memuat klausa tanya tidak langsung.
- Tokenisasi menghilangkan tanda baca dan belum mengenali kelas kata.
- Predikat belum diverifikasi sebagai verba atau adjektiva.
- `complement` hanya sisa token setelah predikat, belum diklasifikasikan
  sebagai objek atau keterangan.
- Parser tidak membaca korpus, tidak mencari konteks, dan tidak membuat jawaban.

Eksperimen ini berdiri sendiri. Ia tidak mengubah mesin pencarian tema,
penghubung konteks Joni, korpus inti, atau mesin utama. Kelulusan tes hanya
menunjukkan perilaku sesuai pola terbatas yang diuji, bukan pemahaman bahasa
Indonesia secara umum.
