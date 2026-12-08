# File: business.py
# Lapisan Business Process Layer BiteFlow.
#
# Di sini aturan bisnis kafe divalidasi SEBELUM data dikirim ke DAL.
# Lapisan ini tidak berisi SQL dan tidak berisi kode tampilan.
#
# Aturan bisnis:
#   Pesanan baru
#     B1. Nomor meja harus 1 sampai JUMLAH_MEJA.
#     B2. Pelayan harus terdaftar dan berstatus Aktif.
#     B3. Satu meja hanya boleh punya satu pesanan Belum Lunas.
#   Item pesanan
#     B4. Jumlah harus lebih dari 0.
#     B5. Pesanan yang sudah Lunas tidak boleh diubah.
#     B6. Stok menu harus mencukupi.
#     B7. Menu yang sama tidak dicatat dua kali; jumlahnya ditambahkan.
#   Pembayaran
#     B8. Pesanan harus memiliki minimal satu item.
#     B9. Kasir harus terdaftar dan berstatus Aktif.
#     B10. Pembayaran tunai: uang diterima tidak boleh kurang dari total.
#   Data master
#     B11. Nama menu unik, harga dan stok tidak negatif.
#     B12. Satu pegawai wajib punya minimal 1 dan maksimal 2 nomor telepon
#          (nomor pertama wajib, nomor kedua boleh kosong; 8 sampai 15 digit, unik).

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, List, Optional

from dal import (DatabaseError, MenuDAL, PelayanDAL, KasirDAL, PesananDAL, LaporanDAL)
from models import Menu, Pesanan, RekapKasir, MenuTerlaris, PendapatanHarian

JUMLAH_MEJA = 20
BATAS_STOK_MENIPIS = 5            # sama dengan V_MenuStokMenipis (stok <= 5)
KATEGORI = ["Makanan", "Minuman", "Cemilan"]
POLA_TELP = re.compile(r"^\d{8,15}$")


@dataclass
class Hasil:
    """Hasil sebuah proses bisnis: berhasil atau tidak, pesan, dan data."""
    sukses: bool
    pesan: str
    data: Any = None


def _ok(pesan, data=None):
    return Hasil(True, pesan, data)


def _gagal(pesan):
    return Hasil(False, pesan)


@dataclass
class Ringkasan:
    total_pendapatan: Decimal
    jumlah_lunas: int
    jumlah_aktif: int
    item_terjual: int
    tiket_aktif: List[Pesanan] = field(default_factory=list)
    pendapatan_harian: List[PendapatanHarian] = field(default_factory=list)
    menu_terlaris: List[MenuTerlaris] = field(default_factory=list)
    rekap_kasir: List[RekapKasir] = field(default_factory=list)
    stok_menipis: List[Menu] = field(default_factory=list)


