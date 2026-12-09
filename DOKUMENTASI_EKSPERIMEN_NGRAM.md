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
