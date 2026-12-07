# Mesin Pencarian Tema Joni (eksperimen)

Branch ini menyediakan mesin pencarian mandiri di `src/theme_search.py`.
Mesin pencari ini **tidak menggunakan BM25**, tidak memanggil `DialogRetriever`,
dan tidak membutuhkan model atau layanan eksternal.

## Alur pencarian

1. Kenali tema dari istilah, kelompok konsep, dan bukti masalah yang spesifik.
2. Kenali masalah/tujuan yang sedang dibicarakan melalui kelompok ungkapan terkait.
3. Cari percakapan yang memiliki tema sesuai.
4. Klasifikasikan bukti hasil:
   - **langsung** jika pertanyaan dan dialog cocok pada kelompok masalah yang sama;
   - **berkaitan** jika tidak ada kelompok masalah spesifik, tetapi konsep dan istilah isi cukup kuat cocok;
   - **ditolak** jika hanya berbagi tema atau kata umum tanpa bukti isi yang memadai.
5. Untuk pertanyaan yang sudah mengandung masalah spesifik, hasil tanpa bukti masalah yang sama tidak diloloskan sebagai hasil berkaitan.
6. Hitung kecocokan istilah dengan bentuk kata dasar agar kata berimbuhan dan akarnya tidak dihitung dua kali.
7. Kembalikan transkrip percakapan utuh sebagai konteks, bukan jawaban siap pakai.

Delapan tema awal: Keluarga, Saudara, Tetangga, Pekerjaan, Sekolah, Kampus,
Perdagangan, dan Umum.

## Batasan yang diketahui

- Kelompok masalah dan variasi ungkapannya masih berupa pengetahuan linguistik eksplisit
  yang disusun dan diperbaiki berdasarkan pengujian.
- Jika pertanyaan menyebut masalah spesifik, hasil yang tidak memiliki bukti masalah
  yang sama akan ditolak. Ini mengurangi hasil yang melenceng, tetapi dapat membuat
  pencarian tidak mengembalikan hasil ketika korpus belum memiliki contoh yang sesuai.
- Pengenalan tema bukan bukti bahwa isi dialog relevan. Hasil top-3 perlu diperiksa
  manusia; skrip diagnostik tidak mengklaim metrik relevansi otomatis.
- Klasifikasi langsung/berkaitan masih berbasis kelompok isu, konsep, dan ambang
  kecocokan istilah yang eksplisit; ini belum merupakan pemahaman semantik umum.
- Normalisasi imbuhan masih ringan dan belum memahami seluruh parafrasa atau konteks
  bahasa Indonesia. Tiga variasi parafrasa yang diuji secara khusus mencakup perselisihan
  saudara, gangguan musik malam, serta keseimbangan pekerjaan dan pengasuhan. Lulusnya
  contoh-contoh ini hanya membuktikan dukungan pada variasi yang diuji, bukan pemahaman
  bebas atas semua ungkapan dengan maksud serupa.

## Pengujian

Jalankan `python -m unittest discover -s tests -v`.

Workflow CI juga menjalankan `scripts/evaluasi_mesin_tema.py` terhadap seluruh
memori dialog. Skrip tersebut mencetak top-3 judul, istilah, dan kelompok masalah
yang cocok untuk memudahkan pemeriksaan manual.

## Evaluasi relevansi

Skrip `scripts/evaluasi_relevansi_tema.py` menjalankan 16 kueri yang sama
dan membandingkan tiga hasil teratas dengan label relevansi yang ditinjau manual:

- `2`: isi dialog langsung sesuai dengan masalah/tujuan pertanyaan
- `1`: masih berkaitan, tetapi konteks atau masalahnya tidak sepenuhnya sama
- `0`: tidak dinilai relevan

Penilaian menggunakan pasangan tema dan judul karena nomor ID dapat berulang
pada batch berbeda. Skrip melaporkan Precision@3, Recall@3, MRR@3, dan nDCG@3.
Kueri yang belum memiliki contoh relevan terkonfirmasi ditandai terpisah dan
tidak dimasukkan ke rata-rata Recall/MRR/nDCG.

Label relevansi merupakan penilaian manual awal, bukan kebenaran mutlak.
Jika korpus atau penilaian berubah, label acuan perlu diperiksa kembali.
Workflow CI menjalankan evaluasi ini setelah tes otomatis dan diagnostik tema.