class PosService:
    """Koordinator alur kerja kafe. DAL dikirim lewat konstruktor (dependency
    injection) sehingga aturan bisnis dapat diuji tanpa database."""

    def __init__(self, menu_dal=None, pelayan_dal=None, kasir_dal=None,
                 pesanan_dal=None, laporan_dal=None):
        self.menu_dal = menu_dal or MenuDAL()
        self.pelayan_dal = pelayan_dal or PelayanDAL()
        self.kasir_dal = kasir_dal or KasirDAL()
        self.pesanan_dal = pesanan_dal or PesananDAL()
        self.laporan_dal = laporan_dal or LaporanDAL()

    # ------------------------------------------------------------ pembacaan
    def kategori_menu(self):
        return KATEGORI

    def daftar_menu(self, kategori=None, cari=None) -> List[Menu]:
        menu = self.menu_dal.get_all()
        if kategori in KATEGORI:
            menu = [m for m in menu if m.kategori == kategori]
        if cari:
            menu = [m for m in menu if cari.lower() in m.nama_menu.lower()]
        return sorted(menu, key=lambda m: (KATEGORI.index(m.kategori), m.nama_menu))

    def pesanan_aktif(self) -> List[Pesanan]:
        return self.pesanan_dal.get_all("Belum Lunas")

    def daftar_pesanan(self, status=None) -> List[Pesanan]:
        return self.pesanan_dal.get_all(status if status in ("Lunas", "Belum Lunas") else None)

    def detail_pesanan(self, id_pesanan: int) -> Optional[Pesanan]:
        return self.pesanan_dal.get_by_id(id_pesanan)

    def pelayan_aktif(self):
        return [p for p in self.pelayan_dal.get_all() if p.aktif]

    def kasir_aktif(self):
        return [k for k in self.kasir_dal.get_all() if k.aktif]

    def daftar_pelayan(self):
        return self.pelayan_dal.get_all()

    def daftar_kasir(self):
        return self.kasir_dal.get_all()

    # ------------------------------------------------------------- transaksi
    def buka_pesanan(self, nomor_meja: int, id_pelayan: int) -> Hasil:
        if not 1 <= nomor_meja <= JUMLAH_MEJA:                               # B1
            return _gagal(f"Nomor meja harus antara 1 dan {JUMLAH_MEJA}.")
        pelayan = self.pelayan_dal.get_by_id(id_pelayan)
        if pelayan is None:                                                  # B2
            return _gagal("Pelayan tidak ditemukan.")
        if not pelayan.aktif:
            return _gagal(f"{pelayan.nama_pelayan} berstatus Tidak Aktif dan tidak dapat membuka pesanan.")
        for p in self.pesanan_aktif():                                       # B3
            if p.nomor_meja == nomor_meja:
                return Hasil(False, f"Meja {nomor_meja} masih memiliki pesanan yang belum lunas.", p.id_pesanan)
        try:
            id_baru = self.pesanan_dal.buat(nomor_meja, id_pelayan)
        except DatabaseError as e:
            return _gagal(str(e))
        return _ok(f"Pesanan meja {nomor_meja} dibuka.", id_baru)

    def tambah_item(self, id_pesanan: int, id_menu: int, jumlah: int = 1) -> Hasil:
        if jumlah <= 0:                                                      # B4
            return _gagal("Jumlah harus lebih dari 0.")
        pesanan = self.pesanan_dal.get_by_id(id_pesanan)
        if pesanan is None:
            return _gagal("Pesanan tidak ditemukan.")
        if pesanan.lunas:                                                    # B5
            return _gagal("Pesanan sudah lunas dan tidak dapat diubah.")
        menu = self.menu_dal.get_by_id(id_menu)
        if menu is None:
            return _gagal("Menu tidak ditemukan.")
        if menu.stok_harian < jumlah:                                        # B6
            return _gagal(f"Stok {menu.nama_menu} tinggal {menu.stok_harian}.")
        try:
            ada = next((i for i in pesanan.items if i.id_menu == id_menu), None)
            if ada:                                                          # B7
                self.pesanan_dal.ubah_jumlah(ada.id_detail, ada.jumlah + jumlah)
            else:
                self.pesanan_dal.tambah_item(id_pesanan, id_menu, jumlah)
        except DatabaseError as e:
            return _gagal(str(e))
        return _ok(f"{menu.nama_menu} ditambahkan.")

    def ubah_jumlah(self, id_detail: int, jumlah_baru: int) -> Hasil:
        if jumlah_baru <= 0:
            return _gagal("Jumlah harus lebih dari 0. Gunakan hapus untuk membatalkan item.")
        item = self.pesanan_dal.get_detail(id_detail)
        if item is None:
            return _gagal("Item pesanan tidak ditemukan.")
        pesanan = self.pesanan_dal.get_by_id(item.id_pesanan)
        if pesanan.lunas:
            return _gagal("Pesanan sudah lunas dan tidak dapat diubah.")
        selisih = jumlah_baru - item.jumlah
        if selisih > item.menu.stok_harian:
            return _gagal(f"Stok {item.menu.nama_menu} tinggal {item.menu.stok_harian}.")
        try:
            self.pesanan_dal.ubah_jumlah(id_detail, jumlah_baru)
        except DatabaseError as e:
            return _gagal(str(e))
        return _ok("Jumlah diperbarui.", item.id_pesanan)

    def batalkan_item(self, id_detail: int) -> Hasil:
        item = self.pesanan_dal.get_detail(id_detail)
        if item is None:
            return _gagal("Item pesanan tidak ditemukan.")
        pesanan = self.pesanan_dal.get_by_id(item.id_pesanan)
        if pesanan.lunas:
            return _gagal("Pesanan sudah lunas dan tidak dapat diubah.")
        try:
            self.pesanan_dal.batalkan_item(id_detail)
        except DatabaseError as e:
            return _gagal(str(e))
        return _ok(f"{item.menu.nama_menu} dibatalkan.", item.id_pesanan)

    def bayar(self, id_pesanan: int, id_kasir: int, uang_diterima: Optional[Decimal] = None) -> Hasil:
        pesanan = self.pesanan_dal.get_by_id(id_pesanan)
        if pesanan is None:
            return _gagal("Pesanan tidak ditemukan.")
        if pesanan.lunas:
            return _gagal("Pesanan sudah lunas.")
        if not pesanan.items:                                                # B8
            return _gagal("Pesanan belum memiliki item.")
        kasir = self.kasir_dal.get_by_id(id_kasir)
        if kasir is None:                                                    # B9
            return _gagal("Kasir tidak ditemukan.")
        if not kasir.aktif:
            return _gagal(f"{kasir.nama_kasir} berstatus Tidak Aktif.")
        if uang_diterima is not None and uang_diterima < pesanan.total_bayar:  # B10
            kurang = pesanan.total_bayar - uang_diterima
            return _gagal(f"Uang diterima kurang Rp {int(kurang):,}".replace(",", ".") + ".")
        try:
            total = self.pesanan_dal.bayar(id_pesanan, id_kasir)
        except DatabaseError as e:
            return _gagal(str(e))
        kembalian = (uang_diterima - total) if uang_diterima is not None else Decimal(0)
        return _ok("Pembayaran berhasil.", {"total": total, "kembalian": kembalian})

    # ------------------------------------------------------------ data master
    def tambah_stok(self, id_menu: int, jumlah: int) -> Hasil:
        if jumlah <= 0:
            return _gagal("Jumlah tambah stok harus lebih dari 0.")
        menu = self.menu_dal.get_by_id(id_menu)
        if menu is None:
            return _gagal("Menu tidak ditemukan.")
        self.menu_dal.tambah_stok(id_menu, jumlah)
        return _ok(f"Stok {menu.nama_menu} bertambah {jumlah}.")

    def _validasi_menu(self, nama, kategori, harga):
        nama = (nama or "").strip()
        if not nama or len(nama) > 100:
            return None, "Nama menu wajib diisi (maksimal 100 karakter)."
        if kategori not in KATEGORI:
            return None, "Kategori harus Makanan, Minuman, atau Cemilan."
        try:
            harga = Decimal(str(harga))
        except InvalidOperation:
            return None, "Harga harus berupa angka."
        if harga < 0:                                                        # B11
            return None, "Harga tidak boleh negatif."
        return (nama, kategori, harga), None

    def tambah_menu(self, nama, kategori, harga, stok: int) -> Hasil:
        data, galat = self._validasi_menu(nama, kategori, harga)
        if galat:
            return _gagal(galat)
        if stok < 0:
            return _gagal("Stok tidak boleh negatif.")
        try:
            self.menu_dal.tambah(*data, stok)
        except DatabaseError as e:
            return _gagal(str(e))
        return _ok(f"Menu {data[0]} ditambahkan.")

    def ubah_menu(self, id_menu: int, nama, kategori, harga) -> Hasil:
        data, galat = self._validasi_menu(nama, kategori, harga)
        if galat:
            return _gagal(galat)
        try:
            self.menu_dal.ubah(id_menu, *data)
        except DatabaseError as e:
            return _gagal(str(e))
        return _ok(f"Menu {data[0]} diperbarui.")

    def tambah_pegawai(self, peran: str, nama: str, telp1: str = "", telp2: str = "") -> Hasil:
        nama = (nama or "").strip()
        if not nama or len(nama) > 100:
            return _gagal("Nama pegawai wajib diisi (maksimal 100 karakter).")
        if not (telp1 or "").strip():                                        # B12: minimal 1 nomor
            return _gagal("Nomor telepon utama wajib diisi. Satu pegawai memiliki minimal 1 dan maksimal 2 nomor telepon.")
        nomor = [t.strip() for t in (telp1, telp2) if t and t.strip()]
        if len(set(nomor)) != len(nomor):
            return _gagal("Kedua nomor telepon tidak boleh sama.")
        for n in nomor:                                                      # B12
            if not POLA_TELP.match(n):
                return _gagal(f"Nomor {n} tidak valid. Gunakan 8 sampai 15 digit angka.")
        dal = self.pelayan_dal if peran == "pelayan" else self.kasir_dal if peran == "kasir" else None
        if dal is None:
            return _gagal("Peran harus pelayan atau kasir.")
        try:
            dal.tambah(nama, nomor)
        except DatabaseError as e:
            return _gagal(str(e))
        return _ok(f"{nama} ditambahkan sebagai {peran}.")

    def ubah_status_pegawai(self, peran: str, id_pegawai: int) -> Hasil:
        dal = self.pelayan_dal if peran == "pelayan" else self.kasir_dal if peran == "kasir" else None
        if dal is None:
            return _gagal("Peran harus pelayan atau kasir.")
        orang = dal.get_by_id(id_pegawai)
        if orang is None:
            return _gagal("Pegawai tidak ditemukan.")
        baru = "Tidak Aktif" if orang.aktif else "Aktif"
        dal.ubah_status(id_pegawai, baru)
        nama = getattr(orang, "nama_pelayan", None) or getattr(orang, "nama_kasir")
        return _ok(f"{nama} sekarang {baru}.")

    # ---------------------------------------------------------------- laporan
    def ringkasan(self) -> Ringkasan:
        harian = self.laporan_dal.pendapatan_harian()
        terlaris = self.laporan_dal.menu_terlaris()
        return Ringkasan(
            total_pendapatan=sum((h.total_pendapatan for h in harian), Decimal(0)),
            jumlah_lunas=sum(h.jumlah_pesanan for h in harian),
            jumlah_aktif=len(self.pesanan_aktif()),
            item_terjual=sum(m.total_terjual for m in terlaris),
            tiket_aktif=sorted(self.pesanan_aktif(), key=lambda p: p.tanggal_pesanan),
            pendapatan_harian=harian,
            menu_terlaris=terlaris[:6],
            rekap_kasir=sorted(self.laporan_dal.rekap_kasir(), key=lambda r: -r.total_pendapatan),
            stok_menipis=self.menu_dal.stok_menipis(BATAS_STOK_MENIPIS),
        )