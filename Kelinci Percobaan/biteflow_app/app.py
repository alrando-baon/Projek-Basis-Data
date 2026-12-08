# File: app.py
# Lapisan Presentation: antarmuka web BiteFlow Cafe POS (Flask).
#
# Lapisan ini hanya mengurus tampilan dan input pengguna. Tidak ada SQL dan
# tidak ada aturan bisnis di sini: semua permintaan diteruskan ke PosService
# (Business Process Layer), yang memakai DAL untuk mengakses data.
#
# Menjalankan:   python app.py      http://127.0.0.1:5000

from datetime import datetime
from decimal import Decimal, InvalidOperation

from flask import Flask, flash, redirect, render_template, request, url_for

from business import BATAS_STOK_MENIPIS, JUMLAH_MEJA, PosService

app = Flask(__name__)
app.secret_key = "biteflow-tahap-7"
layanan = PosService()          # composition root: satu-satunya tempat merakit lapisan

BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


# ------------------------------------------------------------------ filter
@app.template_filter("rupiah")
def rupiah(nilai):
    return "Rp " + f"{int(nilai):,}".replace(",", ".")


@app.template_filter("tgl")
def tgl(nilai):
    return f"{nilai.day} {BULAN[nilai.month - 1]} {nilai.year}"


@app.template_filter("jam")
def jam(nilai):
    return nilai.strftime("%H:%M")


@app.context_processor
def konteks():
    return {"batas_stok": BATAS_STOK_MENIPIS, "jumlah_meja": JUMLAH_MEJA}


# ------------------------------------------------------------------ helper
def _int(nama, default=None):
    try:
        return int(request.form.get(nama, ""))
    except (TypeError, ValueError):
        return default


def _lapor(hasil):
    flash(hasil.pesan, "ok" if hasil.sukses else "error")
    return hasil.sukses


def _ke_kasir(id_pesanan=None, **ekstra):
    params = {"kategori": request.form.get("kategori") or None, "q": request.form.get("q") or None}
    params.update(ekstra)
    if id_pesanan:
        params["pesanan"] = id_pesanan
    return redirect(url_for("kasir", **{k: v for k, v in params.items() if v}))


# ------------------------------------------------------------------ halaman
@app.route("/")
def index():
    return render_template("index.html", halaman="index", r=layanan.ringkasan())


@app.route("/kasir")
def kasir():
    id_pesanan = request.args.get("pesanan", type=int)
    kategori = request.args.get("kategori")
    cari = request.args.get("q", "").strip()
    pesanan = layanan.detail_pesanan(id_pesanan) if id_pesanan else None
    if id_pesanan and pesanan is None:
        flash("Pesanan tidak ditemukan.", "error")
    aktif = layanan.pesanan_aktif()
    return render_template(
        "kasir.html", halaman="kasir", pesanan=pesanan, aktif=aktif,
        menu=layanan.daftar_menu(kategori, cari), kategori=kategori, cari=cari,
        daftar_kategori=layanan.kategori_menu(), pelayan=layanan.pelayan_aktif(),
        kasir_aktif=layanan.kasir_aktif(), meja_terpakai={p.nomor_meja for p in aktif},
        kembalian=request.args.get("kembalian", type=int))


@app.route("/pesanan")
def pesanan_list():
    status = request.args.get("status")
    return render_template("pesanan_list.html", halaman="pesanan", status=status,
                           daftar=layanan.daftar_pesanan(status))


@app.route("/pesanan/<int:id_pesanan>")
def pesanan_detail(id_pesanan):
    pesanan = layanan.detail_pesanan(id_pesanan)
    if pesanan is None:
        flash("Pesanan tidak ditemukan.", "error")
        return redirect(url_for("pesanan_list"))
    return render_template("pesanan_detail.html", halaman="pesanan", pesanan=pesanan)


@app.route("/menu")
def menu_list():
    kategori = request.args.get("kategori")
    return render_template("menu.html", halaman="menu", kategori=kategori,
                           daftar_kategori=layanan.kategori_menu(), daftar=layanan.daftar_menu(kategori))


@app.route("/pegawai")
def pegawai_list():
    return render_template("pegawai.html", halaman="pegawai",
                           pelayan=layanan.daftar_pelayan(), kasir=layanan.daftar_kasir())


# ------------------------------------------------------------------ aksi kasir
@app.post("/pesanan/baru")
def pesanan_baru():
    hasil = layanan.buka_pesanan(_int("nomor_meja", 0), _int("id_pelayan", 0))
    _lapor(hasil)
    return _ke_kasir(hasil.data if hasil.data else None)


@app.post("/pesanan/<int:id_pesanan>/item")
def item_tambah(id_pesanan):
    _lapor(layanan.tambah_item(id_pesanan, _int("id_menu", 0), _int("jumlah", 1)))
    return _ke_kasir(id_pesanan)


@app.post("/item/<int:id_detail>/ubah")
def item_ubah(id_detail):
    hasil = layanan.ubah_jumlah(id_detail, _int("jumlah_baru", 0))
    _lapor(hasil)
    return _ke_kasir(_int("id_pesanan"))


@app.post("/item/<int:id_detail>/hapus")
def item_hapus(id_detail):
    _lapor(layanan.batalkan_item(id_detail))
    return _ke_kasir(_int("id_pesanan"))


@app.post("/pesanan/<int:id_pesanan>/bayar")
def pesanan_bayar(id_pesanan):
    uang = None
    mentah = (request.form.get("uang_diterima") or "").strip()
    if mentah:
        try:
            uang = Decimal(mentah)
        except InvalidOperation:
            flash("Uang diterima harus berupa angka.", "error")
            return _ke_kasir(id_pesanan)
    hasil = layanan.bayar(id_pesanan, _int("id_kasir", 0), uang)
    _lapor(hasil)
    extra = {"kembalian": int(hasil.data["kembalian"])} if hasil.sukses and uang is not None else {}
    return _ke_kasir(id_pesanan, **extra)


# ------------------------------------------------------------------ aksi data master
def _desimal(nama):
    try:
        return Decimal(request.form.get(nama, "").strip())
    except InvalidOperation:
        return Decimal("-1")


@app.post("/menu/tambah")
def menu_tambah():
    _lapor(layanan.tambah_menu(request.form.get("nama_menu"), request.form.get("kategori"),
                               _desimal("harga"), _int("stok", 0)))
    return redirect(url_for("menu_list"))


@app.post("/menu/<int:id_menu>/ubah")
def menu_ubah(id_menu):
    _lapor(layanan.ubah_menu(id_menu, request.form.get("nama_menu"), request.form.get("kategori"),
                             _desimal("harga")))
    return redirect(url_for("menu_list"))


@app.post("/menu/<int:id_menu>/stok")
def menu_stok(id_menu):
    _lapor(layanan.tambah_stok(id_menu, _int("jumlah", 0)))
    return redirect(url_for("menu_list"))


@app.post("/pegawai/tambah")
def pegawai_tambah():
    _lapor(layanan.tambah_pegawai(request.form.get("peran"), request.form.get("nama"),
                                  request.form.get("telp1", ""), request.form.get("telp2", "")))
    return redirect(url_for("pegawai_list"))


@app.post("/pegawai/<peran>/<int:id_pegawai>/status")
def pegawai_status(peran, id_pegawai):
    _lapor(layanan.ubah_status_pegawai(peran, id_pegawai))
    return redirect(url_for("pegawai_list"))


if __name__ == "__main__":
    app.run(debug=True)
