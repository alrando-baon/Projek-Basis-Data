# File: dal.py
# Lapisan Data Access Layer (DAL) BiteFlow, versi MySQL (Tahap 8).
#
# Semua SQL ada di berkas ini. Tanda tangan method SAMA dengan versi simulasi
# (Tahap 7), jadi business.py, app.py, console_app.py, dan templates/ tidak
# perlu diubah.
#
# Skema biteflow_db (Pembuatan_tabel.sql) tidak memiliki trigger maupun stored
# procedure, sehingga pekerjaan yang dulu ditiru simulasi dilakukan di sini
# dalam SATU transaksi:
#   - subtotal item dihitung dari harga menu,
#   - stok menu dikurangi / dikembalikan,
#   - pesanan.total_bayar dihitung ulang dari detail_pesanan.
# Bila salah satu langkah gagal, seluruh transaksi di-ROLLBACK.
#
# Koneksi diatur lewat variabel lingkungan BITEFLOW_DB_URL, contoh:
#   mysql+pymysql://root:PASSWORD@localhost:3306/biteflow_db?charset=utf8mb4

import os
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import bindparam, create_engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from models import (Menu, Pelayan, Kasir, DetailPesanan, Pesanan,
                    RekapKasir, MenuTerlaris, PendapatanHarian)

DB_URL = os.environ.get(
    "BITEFLOW_DB_URL",
    "mysql+pymysql://root:baonferdinand19@localhost:3306/biteflow_db?charset=utf8mb4")

_engine = create_engine(DB_URL, pool_pre_ping=True)


class DatabaseError(Exception):
    """Pelanggaran aturan yang ditolak MySQL (CHECK, UNIQUE, FK) atau data tidak ditemukan."""


# Nama constraint di Pembuatan_tabel.sql -> pesan yang mudah dibaca
_PESAN_CONSTRAINT = {
    "uq_menu_nama": "Nama menu sudah dipakai.",
    "chk_menu_harga": "Harga tidak boleh negatif.",
    "chk_menu_stok": "Stok menu tidak mencukupi atau bernilai negatif.",
    "chk_pesanan_meja": "Nomor meja harus lebih dari 0.",
    "chk_pesanan_total": "Total bayar tidak boleh negatif.",
    "chk_pesanan_lunas_kasir": "Pesanan Lunas wajib memiliki kasir.",
    "uq_detail_pesanan_menu": "Menu sudah ada pada pesanan ini.",
    "chk_detail_jumlah": "Jumlah harus lebih dari 0.",
    "chk_detail_subtotal": "Subtotal tidak boleh negatif.",
    "uq_telepon_kasir_no": "Nomor telepon sudah dipakai kasir lain.",
    "uq_telepon_pelayan_no": "Nomor telepon sudah dipakai pelayan lain.",
    "chk_telepon_kasir_urutan": "Maksimal dua nomor telepon per kasir.",
    "chk_telepon_pelayan_urutan": "Maksimal dua nomor telepon per pelayan.",
    "fk_pesanan_pelayan": "Pelayan tidak ditemukan.",
    "fk_pesanan_kasir": "Kasir tidak ditemukan.",
    "fk_detail_menu": "Menu tidak ditemukan atau masih dipakai pesanan.",
    "fk_detail_pesanan": "Pesanan tidak ditemukan.",
}


def _terjemah(galat) -> str:
    asli = str(galat.orig)
    for nama, pesan in _PESAN_CONSTRAINT.items():
        if nama in asli:
            return pesan
    return f"Pelanggaran aturan database: {asli}"


@contextmanager
def _transaksi():
    """Satu transaksi: COMMIT bila selesai, ROLLBACK bila ada kesalahan."""
    try:
        with _engine.begin() as conn:
            yield conn
    except DatabaseError:
        raise
    except IntegrityError as e:
        raise DatabaseError(_terjemah(e)) from e
    except DBAPIError as e:
        raise DatabaseError(f"Kesalahan database: {e.orig}") from e


def _baca(sql, **params):
    """Menjalankan SELECT dan mengembalikan list dict."""
    with _engine.connect() as conn:
        return [dict(r) for r in conn.execute(text(sql), params).mappings()]


def _baca_satu(sql, **params):
    hasil = _baca(sql, **params)
    return hasil[0] if hasil else None


def reset_database():
    raise DatabaseError("reset_database hanya tersedia di versi simulasi (dal_simulasi.py). "
                        "Jangan menghapus data biteflow_db dari kode aplikasi.")


