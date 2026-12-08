# File: models.py
# Kelas Plain Object (representasi data murni di memori program).
#
# Aturan lapisan ini:
#   - hanya berisi atribut data, konstruktor, dan method dasar;
#   - TIDAK mengandung SQL dan TIDAK memakai library database apa pun.
#
# Nama kelas dan atribut mengikuti skema final biteflow_db (Tahap 6).
# Rancangan awal memakai satu entitas Staf. Sejak Tahap 5 entitas itu
# dipecah menjadi Pelayan dan Kasir, sehingga di sini ada dua kelas.
#
# Catatan Impedance Mismatch (materi Pertemuan 7):
#   - tabel menyimpan relasi lewat foreign key (id_pelayan, id_kasir, id_menu),
#     sedangkan objek menyimpan referensi langsung (pesanan.pelayan, item.menu);
#   - atribut multivalued no_telp (dua tabel telepon) menjadi satu list di objek;
#   - DECIMAL(10,2) di MySQL dipetakan menjadi Decimal di Python.

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import List, Optional


@dataclass
class Menu:
    id_menu: int
    nama_menu: str
    kategori: str            # Makanan | Minuman | Cemilan
    harga: Decimal
    stok_harian: int

    @property
    def tersedia(self) -> bool:
        return self.stok_harian > 0


@dataclass
class Pelayan:
    id_pelayan: int
    nama_pelayan: str
    status_aktif: str        # Aktif | Tidak Aktif
    no_telp: List[str] = field(default_factory=list)   # 0 sampai 2 nomor

    @property
    def aktif(self) -> bool:
        return self.status_aktif == "Aktif"


@dataclass
class Kasir:
    id_kasir: int
    nama_kasir: str
    status_aktif: str
    no_telp: List[str] = field(default_factory=list)   # 0 sampai 2 nomor

    @property
    def aktif(self) -> bool:
        return self.status_aktif == "Aktif"


@dataclass
class DetailPesanan:
    id_detail: int
    id_pesanan: int
    id_menu: int
    jumlah: int
    subtotal: Decimal
    menu: Optional[Menu] = None          # diisi oleh DAL (object graph)

    @property
    def harga_satuan(self) -> Decimal:
        # harga pada saat transaksi (subtotal menyimpan snapshot harga)
        return self.subtotal / self.jumlah if self.jumlah else Decimal(0)


@dataclass
class Pesanan:
    id_pesanan: int
    tanggal_pesanan: datetime
    nomor_meja: int
    status_pembayaran: str               # Belum Lunas | Lunas
    total_bayar: Decimal
    id_pelayan: int
    id_kasir: Optional[int] = None       # NULL selama belum dibayar
    pelayan: Optional[Pelayan] = None
    kasir: Optional[Kasir] = None
    items: List[DetailPesanan] = field(default_factory=list)

    @property
    def lunas(self) -> bool:
        return self.status_pembayaran == "Lunas"

    @property
    def jumlah_item(self) -> int:
        return sum(i.jumlah for i in self.items)

    def hitung_total(self) -> Decimal:
        return sum((i.subtotal for i in self.items), Decimal(0))


# ---------- objek hasil laporan (setara view di database) ----------
@dataclass
class RekapKasir:                        # V_RekapPenjualanKasir
    id_kasir: int
    nama_kasir: str
    jumlah_pesanan_lunas: int
    total_pendapatan: Decimal


@dataclass
class MenuTerlaris:                      # V_MenuTerlarisHarian (diringkas)
    nama_menu: str
    kategori: str
    total_terjual: int
    total_pendapatan: Decimal


@dataclass
class PendapatanHarian:
    tanggal: datetime
    jumlah_pesanan: int
    total_pendapatan: Decimal
