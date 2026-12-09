# Eksperimen Penyusun Kalimat Joni

## Tujuan

Menguji satu bagian kecil yang berbeda dari eksperimen trigram: menyusun
kalimat dari kerangka makna terstruktur menggunakan urutan unsur kalimat
bahasa Indonesia.

Contoh kerangka:
- subjek: aku
- aspek: belum
- modal: bisa
- predikat: menghubungi
- objek: kakakku
- keterangan: hari ini

Hasil realisasi: "Aku belum bisa menghubungi kakakku hari ini."

## Batas penting

- Ini eksperimen tata bahasa, bukan mesin dialog Joni.
- Pemanggil harus sudah menyediakan unsur makna (subjek, predikat, objek,
  dan keterangan). Modul ini tidak memahami atau mengurai pesan pengguna.
- Modul tidak mencari, menyalin, atau memilih respons dari korpus.
- Tidak ada bank kalimat atau daftar jawaban siap pakai; aturan hanya
  mengurutkan unsur yang diberikan.
- Belum menangani pertanyaan, percakapan, kesepakatan makna, konjugasi,
  imbuhan otomatis, atau variasi sintaksis bahasa Indonesia.
- Belum boleh dihubungkan ke runtime utama.

## Pengujian

Jalankan seluruh tes proyek melalui GitHub Actions:

python -m unittest discover -s tests -v

## Kriteria evaluasi

Eksperimen ini hanya dianggap berhasil pada ruang lingkup sempitnya bila:
1. urutan unsur yang diberikan stabil;
2. aspek, negasi, dan modal ditempatkan sesuai aturan sederhana;
3. input kosong atau struktur tidak valid ditolak;
4. batas bahwa modul tidak memahami pesan tetap terdokumentasi.

Lolos tes tidak membuktikan Joni sudah mampu memahami percakapan atau
menghasilkan balasan yang relevan. Tahap berikutnya, jika eksperimen ini
lolos, adalah menguji bagaimana kerangka makna dapat dikenali dari pesan
tanpa memakai bank template atau jawaban korpus.