# ---------------------------------------------------------------------------
#  MenuDAL
# ---------------------------------------------------------------------------
class MenuDAL:
    _KOLOM = "id_menu, nama_menu, kategori, harga, stok_harian"

    @staticmethod
    def _petakan(r) -> Menu:
        return Menu(id_menu=r["id_menu"], nama_menu=r["nama_menu"], kategori=r["kategori"],
                    harga=r["harga"], stok_harian=r["stok_harian"])

    # READ
    def get_all(self) -> List[Menu]:
        return [self._petakan(r) for r in
                _baca(f"SELECT {self._KOLOM} FROM menu ORDER BY kategori, nama_menu")]

    def get_by_id(self, id_menu: int) -> Optional[Menu]:
        r = _baca_satu(f"SELECT {self._KOLOM} FROM menu WHERE id_menu = :id", id=id_menu)
        return self._petakan(r) if r else None

    def stok_menipis(self, batas: int) -> List[Menu]:
        return [self._petakan(r) for r in
                _baca(f"SELECT {self._KOLOM} FROM menu WHERE stok_harian <= :batas "
                      "ORDER BY stok_harian, nama_menu", batas=batas)]

    # CREATE
    def tambah(self, nama_menu: str, kategori: str, harga: Decimal, stok: int) -> int:
        with _transaksi() as conn:
            hasil = conn.execute(
                text("INSERT INTO menu (nama_menu, kategori, harga, stok_harian) "
                     "VALUES (:nama, :kategori, :harga, :stok)"),
                {"nama": nama_menu, "kategori": kategori, "harga": harga, "stok": stok})
            return hasil.lastrowid

    # UPDATE
    def ubah(self, id_menu: int, nama_menu: str, kategori: str, harga: Decimal) -> None:
        with _transaksi() as conn:
            hasil = conn.execute(
                text("UPDATE menu SET nama_menu = :nama, kategori = :kategori, harga = :harga "
                     "WHERE id_menu = :id"),
                {"nama": nama_menu, "kategori": kategori, "harga": harga, "id": id_menu})
            if hasil.rowcount == 0:
                raise DatabaseError("Menu tidak ditemukan")

    def tambah_stok(self, id_menu: int, jumlah: int) -> None:
        with _transaksi() as conn:
            hasil = conn.execute(
                text("UPDATE menu SET stok_harian = stok_harian + :jumlah WHERE id_menu = :id"),
                {"jumlah": jumlah, "id": id_menu})
            if hasil.rowcount == 0:
                raise DatabaseError("Menu tidak ditemukan")


# ---------------------------------------------------------------------------
#  Pelayan dan Kasir (atribut multivalued no_telp dari tabel telepon_*)
# ---------------------------------------------------------------------------
class _PegawaiDAL:
    tabel = ""            # "pelayan" | "kasir"
    kolom_id = ""
    kolom_nama = ""
    tabel_telp = ""
    kelas = None
    # Nilai di atas hanya diisi oleh subkelas tetap (bukan input pengguna),
    # sehingga aman dipakai untuk menyusun nama tabel/kolom pada f-string.

    def _petakan(self, r, telepon):
        return self.kelas(**{self.kolom_id: r[self.kolom_id], self.kolom_nama: r[self.kolom_nama],
                             "status_aktif": r["status_aktif"], "no_telp": telepon})

    def _telepon_semua(self):
        peta = {}
        for r in _baca(f"SELECT {self.kolom_id} AS id, no_telp FROM {self.tabel_telp} "
                       f"ORDER BY {self.kolom_id}, urutan"):
            peta.setdefault(r["id"], []).append(r["no_telp"])
        return peta

    # READ
    def get_all(self):
        telepon = self._telepon_semua()
        baris = _baca(f"SELECT {self.kolom_id}, {self.kolom_nama}, status_aktif "
                      f"FROM {self.tabel} ORDER BY {self.kolom_id}")
        return [self._petakan(r, telepon.get(r[self.kolom_id], [])) for r in baris]

    def get_by_id(self, id_pegawai):
        r = _baca_satu(f"SELECT {self.kolom_id}, {self.kolom_nama}, status_aktif "
                       f"FROM {self.tabel} WHERE {self.kolom_id} = :id", id=id_pegawai)
        if r is None:
            return None
        nomor = [t["no_telp"] for t in
                 _baca(f"SELECT no_telp FROM {self.tabel_telp} WHERE {self.kolom_id} = :id "
                       "ORDER BY urutan", id=id_pegawai)]
        return self._petakan(r, nomor)

    # CREATE (pegawai + nomor teleponnya dalam satu transaksi)
    def tambah(self, nama, no_telp):
        if len(no_telp) > 2:
            raise DatabaseError("Maksimal dua nomor telepon per pegawai.")
        with _transaksi() as conn:
            id_baru = conn.execute(
                text(f"INSERT INTO {self.tabel} ({self.kolom_nama}) VALUES (:nama)"),
                {"nama": nama}).lastrowid
            for urutan, nomor in enumerate(no_telp, start=1):
                conn.execute(
                    text(f"INSERT INTO {self.tabel_telp} ({self.kolom_id}, urutan, no_telp) "
                         "VALUES (:id, :urutan, :nomor)"),
                    {"id": id_baru, "urutan": urutan, "nomor": nomor})
            return id_baru

    # UPDATE (pegawai tidak pernah dihapus, hanya dinonaktifkan)
    def ubah_status(self, id_pegawai, status):
        with _transaksi() as conn:
            hasil = conn.execute(
                text(f"UPDATE {self.tabel} SET status_aktif = :status WHERE {self.kolom_id} = :id"),
                {"status": status, "id": id_pegawai})
            if hasil.rowcount == 0:
                raise DatabaseError("Pegawai tidak ditemukan")


