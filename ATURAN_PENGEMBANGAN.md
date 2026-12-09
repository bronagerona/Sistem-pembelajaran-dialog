# Aturan Pengembangan Sistem Pembelajaran Dialog Joni

Aturan ini berlaku untuk seluruh perubahan kode, data, eksperimen, pengujian, dan kontribusi.

## 1. Batas penggunaan Termux
- DILARANG menggunakan Termux untuk menulis, mengubah, membuat, menghapus, atau mengelola kode proyek.
- Termux hanya boleh digunakan untuk menjalankan dan menguji percakapan Joni secara langsung.
- Pengembangan kode dilakukan melalui GitHub dan alur kerja yang sesuai.
- Pengujian otomatis dan pembelajaran korpus dijalankan melalui GitHub Actions.

## 2. Larangan sistem dialog template
- DILARANG membuat sistem percakapan yang bergantung pada dialog template, bank kalimat siap pakai, skrip percakapan tetap, atau pemilihan jawaban dari daftar kalimat.
- Contoh dialog hanya boleh menjadi data pembelajaran, evaluasi, atau pengujian.
- Hasil pencarian berfungsi sebagai konteks/pengetahuan, bukan jawaban siap pakai yang disalin untuk menggantikan proses percakapan.

## 3. Aturan proses pembelajaran
- Pembelajaran korpus tidak berjalan otomatis.
- Workflow pembelajaran dijalankan secara manual dan boleh digunakan kapan pun data valid tersedia; tidak ada batas minimal 5.000 entri.
- Data sumber tidak boleh dihapus atau ditimpa oleh proses pembentukan indeks.\n- Pensiun sumber lama hanya boleh dilakukan melalui workflow migrasi satu kali yang terpisah, setelah seluruh data digabung, dibaca ulang, dibandingkan dengan sumber, dan tes berhasil; workflow harus membuat pull request untuk ditinjau.\n- Setelah migrasi disetujui, `data/korpus_inti_joni.txt` menjadi satu-satunya sumber korpus; pembentukan indeks hanya membaca berkas ini dan tidak mengubahnya.
- Percakapan multi-giliran harus mempertahankan urutan pembicara dan seluruh giliran yang valid.
- Kegagalan validasi harus menghentikan proses penyimpanan hasil belajar.

## 4. Ketergantungan
- Jalur pembelajaran korpus harus dapat berjalan dengan Python standar.
- Tidak boleh mewajibkan Gemma, GPU, llama.cpp, atau layanan model eksternal untuk membangun indeks dialog.
- Komponen eksperimen yang belum teruji tidak boleh dianggap sebagai mesin percakapan utama.

## 5. Sebelum mengubah proyek
1. Pastikan perubahan tidak melanggar aturan di atas.
2. Tambahkan atau perbarui tes otomatis.
3. Jalankan tes melalui GitHub Actions.
4. Jangan menghubungkan hasil retrieval sebagai jawaban template.
