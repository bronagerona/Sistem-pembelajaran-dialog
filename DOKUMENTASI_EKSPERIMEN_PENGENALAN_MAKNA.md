# Eksperimen Pengenalan Kerangka Makna

## Tujuan

Menguji apakah aturan sederhana dapat mengambil kerangka dangkal dari
pernyataan bahasa Indonesia. Eksperimen ini merupakan tahap sebelum
realisasi kalimat, tetapi belum dihubungkan dengan eksperimen penyusun
kalimat atau mesin pencarian tema.

Contoh:

`Aku belum bisa menghubungi kakakku hari ini.`

Hasil:
- subjek: `Aku`
- aspek: `belum`
- modal: `bisa`
- predikat: `menghubungi`
- pelengkap: `kakakku hari ini`
- negasi: tidak

## Pola yang diuji

- Satu token pertama dianggap sebagai subjek.
- Penanda aspek, negasi, dan modal dikenali setelah subjek.
- Penanda boleh muncul dalam urutan berbeda, tetapi tidak boleh berulang.
- Kata pertama setelah penanda dianggap kepala predikat.
- Sisa kata disimpan sebagai pelengkap tanpa mengklaim fungsi sintaksisnya.

## Batasan

- Hanya pola pernyataan dengan subjek di awal.
- Tidak mengenali subjek majemuk seperti "adik saya" secara benar.
- Tidak memiliki pengetahuan kelas kata; kata pertama setelah penanda
  dianggap kepala predikat meskipun mungkin bukan verba.
- Tidak menentukan apakah pelengkap merupakan objek atau keterangan.
- Tidak menangani pertanyaan, kalimat pasif, inversi, klausa majemuk,
  elipsis, atau struktur bahasa Indonesia yang lebih kompleks.
- Hasil parsing adalah dugaan struktural, bukan pemahaman makna yang pasti.
- Tidak membaca korpus, tidak mencari jawaban, dan tidak membuat respons.

## Pengujian

Jalankan seluruh tes melalui GitHub Actions:

`python -m unittest discover -s tests -v`

Lulus tes hanya membuktikan pola terbatas ini bekerja sesuai aturan yang
ditulis. Ini belum membuktikan Joni memahami percakapan. Jangan
mengintegrasikan modul ini ke runtime utama sebelum evaluasi yang lebih
luas menunjukkan hasilnya cukup akurat.