class PelayanDAL(_PegawaiDAL):
    tabel, kolom_id, kolom_nama, tabel_telp, kelas = (
        "pelayan", "id_pelayan", "nama_pelayan", "telepon_pelayan", Pelayan)


class KasirDAL(_PegawaiDAL):
    tabel, kolom_id, kolom_nama, tabel_telp, kelas = (
        "kasir", "id_kasir", "nama_kasir", "telepon_kasir", Kasir)


# ---------------------------------------------------------------------------
#  PesananDAL: merakit object graph Pesanan -> Pelayan, Kasir, item -> Menu
# ---------------------------------------------------------------------------
_SQL_PESANAN = """
    SELECT p.id_pesanan, p.tanggal_pesanan, p.nomor_meja, p.status_pembayaran, p.total_bayar,
           p.id_pelayan, p.id_kasir,
           pl.nama_pelayan, pl.status_aktif AS status_pelayan,
           k.nama_kasir,    k.status_aktif  AS status_kasir
    FROM pesanan p
    JOIN pelayan pl ON pl.id_pelayan = p.id_pelayan
    LEFT JOIN kasir k ON k.id_kasir = p.id_kasir
"""

_SQL_DETAIL = """
    SELECT d.id_detail, d.id_pesanan, d.id_menu, d.jumlah, d.subtotal,
           m.nama_menu, m.kategori, m.harga, m.stok_harian
    FROM detail_pesanan d
    JOIN menu m ON m.id_menu = d.id_menu
"""


def _item_dari(r) -> DetailPesanan:
    menu = Menu(id_menu=r["id_menu"], nama_menu=r["nama_menu"], kategori=r["kategori"],
                harga=r["harga"], stok_harian=r["stok_harian"])
    return DetailPesanan(id_detail=r["id_detail"], id_pesanan=r["id_pesanan"], id_menu=r["id_menu"],
                         jumlah=r["jumlah"], subtotal=r["subtotal"], menu=menu)


def _hitung_ulang_total(conn, id_pesanan):
    """Pengganti trigger: total_bayar = jumlah seluruh subtotal item."""
    conn.execute(
        text("UPDATE pesanan SET total_bayar = "
             "(SELECT COALESCE(SUM(subtotal), 0) FROM detail_pesanan WHERE id_pesanan = :id) "
             "WHERE id_pesanan = :id"),
        {"id": id_pesanan})