## Uji parafrasa pada korpus nyata

Skrip `scripts/evaluasi_parafrasa_korpus.py` menjalankan tiga kueri parafrasa
langsung terhadap seluruh percakapan yang tersimpan dalam `data/pengetahuan_dialog.json`.
Skrip melaporkan apakah kelompok masalah terdeteksi dan apakah top-5 retrieval
benar-benar memuat dialog korpus dengan kelompok masalah yang sama.

Uji ini berbeda dari tes unit dengan korpus sintetis: sumber hasilnya adalah
memori Joni yang sebenarnya. Namun, hasilnya tetap diagnostik berbasis kelompok
ungkapan eksplisit, bukan penilaian relevansi manusia atau bukti pemahaman bahasa
bebas. Workflow CI menjalankannya setelah evaluasi relevansi.


## Uji generalisasi kueri tertahan

Skrip `scripts/evaluasi_generalisasi_tema.py` menguji delapan kueri baru dengan
susunan kata yang sengaja tidak memakai frasa eksplisit pada `ISSUE_GROUPS`.
Setiap kueri harus bebas dari deteksi kelompok isu eksplisit agar hasilnya tidak
sekadar mengulang frasa yang sudah ditanamkan. Evaluasi memeriksa ketepatan tema
dan apakah dialog acuan yang ditinjau manual muncul di top-5.

Uji ini lebih ketat daripada uji parafrasa sebelumnya, tetapi cakupannya masih
delapan kueri dan dialog acuannya tetap ditetapkan secara manual. Hasilnya harus
dibaca sebagai pemeriksaan generalisasi awal, bukan bukti pemahaman semantik umum.
Workflow CI menjalankan uji ini setelah evaluasi tema, relevansi, dan parafrasa.


## Eksperimen asosiasi kata dari percakapan

Modul `src/semantic_relations.py` membangun dua jenis bukti yang dipisahkan:
(1) asosiasi langsung dari kata yang berdekatan dalam ujaran yang sama, dan
(2) kemiripan distribusi konteks lokal dari vektor PPMI. Asosiasi langsung
memperhitungkan konsistensi pasangan di seluruh ujaran (Jaccard), informasi
konteks (NPMI), serta jumlah ujaran yang mendukungnya. Fitur dari giliran
sebelum dan sesudah diberi penanda arah berbeda agar satu giliran di tengah
tidak membuat dua kata yang berjauhan tampak berkaitan. Kandidat menyertakan
contoh ujaran sumber agar hasilnya dapat diperiksa, bukan hanya menerima angka
kemiripan. Kata dari giliran tetangga tetap menjadi fitur konteks berbobot kecil,
bukan bukti kemunculan langsung. Skrip `scripts/evaluasi_asosiasi_korpus.py`
menampilkan kedua skor, jumlah dukungan, dan contoh bukti dari memori dialog Joni.

Eksperimen ini **belum terhubung ke mesin pencari tema**. Tujuannya menguji
apakah korpus menyediakan bukti hubungan kata sebelum asosiasi dipakai untuk
memperluas kueri. Kata yang tidak pernah muncul dalam korpus tidak akan
mendapat asosiasi. Kemiripan konteks bukan jaminan sinonim atau kesamaan makna;
hasilnya perlu diperiksa dan diuji pada kueri tertahan.

Pasangan evaluasi harus menggunakan kata yang benar-benar muncul dalam korpus.
Kata acuan yang tidak ada tidak boleh dihitung sebagai kegagalan model karena
model memang tidak memiliki contoh untuk dipelajari. Pasangan yang diuji tetap
merupakan petunjuk asosiasi, bukan label sinonim.


### Perbaikan pembelajaran asosiasi kata

Versi awal menggabungkan seluruh dialog menjadi kantong kata, sehingga kata
yang berjauhan dapat dianggap memiliki konteks sama. Versi berikutnya
mempertahankan bentuk kata asli, membatasi konteks pada jendela tiga kata di
sekitar setiap kemunculan, dan menambahkan giliran tetangga dengan bobot sangat
kecil (0,10) agar konteks dialog tetap tersedia tanpa mendominasi. Vektor dibobot dengan PPMI sebelum dibandingkan menggunakan cosine
similarity. Tes khusus memastikan kata yang berjauhan dalam dialog yang sama
tidak otomatis terhubung.

