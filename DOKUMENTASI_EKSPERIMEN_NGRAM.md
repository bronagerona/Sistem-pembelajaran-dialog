# Eksperimen n-gram Joni

Eksperimen ini mengukur kemampuan trigram (dua kata konteks) untuk
melanjutkan teks berdasarkan pola urutan kata yang benar-benar muncul
dalam korpus inti.

## Batas penting

- Bukan mesin dialog Joni dan tidak digunakan oleh runtime utama.
- Tidak memilih atau menyalin jawaban dari pasangan Instruction/Response.
- Tidak mengubah korpus inti maupun indeks pengetahuan.
- Jika dua kata terakhir pesan tidak memiliki pola lanjutan di data,
  eksperimen mengembalikan teks kosong; ia tidak menebak dengan fallback.
- Kelanjutan teks bukan jawaban percakapan. Hasilnya harus dinilai sebelum
  pendekatan ini dipertimbangkan untuk pengembangan lebih lanjut.

## Pengujian

Jalankan melalui GitHub Actions dengan seluruh rangkaian tes:

`python -m unittest discover -s tests -v`

Modul ini memakai Python standar dan tidak menambah dependensi eksternal.

## Hasil evaluasi awal pada korpus inti

Evaluasi eksploratif dilakukan terhadap 20 pesan percakapan sehari-hari yang ditulis terpisah dari korpus. Model dilatih dari seluruh ujaran pada korpus inti.

- Ujaran yang dibaca: 16.034.
- Konteks dua kata unik yang terbentuk: 53.007.
- Pesan uji: 20.
- Pesan dengan konteks dua kata yang ditemukan: 14 (70%).
- Pesan yang menghasilkan kelanjutan tidak kosong: 5 dari 20.
- Beberapa kelanjutan yang muncul tidak sesuai dengan maksud pesan, termasuk pesan tentang perasaan sedih yang diteruskan dengan pembahasan kartu akses.

Angka cakupan hanya mengukur apakah dua kata terakhir ditemukan, bukan apakah kelanjutan relevan. Hasil ini menunjukkan bahwa trigram mentah belum layak dipakai sebagai mesin jawaban atau dihubungkan ke runtime Joni. Eksperimen tetap terisolasi; jangan mengintegrasikannya ke mesin dialog utama berdasarkan hasil ini.

Catatan: ini evaluasi eksploratif dengan 20 contoh, bukan tolok ukur kualitas yang komprehensif. Evaluasi lanjutan perlu mencakup variasi tema, parafrasa, kesinambungan beberapa giliran, dan penilaian relevansi oleh manusia.