class PesananDAL:
    def _rakit(self, baris_pesanan) -> List[Pesanan]:
        """Mengubah baris pesanan menjadi objek Pesanan lengkap (2 query, bukan N+1)."""
        if not baris_pesanan:
            return []
        ids = [r["id_pesanan"] for r in baris_pesanan]
        stmt = text(_SQL_DETAIL + " WHERE d.id_pesanan IN :ids ORDER BY d.id_detail") \
            .bindparams(bindparam("ids", expanding=True))
        with _engine.connect() as conn:
            detail = [dict(r) for r in conn.execute(stmt, {"ids": ids}).mappings()]
        per_pesanan = {}
        for d in detail:
            per_pesanan.setdefault(d["id_pesanan"], []).append(_item_dari(d))
        hasil = []
        for r in baris_pesanan:
            kasir = (Kasir(r["id_kasir"], r["nama_kasir"], r["status_kasir"])
                     if r["id_kasir"] else None)
            hasil.append(Pesanan(
                id_pesanan=r["id_pesanan"], tanggal_pesanan=r["tanggal_pesanan"],
                nomor_meja=r["nomor_meja"], status_pembayaran=r["status_pembayaran"],
                total_bayar=r["total_bayar"], id_pelayan=r["id_pelayan"], id_kasir=r["id_kasir"],
                pelayan=Pelayan(r["id_pelayan"], r["nama_pelayan"], r["status_pelayan"]),
                kasir=kasir, items=per_pesanan.get(r["id_pesanan"], [])))
        return hasil

    # ----- READ -----
    def get_all(self, status: Optional[str] = None) -> List[Pesanan]:
        if status is None:
            baris = _baca(_SQL_PESANAN + " ORDER BY p.tanggal_pesanan DESC")
        else:
            baris = _baca(_SQL_PESANAN + " WHERE p.status_pembayaran = :status "
                          "ORDER BY p.tanggal_pesanan DESC", status=status)
        return self._rakit(baris)

    def get_by_id(self, id_pesanan: int) -> Optional[Pesanan]:
        baris = _baca(_SQL_PESANAN + " WHERE p.id_pesanan = :id", id=id_pesanan)
        return self._rakit(baris)[0] if baris else None

    def get_detail(self, id_detail: int) -> Optional[DetailPesanan]:
        r = _baca_satu(_SQL_DETAIL + " WHERE d.id_detail = :id", id=id_detail)
        return _item_dari(r) if r else None

    # ----- CREATE -----
    def buat(self, nomor_meja: int, id_pelayan: int) -> int:
        with _transaksi() as conn:
            return conn.execute(
                text("INSERT INTO pesanan (nomor_meja, id_pelayan) VALUES (:meja, :pelayan)"),
                {"meja": nomor_meja, "pelayan": id_pelayan}).lastrowid

    def tambah_item(self, id_pesanan: int, id_menu: int, jumlah: int) -> None:
        with _transaksi() as conn:
            # kunci baris menu agar dua kasir tidak memesan stok terakhir bersamaan
            menu = conn.execute(
                text("SELECT stok_harian FROM menu WHERE id_menu = :id FOR UPDATE"),
                {"id": id_menu}).mappings().first()
            if menu is None:
                raise DatabaseError("Menu tidak ditemukan")
            if menu["stok_harian"] < jumlah:
                raise DatabaseError(_PESAN_CONSTRAINT["chk_menu_stok"])
            conn.execute(
                text("INSERT INTO detail_pesanan (id_pesanan, id_menu, jumlah, subtotal) "
                     "SELECT :pesanan, id_menu, :jumlah, harga * :jumlah FROM menu WHERE id_menu = :menu"),
                {"pesanan": id_pesanan, "menu": id_menu, "jumlah": jumlah})
            conn.execute(
                text("UPDATE menu SET stok_harian = stok_harian - :jumlah WHERE id_menu = :menu"),
                {"jumlah": jumlah, "menu": id_menu})
            _hitung_ulang_total(conn, id_pesanan)

    # ----- UPDATE -----
    def ubah_jumlah(self, id_detail: int, jumlah_baru: int) -> None:
        if jumlah_baru <= 0:
            raise DatabaseError(_PESAN_CONSTRAINT["chk_detail_jumlah"])
        with _transaksi() as conn:
            d = conn.execute(
                text("SELECT id_pesanan, id_menu, jumlah, subtotal FROM detail_pesanan "
                     "WHERE id_detail = :id FOR UPDATE"), {"id": id_detail}).mappings().first()
            if d is None:
                raise DatabaseError("Item pesanan tidak ditemukan")
            stok = conn.execute(
                text("SELECT stok_harian FROM menu WHERE id_menu = :id FOR UPDATE"),
                {"id": d["id_menu"]}).scalar_one()
            selisih = jumlah_baru - d["jumlah"]
            if stok - selisih < 0:
                raise DatabaseError(_PESAN_CONSTRAINT["chk_menu_stok"])
            harga_satuan = d["subtotal"] / d["jumlah"]          # harga saat transaksi
            subtotal_baru = (harga_satuan * jumlah_baru).quantize(Decimal("0.01"))
            conn.execute(
                text("UPDATE detail_pesanan SET jumlah = :jumlah, subtotal = :subtotal "
                     "WHERE id_detail = :id"),
                {"jumlah": jumlah_baru, "subtotal": subtotal_baru, "id": id_detail})
            conn.execute(
                text("UPDATE menu SET stok_harian = stok_harian - :selisih WHERE id_menu = :menu"),
                {"selisih": selisih, "menu": d["id_menu"]})
            _hitung_ulang_total(conn, d["id_pesanan"])

    def bayar(self, id_pesanan: int, id_kasir: int) -> Decimal:
        with _transaksi() as conn:
            p = conn.execute(
                text("SELECT total_bayar, status_pembayaran FROM pesanan "
                     "WHERE id_pesanan = :id FOR UPDATE"), {"id": id_pesanan}).mappings().first()
            if p is None:
                raise DatabaseError("Pesanan tidak ditemukan")
            if p["status_pembayaran"] == "Lunas":
                raise DatabaseError("Pesanan sudah lunas")
            conn.execute(
                text("UPDATE pesanan SET status_pembayaran = 'Lunas', id_kasir = :kasir "
                     "WHERE id_pesanan = :id"), {"kasir": id_kasir, "id": id_pesanan})
            return p["total_bayar"]

    # ----- DELETE -----
    def batalkan_item(self, id_detail: int) -> None:
        with _transaksi() as conn:
            d = conn.execute(
                text("SELECT id_pesanan, id_menu, jumlah FROM detail_pesanan "
                     "WHERE id_detail = :id FOR UPDATE"), {"id": id_detail}).mappings().first()
            if d is None:
                raise DatabaseError("Item pesanan tidak ditemukan")
            conn.execute(text("DELETE FROM detail_pesanan WHERE id_detail = :id"), {"id": id_detail})
            conn.execute(
                text("UPDATE menu SET stok_harian = stok_harian + :jumlah WHERE id_menu = :menu"),
                {"jumlah": d["jumlah"], "menu": d["id_menu"]})            # stok dikembalikan
            _hitung_ulang_total(conn, d["id_pesanan"])


