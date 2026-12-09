# Eksperimen Pengenalan Makna V2

Modul `src/meaning_frame_v2_experiment.py` menguji perbaikan terbatas
atas eksperimen pengenalan makna sebelumnya.

## Perbaikan yang diuji

- Subjek dapat berupa frasa sederhana jika diikuti penanda aspek, negasi,
  atau modal yang dikenali.
- Keterangan waktu awal dikenali dari daftar eksplisit, misalnya
  "Besok", "Hari ini", dan "Malam ini".
- "Lagi" diterima sebagai penanda aspek percakapan.
- Kalimat perintah yang diawali "Jangan", "Tolong", atau "Silakan"
  ditolak, bukan dipaksakan menjadi pola pernyataan.

## Batasan yang disengaja

- Tanpa penanda gramatikal, batas subjek multi-kata belum dapat dipastikan.
  Contoh "Adik saya sakit" masih dapat salah diurai; hasil ini ditandai
  dalam tes agar keterbatasannya terlihat.
- Daftar keterangan waktu dan penanda bersifat terbatas.
- Tokenisasi menghilangkan tanda baca dan belum mengenali kelas kata.
- Predikat belum diverifikasi sebagai verba atau adjektiva.
- Parser tidak membaca korpus, tidak mencari konteks, dan tidak membuat
  jawaban.

Eksperimen ini berdiri sendiri. Ia tidak mengubah mesin pencarian tema,
penghubung konteks Joni, korpus inti, atau mesin utama. Kelulusan tes
hanya menunjukkan perilaku kode sesuai contoh yang diuji, bukan pemahaman
bahasa Indonesia secara umum.