Perubahan ini adalah eksperimen untuk mengurangi kebisingan, bukan bukti bahwa
sistem sudah memahami makna. Evaluasi korpus nyata tetap menjadi penentu apakah
asosiasi yang dihasilkan cukup relevan untuk dipertimbangkan lebih lanjut.


Pada korpus kecil, fitur konteks dengan PMI nonpositif tidak langsung dibuang seluruhnya. Mesin mempertahankannya sebagai jejak berbobot IDF rendah; ini membantu konteks bersama tetap terwakili tanpa memberi bobot besar pada kata yang tersebar luas.


### Penilaian kemiripan konteks

Kemiripan distribusi konteks menggabungkan cosine similarity dengan weighted Jaccard
atas fitur konteks. Cosine menilai keselarasan bobot vektor, sedangkan weighted
Jaccard menilai proporsi bobot fitur yang benar-benar sama. Kombinasi ini diuji
agar konteks bersama tidak terlalu teredam oleh fitur unik masing-masing kata.
Tes unit memeriksa bahwa overlap berbobot simetris dan menghitung bobot fitur
bersama secara proporsional. Hasil korpus nyata tetap harus diperiksa; perubahan
metrik tidak otomatis berarti asosiasi yang muncul sudah benar secara makna.


### Penyaringan bukti konteks

Kemiripan konteks tidak lagi diberikan hanya karena dua kata berbagi satu fitur.
Satu fitur bersama mudah muncul secara kebetulan, khususnya dari konteks giliran
tetangga. Karena itu, asosiasi yang hanya mengandalkan konteks memerlukan
sedikitnya dua fitur konteks bersama. Asosiasi langsung tetap dapat muncul
berdasarkan bukti ujaran yang berdekatan. Tes unit memeriksa kedua sisi aturan:
satu fitur tidak cukup, sedangkan dua fitur bersama dapat menjadi bukti.


### Pemisahan bukti konteks lokal dan giliran tetangga

Fitur konteks dari ujaran sebelum/sesudah tetap disimpan sebagai informasi
tambahan berbobot kecil, tetapi tidak lagi dihitung sebagai bukti kemiripan
distribusi konteks. Perbandingan konteks dan weighted Jaccard hanya memakai
kata-kata dalam jendela lokal di sekitar masing-masing istilah. Syarat minimal
dua fitur bersama juga diterapkan pada fitur lokal tersebut. Dengan demikian,
kemiripan yang hanya berasal dari giliran percakapan yang berdekatan tidak
dapat meloloskan asosiasi konteks. Tes unit memeriksa kasus dua fitur tetangga
bersama dan kasus satu fitur lokal ditambah fitur tetangga.


### Eksperimen pembanding asosiasi kata dan pencarian tema

Skrip `scripts/evaluasi_gabungan_tema_asosiasi.py` membandingkan hasil
pencarian tema asli dengan pencarian yang menerima tambahan maksimal tiga
petunjuk kata dari `SemanticRelations`. Ini hanya eksperimen evaluasi:
`src/theme_search.py` tidak diubah dan kedua mesin belum diintegrasikan.

Ekspansi hanya menerima kandidat dengan similarity minimal 0,08 dan salah
satu bukti berikut: sedikitnya dua ujaran yang memuat pasangan kata secara
berdekatan, atau sedikitnya dua fitur konteks lokal bersama dengan skor
konteks minimal 0,08. Syarat ini merupakan pagar konservatif untuk eksperimen,
bukan jaminan bahwa kata terkait memiliki makna sama.

Evaluasi membandingkan delapan kueri tertahan untuk deteksi tema, pemicu
kelompok isu, dan keberadaan dialog acuan pada top-5. Selain itu, enam belas
kueri berlabel relevansi manual dibandingkan pada P@3, Recall@3, MRR@3, dan
nDCG@3. Label relevansi yang belum lengkap harus dibaca sebagai diagnostik,
bukan kebenaran mutlak. Integrasi baru layak dipertimbangkan jika hasil
gabungan membaik tanpa menambah salah deteksi atau kontaminasi isu.
