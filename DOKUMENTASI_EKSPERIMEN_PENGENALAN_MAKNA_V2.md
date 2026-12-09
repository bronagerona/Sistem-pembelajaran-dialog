# Eksperimen Pengenalan Makna V2

Modul `src/meaning_frame_v2_experiment.py` menguji penguraian pernyataan
Indonesia dengan aturan yang sengaja konservatif.

## Perilaku yang diuji

- Subjek multi-kata diterima jika diikuti penanda aspek, negasi, atau modal
  yang dikenali.
- Keterangan waktu awal dikenali dari daftar eksplisit, misalnya
  "Besok", "Hari ini", dan "Malam ini".
- "Lagi" diterima sebagai penanda aspek percakapan.
- Kalimat perintah yang diawali "Jangan", "Tolong", atau "Silakan" ditolak.
- Pertanyaan dengan atau tanpa tanda tanya ditolak, termasuk pola "Kamu lagi apa"
  dan "Siapa nama kamu".
- Ungkapan santai yang diawali interjeksi/penanda terbatas seperti "Makasih",
  "Wah", "Aduh", atau "Hehe" ditolak, bukan dipaksa menjadi kerangka pernyataan.
- Tanpa penanda gramatikal, kalimat hanya diterima jika subjek awal adalah
  pronomina dari daftar terbatas. Contoh "Mereka bekerja" diterima.
- Subjek nomina tanpa penanda ditolak, misalnya "Adik saya sakit",
  "Ibu saya memasak", dan "Anak tetangga bermain bola". Parser tidak
  menebak batas subjek dan predikat pada pola tersebut.

## Batasan

- Daftar pronomina, keterangan waktu, penanda pertanyaan, dan ungkapan santai bersifat terbatas.
- Tokenisasi menghilangkan tanda baca dan belum mengenali kelas kata.
- Predikat belum diverifikasi sebagai verba atau adjektiva.
- Penanda yang muncul di dalam frasa lain dapat tetap menimbulkan salah
  analisis; ini bukan parser bahasa Indonesia umum.
- `complement` hanya sisa token setelah predikat, belum diklasifikasikan
  sebagai objek atau keterangan.
- Parser tidak membaca korpus, tidak mencari konteks, dan tidak membuat
  jawaban.

Eksperimen ini berdiri sendiri. Ia tidak mengubah mesin pencarian tema,
penghubung konteks Joni, korpus inti, atau mesin utama. Kelulusan tes hanya
menunjukkan perilaku sesuai pola terbatas yang diuji, bukan pemahaman bahasa
Indonesia secara umum.
