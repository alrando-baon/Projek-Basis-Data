# File: tes_skenario.py
# Uji skenario tanpa tampilan dan tanpa database (seperti Skenario A, B, C di modul).
# Menjalankan:  python tes_skenario.py

import dal
from business import PosService
from decimal import Decimal

dal.reset_database()
s = PosService()
lolos = 0


def cek(nama, kondisi):
    global lolos
    print(("LOLOS  " if kondisi else "GAGAL  ") + nama)
    assert kondisi, nama
    lolos += 1


print("Skenario A: pemesanan normal")
h = s.buka_pesanan(6, 3)
cek("pesanan meja 6 berhasil dibuka oleh pelayan aktif", h.sukses)
id_p = h.data
s.tambah_item(id_p, 1, 2)          # 2 x Spaghetti Carbonara
s.tambah_item(id_p, 4, 1)          # 1 x Iced Americano
p = s.detail_pesanan(id_p)
cek("total = 2 x 35.000 + 22.000 = 92.000", p.total_bayar == Decimal("92000"))
cek("total_bayar sama dengan jumlah subtotal item", p.total_bayar == p.hitung_total())
cek("stok Carbonara berkurang dari 15 menjadi 13", s.menu_dal.get_by_id(1).stok_harian == 13)
h = s.tambah_item(id_p, 1, 1)
cek("menu yang sama menambah jumlah, bukan baris baru", len(s.detail_pesanan(id_p).items) == 2)
h = s.bayar(id_p, 1, Decimal("150000"))
cek("pembayaran tunai berhasil dan kembalian benar", h.sukses and h.data["kembalian"] == Decimal("150000") - Decimal("127000"))

print("Skenario B: pelanggaran aturan bisnis")
cek("pelayan Tidak Aktif ditolak", not s.buka_pesanan(7, 1).sukses)
cek("meja yang masih punya pesanan Belum Lunas ditolak", not s.buka_pesanan(3, 4).sukses)
cek("nomor meja di luar rentang ditolak", not s.buka_pesanan(99, 3).sukses)
cek("pesanan Lunas tidak bisa ditambah item", not s.tambah_item(id_p, 2, 1).sukses)
h2 = s.buka_pesanan(8, 4).data
cek("pesanan tanpa item tidak bisa dibayar", not s.bayar(h2, 1).sukses)
s.tambah_item(h2, 3, 1)
cek("kasir Tidak Aktif ditolak", not s.bayar(h2, 3).sukses)
cek("uang kurang ditolak", not s.bayar(h2, 1, Decimal("1000")).sukses)
cek("jumlah melebihi stok ditolak", not s.tambah_item(h2, 3, 999).sukses)

print("Skenario C: data tidak ditemukan")
cek("pelayan 999 tidak ditemukan", not s.buka_pesanan(9, 999).sukses)
cek("pesanan 999 tidak ditemukan", not s.tambah_item(999, 1, 1).sukses)
cek("menu 999 tidak ditemukan", not s.tambah_item(h2, 999, 1).sukses)

print("Skenario D: pembatalan, stok, dan laporan")
stok_sebelum = s.menu_dal.get_by_id(3).stok_harian
item = s.detail_pesanan(h2).items[0]
cek("pembatalan item berhasil", s.batalkan_item(item.id_detail).sukses)
cek("stok kembali setelah item dibatalkan", s.menu_dal.get_by_id(3).stok_harian == stok_sebelum + 1)
cek("total pesanan kembali 0 setelah item dibatalkan", s.detail_pesanan(h2).total_bayar == 0)
cek("pendapatan kasir 1 pada 2026-11-11 = 234.000 (sama dengan FN_HitungTotalPendapatanStaf)",
    dal.LaporanDAL().pendapatan_kasir(1, __import__("datetime").date(2026, 11, 11)) == Decimal("234000"))

print("Skenario E: data master")
cek("nomor telepon ketiga tidak valid ditolak", not s.tambah_pegawai("kasir", "Uji", "123").sukses)
cek("nomor telepon yang sudah dipakai ditolak", not s.tambah_pegawai("pelayan", "Uji", "087222233343").sukses)
cek("pegawai dengan dua nomor berhasil", s.tambah_pegawai("pelayan", "Uji", "081555000111", "081555000112").sukses)
cek("nama menu kembar ditolak", not s.tambah_menu("iced tea", "Minuman", 10000, 5).sukses)

print("Pemisahan lapisan")
import ast, pathlib
def impor(berkas):
    pohon = ast.parse(pathlib.Path(berkas).read_text(encoding="utf-8"))
    nama = set()
    for n in ast.walk(pohon):
        if isinstance(n, ast.Import): nama |= {a.name.split(".")[0] for a in n.names}
        if isinstance(n, ast.ImportFrom): nama.add((n.module or "").split(".")[0])
    return nama
cek("models.py tidak mengimpor dal, business, atau flask", not (impor("models.py") & {"dal", "business", "flask"}))
cek("business.py tidak mengimpor flask", "flask" not in impor("business.py"))
cek("app.py (UI) tidak mengimpor dal secara langsung", "dal" not in impor("app.py"))
print(f"\nSemua {lolos} pemeriksaan lolos.")
