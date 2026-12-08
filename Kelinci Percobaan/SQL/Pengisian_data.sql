INSERT INTO menu (id_menu, nama_menu, kategori, harga, stok_harian)
VALUES
(1, 'Spaghetti Carbonara', 'Makanan', 35000.00, 15),
(2, 'Spaghetti Bolognese', 'Makanan', 30000.00, 17),
(3, 'Chicken Fried Rice', 'Makanan', 25000.00, 22),
(4, 'Iced Americano', 'Minuman', 22000.00, 30),
(5, 'Latte Macchiato', 'Minuman', 25000.00, 20),
(6, 'Lemonade', 'Minuman', 20000.00, 20),
(7, 'Red Velvet Cake', 'Cemilan', 28000.00, 20),
(8, 'Chicken Wings', 'Cemilan', 28000.00, 21),
(9, 'French Fries', 'Cemilan', 21000.00, 20),
(10, 'Seafood Fried Rice', 'Makanan', 28000.00, 18),
(11, 'Chicken Katsu', 'Makanan', 32000.00, 18),
(12, 'Iced Tea', 'Minuman', 10000.00, 25),
(13, 'Chocolate Milkshake', 'Minuman', 25000.00, 15),
(14, 'Cheesecake', 'Cemilan', 30000.00, 20),
(15, 'Onion Rings', 'Cemilan', 20000.00, 20),
(16, 'Chicken Burger', 'Makanan', 30000.00, 15);

INSERT INTO pelayan (id_pelayan, nama_pelayan, status_aktif)
VALUES
(1, 'Made Bagus Gabriel', 'Tidak Aktif'),
(2, 'Praba Bowo Wonargih', 'Tidak Aktif'),
(3, 'I Gusti Ayu Shiva Bunga Pandya', 'Aktif'),
(4, 'Ni Kadek Indira', 'Aktif'),
(5, 'I Putu Satria Putra', 'Tidak Aktif'),
(6, 'I Komang Angga Budiartha', 'Tidak Aktif'),
(7, 'Ni Luh Kadek Anastasia', 'Aktif'),
(8, 'Gede Galang Rispawan', 'Aktif');
INSERT INTO kasir(id_kasir,nama_kasir,status_aktif)
VALUES
(1,'Ni Kadek Ronalita','Aktif'),
(2,'Bima Jaya Syahfutra','Aktif'),
(3,'Henrik Sitinjak','Tidak Aktif'),
(4,'Komang Diah Artami','Tidak Aktif'),
(5,'Alrando Ferdinand Baon','Aktif');

INSERT INTO telepon_kasir (id_kasir, urutan, no_telp)
VALUES
(1, 1, '081234567890'),
(2, 2, '081300000012'),
(5, 1, '081444444444'),
(3, 1, '081999678323'),
(4, 1, '085111675432'),
(2, 1, '085987654321');

INSERT INTO telepon_pelayan (id_pelayan, urutan, no_telp)
VALUES
(3, 1, '081122334455'),
(6, 1, '081123409888'),
(7, 1, '081212456500'),
(3, 2, '081300000003'),
(4, 2, '081300000004'),
(2, 1, '082124345456'),
(4, 1, '082244668822'),
(8, 1, '084345876234'),
(5, 1, '0858885552341'),
(1, 1, '087222233343');

INSERT INTO pesanan (
    id_pesanan,
    tanggal_pesanan,
    nomor_meja,
    status_pembayaran,
    total_bayar,
    id_pelayan,
    id_kasir
)
VALUES
(1, '2026-11-09 12:10:00', 1, 'Lunas', 76000.00, 3, 1),
(2, '2026-11-09 18:30:00', 2, 'Lunas', 56000.00, 4, 2),
(3, '2026-11-10 13:05:00', 5, 'Lunas', 68000.00, 3, 1),
(4, '2026-11-10 19:20:00', 4, 'Lunas', 140000.00, 3, 2),
(5, '2026-11-11 11:45:00', 3, 'Lunas', 78000.00, 4, 1),
(6, '2026-11-11 19:00:00', 1, 'Lunas', 156000.00, 4, 1),
(7, '2026-11-11 19:08:45', 2, 'Lunas', 90000.00, 7, 5),
(8, '2026-11-12 11:07:00', 4, 'Lunas', 55000.00, 8, 5),
(9, '2026-11-12 11:23:11', 1, 'Lunas', 35000.00, 4, 1),
(10, '2026-11-12 12:00:12', 5, 'Lunas', 32000.00, 3, 1),
(11, '2026-11-14 18:00:26', 3, 'Belum Lunas', 65000.00, 4, NULL),
(12, '2026-11-28 11:45:15', 2, 'Lunas', 25000.00, 7, 5);

INSERT INTO detail_pesanan (
    id_detail,
    id_pesanan,
    id_menu,
    jumlah,
    subtotal
)
VALUES
(1, 1, 1, 1, 35000.00),
(2, 1, 6, 1, 20000.00),
(3, 1, 9, 1, 21000.00),
(4, 2, 1, 1, 35000.00),
(5, 2, 9, 1, 21000.00),
(6, 3, 3, 1, 25000.00),
(7, 3, 4, 1, 22000.00),
(8, 3, 9, 1, 21000.00),
(9, 4, 1, 2, 70000.00),
(10, 4, 4, 1, 22000.00),
(11, 4, 8, 1, 28000.00),
(12, 4, 6, 1, 20000.00),
(13, 5, 8, 1, 28000.00),
(14, 5, 4, 1, 22000.00),
(15, 5, 7, 1, 28000.00),
(16, 6, 7, 3, 84000.00),
(17, 6, 5, 2, 50000.00),
(18, 6, 4, 1, 22000.00),
(19, 7, 14, 2, 60000.00),
(20, 7, 16, 1, 30000.00),
(21, 8, 16, 1, 30000.00),
(22, 8, 5, 1, 25000.00),
(23, 9, 1, 1, 35000.00),
(24, 10, 11, 1, 32000.00),
(25, 11, 1, 1, 35000.00),
(26, 11, 2, 1, 30000.00),
(28, 12, 3, 1, 25000.00);