# ---------------------------------------------------------------------------
#  LaporanDAL: query agregat (read-only)
# ---------------------------------------------------------------------------
class LaporanDAL:
    def pendapatan_kasir(self, id_kasir: int, tanggal: date) -> Decimal:
        awal = datetime.combine(tanggal, time.min)
        r = _baca_satu(
            "SELECT COALESCE(SUM(total_bayar), 0) AS total FROM pesanan "
            "WHERE id_kasir = :kasir AND status_pembayaran = 'Lunas' "
            "AND tanggal_pesanan >= :awal AND tanggal_pesanan < :akhir",
            kasir=id_kasir, awal=awal, akhir=awal + timedelta(days=1))
        return Decimal(r["total"])

    def rekap_kasir(self) -> List[RekapKasir]:
        return [RekapKasir(r["id_kasir"], r["nama_kasir"], int(r["jumlah"]), Decimal(r["total"]))
                for r in _baca(
                    "SELECT k.id_kasir, k.nama_kasir, COUNT(p.id_pesanan) AS jumlah, "
                    "       COALESCE(SUM(p.total_bayar), 0) AS total "
                    "FROM kasir k "
                    "LEFT JOIN pesanan p ON p.id_kasir = k.id_kasir AND p.status_pembayaran = 'Lunas' "
                    "GROUP BY k.id_kasir, k.nama_kasir ORDER BY k.id_kasir")]

    def menu_terlaris(self) -> List[MenuTerlaris]:
        return [MenuTerlaris(r["nama_menu"], r["kategori"], int(r["terjual"]), Decimal(r["pendapatan"]))
                for r in _baca(
                    "SELECT m.nama_menu, m.kategori, SUM(d.jumlah) AS terjual, SUM(d.subtotal) AS pendapatan "
                    "FROM detail_pesanan d "
                    "JOIN pesanan p ON p.id_pesanan = d.id_pesanan AND p.status_pembayaran = 'Lunas' "
                    "JOIN menu m ON m.id_menu = d.id_menu "
                    "GROUP BY m.id_menu, m.nama_menu, m.kategori "
                    "ORDER BY terjual DESC, pendapatan DESC")]

    def pendapatan_harian(self) -> List[PendapatanHarian]:
        return [PendapatanHarian(datetime.combine(r["tgl"], time.min), int(r["jumlah"]), Decimal(r["total"]))
                for r in _baca(
                    "SELECT DATE(tanggal_pesanan) AS tgl, COUNT(*) AS jumlah, SUM(total_bayar) AS total "
                    "FROM pesanan WHERE status_pembayaran = 'Lunas' "
                    "GROUP BY DATE(tanggal_pesanan) ORDER BY tgl")]
