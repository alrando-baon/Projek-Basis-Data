CREATE DATABASE biteflow_db;
USE biteflow_db;
CREATE TABLE menu (
    id_menu INT NOT NULL AUTO_INCREMENT,
    nama_menu VARCHAR(100) NOT NULL,
    kategori ENUM('Makanan', 'Minuman', 'Cemilan') NOT NULL,
    harga DECIMAL (10,2) NOT NULL,
    stok_harian INT NOT NULL DEFAULT 0, 
    PRIMARY KEY(id_menu)
);

CREATE TABLE pelayan (
    id_pelayan INT NOT NULL AUTO_INCREMENT,
    nama_pelayan VARCHAR(100) NOT NULL,
    status_aktif ENUM('Aktif', 'Tidak Aktif') NOT NULL DEFAULT 'Aktif',
    PRIMARY KEY (id_pelayan)
);

CREATE TABLE kasir (
    id_kasir INT NOT NULL AUTO_INCREMENT,
    nama_kasir VARCHAR(100) NOT NULL,
    status_aktif ENUM('Aktif', 'Tidak Aktif') NOT NULL DEFAULT 'Aktif',
    PRIMARY KEY (id_kasir)
);

CREATE TABLE pesanan (
    id_pesanan INT NOT NULL AUTO_INCREMENT,
    tanggal_pesanan DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    nomor_meja INT NOT NULL,
    status_pembayaran ENUM('Lunas', 'Belum Lunas')
        NOT NULL DEFAULT 'Belum Lunas',
    total_bayar DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    id_pelayan INT NOT NULL,
    id_kasir INT DEFAULT NULL,

    PRIMARY KEY (id_pesanan),

    KEY fk_pesanan_kasir (id_kasir),
    KEY fk_pesanan_pelayan (id_pelayan)

);

CREATE TABLE detail_pesanan (
    id_detail INT NOT NULL AUTO_INCREMENT,
    id_pesanan INT NOT NULL,
    id_menu INT NOT NULL,
    jumlah INT NOT NULL,
    subtotal DECIMAL(10,2) NOT NULL,

    PRIMARY KEY (id_detail),

    KEY fk_detail_menu (id_menu)

);

CREATE TABLE telepon_kasir (
    id_kasir INT NOT NULL,
    urutan TINYINT NOT NULL,
    no_telp VARCHAR(15) NOT NULL,

    PRIMARY KEY (id_kasir, urutan)
);

CREATE TABLE telepon_pelayan (
    id_pelayan INT NOT NULL,
    urutan TINYINT NOT NULL,
    no_telp VARCHAR(15) NOT NULL,

    PRIMARY KEY (id_pelayan, urutan)
);

-- Menambahkan UNIQUE
ALTER TABLE menu
ADD CONSTRAINT uq_menu_nama
UNIQUE (nama_menu);

-- Menambahkan CHECK harga
ALTER TABLE menu
ADD CONSTRAINT chk_menu_harga
CHECK (harga >= 0);

-- Menambahkan CHECK stok
ALTER TABLE menu
ADD CONSTRAINT chk_menu_stok
CHECK (stok_harian >= 0);

-- Menambahkan FOREIGN KEY id_kasir
ALTER TABLE pesanan
ADD CONSTRAINT fk_pesanan_kasir
FOREIGN KEY (id_kasir)
REFERENCES kasir (id_kasir)
ON DELETE RESTRICT
ON UPDATE RESTRICT;

-- Menambahkan FOREIGN KEY id_pelayan
ALTER TABLE pesanan
ADD CONSTRAINT fk_pesanan_pelayan
FOREIGN KEY (id_pelayan)
REFERENCES pelayan (id_pelayan)
ON DELETE RESTRICT
ON UPDATE RESTRICT;

-- Menambahkan CHECK status pembayaran dan kasir
ALTER TABLE pesanan
ADD CONSTRAINT chk_pesanan_lunas_kasir
CHECK (
    status_pembayaran = 'Belum Lunas'
    OR id_kasir IS NOT NULL
);

-- Menambahkan CHECK nomor meja
ALTER TABLE pesanan
ADD CONSTRAINT chk_pesanan_meja
CHECK (nomor_meja > 0);

-- Menambahkan CHECK total bayar
ALTER TABLE pesanan
ADD CONSTRAINT chk_pesanan_total
CHECK (total_bayar >= 0);

ALTER TABLE detail_pesanan
ADD CONSTRAINT uq_detail_pesanan_menu
UNIQUE (id_pesanan, id_menu);
ALTER TABLE detail_pesanan
ADD CONSTRAINT fk_detail_menu
FOREIGN KEY (id_menu)
REFERENCES menu (id_menu)
ON DELETE RESTRICT
ON UPDATE CASCADE;
ALTER TABLE detail_pesanan
ADD CONSTRAINT fk_detail_pesanan
FOREIGN KEY (id_pesanan)
REFERENCES pesanan (id_pesanan)
ON DELETE CASCADE
ON UPDATE CASCADE;
ALTER TABLE detail_pesanan
ADD CONSTRAINT chk_detail_jumlah
CHECK (jumlah > 0);
ALTER TABLE detail_pesanan
ADD CONSTRAINT chk_detail_subtotal
CHECK (subtotal >= 0);

ALTER TABLE telepon_kasir
ADD CONSTRAINT uq_telepon_kasir_no
UNIQUE (no_telp);

ALTER TABLE telepon_kasir
ADD CONSTRAINT fk_telepon_kasir
FOREIGN KEY (id_kasir)
REFERENCES kasir (id_kasir)
ON DELETE CASCADE
ON UPDATE RESTRICT;

ALTER TABLE telepon_kasir
ADD CONSTRAINT chk_telepon_kasir_urutan
CHECK (urutan IN (1, 2));

ALTER TABLE telepon_pelayan
ADD CONSTRAINT uq_telepon_pelayan_no
UNIQUE (no_telp);

ALTER TABLE telepon_pelayan
ADD CONSTRAINT fk_telepon_pelayan
FOREIGN KEY (id_pelayan)
REFERENCES pelayan (id_pelayan)
ON DELETE CASCADE
ON UPDATE RESTRICT;

ALTER TABLE telepon_pelayan
ADD CONSTRAINT chk_telepon_pelayan_urutan
CHECK (urutan IN (1, 2));

USE biteflow_db;
SHOW TABLES;
SELECT * FROM menu;