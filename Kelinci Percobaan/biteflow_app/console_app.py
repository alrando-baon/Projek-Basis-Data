# File: console_app.py
# Presentation Layer versi konsol (gaya modul Pertemuan 7). Memakai lapisan
# Business dan DAL yang sama dengan versi web (app.py).
# Menjalankan:  python console_app.py

from decimal import Decimal, InvalidOperation
from business import PosService, KATEGORI

layanan = PosService()


def rp(n):
    return "Rp " + f"{int(n):,}".replace(",", ".")


def tampilkan_menu():
    print("\n=============================================")
    print("   BITEFLOW CAFE POS (SIMULASI MULTI-TIER)")
    print("=============================================")
    print("1. Daftar menu (query via DAL)")
    print("2. Pesanan yang belum dibayar")
    print("3. Buka pesanan dan tambah item (Business Layer)")
    print("4. Bayar pesanan (Business Layer)")
    print("5. Lihat seluruh pesanan")
    print("6. Tambah menu baru (Business Layer)")
    print("7. Tambah pegawai (Business Layer)")
    print("8. Keluar")
    print("=============================================")


def angka(teks):
    try:
        return int(input(teks))
    except ValueError:
        return 0


def lihat_seluruh_pesanan():
    print("\n- SELURUH PESANAN -")
    semua = layanan.daftar_pesanan()
    for p in semua:
        kasir = p.kasir.nama_kasir if p.kasir else "-"
        print(f"Pesanan {p.id_pesanan} | Meja {p.nomor_meja} | {p.tanggal_pesanan.strftime('%d-%m-%Y %H:%M')} | "
              f"{p.status_pembayaran} | Pelayan: {p.pelayan.nama_pelayan} | Kasir: {kasir} | {rp(p.total_bayar)}")
        for i in p.items:
            print(f"      {i.jumlah} x {i.menu.nama_menu:<22} {rp(i.subtotal):>11}")
    print(f"Total {len(semua)} pesanan." if semua else "Belum ada pesanan.")


def tambah_menu():
    print("\n- TAMBAH MENU BARU -")
    nama = input("Nama menu: ")
    for n, k in enumerate(KATEGORI, start=1):
        print(f"  {n}. {k}")
    kategori = input("Kategori (nomor atau nama): ").strip()
    if kategori.isdigit() and 1 <= int(kategori) <= len(KATEGORI):
        kategori = KATEGORI[int(kategori) - 1]
    harga = input("Harga (Rp): ")
    try:
        stok = int(input("Stok awal: "))
    except ValueError:
        print("\n[ERROR] Stok harus berupa angka bulat!")
        return
    # semua validasi (nama unik, harga dan stok tidak negatif, kategori) ada di Business Layer
    print("\n[RESPON LOGIKA BISNIS]")
    print(layanan.tambah_menu(nama, kategori.capitalize(), harga, stok).pesan)


def tambah_pegawai():
    print("\n- TAMBAH PEGAWAI -")
    peran = {"1": "pelayan", "2": "kasir"}.get(input("Peran (1 = Pelayan, 2 = Kasir): ").strip())
    if peran is None:
        print("\n[ERROR] Peran harus 1 (Pelayan) atau 2 (Kasir)!")
        return
    nama = input("Nama pegawai: ")
    telp1 = input("Nomor telepon utama (WAJIB): ")
    telp2 = input("Nomor telepon kedua (boleh dikosongkan): ")
    # semua validasi (minimal 1 dan maksimal 2 nomor, format, unik) ada di Business Layer
    hasil = layanan.tambah_pegawai(peran, nama, telp1, telp2)
    print("\n[RESPON LOGIKA BISNIS]")
    print(hasil.pesan)
    if hasil.sukses:
        daftar = layanan.daftar_pelayan() if peran == "pelayan" else layanan.daftar_kasir()
        for o in daftar:
            idp = o.id_pelayan if peran == "pelayan" else o.id_kasir
            nm = o.nama_pelayan if peran == "pelayan" else o.nama_kasir
            print(f"  {idp}: {nm} | {o.status_aktif} | {', '.join(o.no_telp)}")


def main():
    while True:
        tampilkan_menu()
        pilihan = input("Pilih menu (1-8): ").strip()
        if pilihan == "1":
            for m in layanan.daftar_menu():
                print(f"{m.id_menu:>2} | {m.nama_menu:<22} | {m.kategori:<8} | {rp(m.harga):>10} | stok {m.stok_harian}")
        elif pilihan == "2":
            aktif = layanan.pesanan_aktif()
            for p in aktif:
                print(f"Pesanan {p.id_pesanan} | Meja {p.nomor_meja} | {p.jumlah_item} item | {rp(p.total_bayar)}")
            if not aktif:
                print("Semua pesanan sudah dibayar.")
        elif pilihan == "3":
            for p in layanan.pelayan_aktif():
                print(f"  {p.id_pelayan}: {p.nama_pelayan}")
            hasil = layanan.buka_pesanan(angka("Nomor meja: "), angka("ID pelayan: "))
            print(hasil.pesan)
            if not hasil.sukses:
                continue
            while True:
                id_menu = angka("ID menu (0 untuk selesai): ")
                if id_menu == 0:
                    break
                print(layanan.tambah_item(hasil.data, id_menu, angka("Jumlah: ")).pesan)
            print("Total sementara:", rp(layanan.detail_pesanan(hasil.data).total_bayar))
        elif pilihan == "4":
            for k in layanan.kasir_aktif():
                print(f"  {k.id_kasir}: {k.nama_kasir}")
            id_pesanan = angka("ID pesanan: ")
            try:
                uang = Decimal(input("Uang diterima (kosongkan bila non-tunai): ") or "-1")
            except InvalidOperation:
                uang = Decimal(-1)
            hasil = layanan.bayar(id_pesanan, angka("ID kasir: "), uang if uang >= 0 else None)
            print(hasil.pesan)
            if hasil.sukses:
                print("Total:", rp(hasil.data["total"]), "| Kembalian:", rp(hasil.data["kembalian"]))
        elif pilihan == "5":
            lihat_seluruh_pesanan()
        elif pilihan == "6":
            tambah_menu()
        elif pilihan == "7":
            tambah_pegawai()
        elif pilihan == "8":
            print("Terima kasih.")
            break
        else:
            print("Menu tidak valid.")


if __name__ == "__main__":
    main()
