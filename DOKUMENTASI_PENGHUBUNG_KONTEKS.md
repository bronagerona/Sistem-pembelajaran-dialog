# Penghubung Konteks Joni

 

`src/joni_context.py` menyediakan kelas `JoniContextProvider` sebagai pintu masuk bagi runtime Joni untuk meminta konteks dari memori hasil belajar.

Contoh pemakaian:

```python
from src.joni_context import JoniContextProvider

context_provider = JoniContextProvider()
context = context_provider.get_context("Tetangga memutar musik keras malam hari")
```

Hasil berisi tema terdeteksi, transkrip percakapan relevan, dan pasangan lama yang relevan. Kedua jenis hasil tetap diberi fungsi sebagai konteks pengetahuan, bukan balasan siap pakai. Runtime Joni yang kelak memproses pesan dapat memanggil `get_context()` sebelum proses penyusunan responsnya.

**Batas saat ini:** modul ini adalah adaptor/pintu masuk konteks. Ia belum terhubung ke aplikasi atau runtime percakapan eksternal, karena runtime tersebut belum ada di repositori ini.
