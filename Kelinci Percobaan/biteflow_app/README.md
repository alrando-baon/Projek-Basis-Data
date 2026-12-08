# BiteFlow Cafe POS: Tahap 7 (Arsitektur DAL)

Kerangka aplikasi kasir kafe berlapis: **UI, Business Process, dan Data Access Layer (DAL)**
dengan kelas plain object. Database masih simulasi (data di memori, salinan isi `biteflow_db`).
Tahap 8 menyambungkannya ke MySQL dengan SQLAlchemy.

## Menjalankan

    pip install -r requirements.txt
    python app.py                 # web, buka http://127.0.0.1:5000
    python console_app.py         # versi konsol (gaya modul Pertemuan 7)
    python tes_skenario.py        # uji aturan bisnis tanpa tampilan dan tanpa database

## Struktur dan pembagian lapisan

| Berkas | Lapisan | Isi |
|---|---|---|
| `models.py` | Plain objects | `Menu`, `Pelayan`, `Kasir`, `Pesanan`, `DetailPesanan`, objek laporan. Tanpa SQL dan tanpa library database. |
| `dal.py` | Data Access Layer | `MenuDAL`, `PelayanDAL`, `KasirDAL`, `PesananDAL`, `LaporanDAL`. Memetakan baris (tuple) menjadi objek. |
| `business.py` | Business Process | `PosService`: aturan bisnis B1 sampai B12 (daftar di bagian atas berkas). |
| `app.py` + `templates/` + `static/` | Presentation | Halaman web Flask. Hanya memanggil `PosService`. |
| `console_app.py` | Presentation | Antarmuka konsol, memakai lapisan yang sama. |

Aturan arah ketergantungan: UI memanggil Business, Business memanggil DAL, DAL memakai models.
`tes_skenario.py` memeriksa bahwa aturan ini tidak dilanggar.

## Pemetaan ke objek MySQL (untuk Tahap 8)

Setiap method DAL diberi komentar `# nanti:` berisi objek MySQL yang akan dipanggil.

| Method DAL | Objek MySQL |
|---|---|
| `PesananDAL.buat` | `SP_BuatPesanan` |
| `PesananDAL.tambah_item` | `SP_TambahItemPesanan` |
| `PesananDAL.ubah_jumlah` | `SP_UbahJumlahItem` |
| `PesananDAL.batalkan_item` | `SP_BatalkanItemPesanan` |
| `PesananDAL.bayar` | `SP_BayarPesanan` |
| `MenuDAL.tambah_stok` | `SP_TambahStokMenu` |
| `MenuDAL.stok_menipis` | `V_MenuStokMenipis` |
| `LaporanDAL.rekap_kasir` | `V_RekapPenjualanKasir` |
| `LaporanDAL.menu_terlaris` | `V_MenuTerlarisHarian` |
| `LaporanDAL.pendapatan_kasir` | `FN_HitungTotalPendapatanStaf` |

Simulasi di `dal.py` meniru efek trigger (total_bayar dihitung ulang, stok disesuaikan) dan
constraint (CHECK, UNIQUE) dengan `DatabaseError`. Saat tersambung ke MySQL, bagian itu
dikerjakan database sendiri dan hanya isi method DAL yang diganti.

## Menyambungkan ke MySQL nanti

Cukup mengganti isi method di `dal.py` dan `_MockDatabase`; `business.py`, `app.py`, dan
`templates/` tidak berubah. Untuk uji, `PosService` menerima DAL lewat konstruktor.
