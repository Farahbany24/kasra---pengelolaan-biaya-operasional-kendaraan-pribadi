-- =====================================================================
-- KASRA : Sistem Pencatatan dan Pengelolaan Biaya Operasional
--         Kendaraan Pribadi Berbasis Console
-- Skema PostgreSQL (3 tabel: pengguna, kendaraan, pengeluaran)
-- =====================================================================

DROP TABLE IF EXISTS pengeluaran;
DROP TABLE IF EXISTS kendaraan;
DROP TABLE IF EXISTS pengguna;

-- ---------------------------------------------------------------------
-- Tabel pengguna  (akun pemilik dan anggota keluarga)
-- Fitur: Registrasi Pemilik, Login/Logout, Ubah Password,
--        Kelola Anggota Keluarga, Pemulihan Password Pemilik
-- ---------------------------------------------------------------------
CREATE TABLE pengguna (
    id_pengguna          SERIAL       PRIMARY KEY,
    username             VARCHAR(50)  NOT NULL UNIQUE,
    password_hash        VARCHAR(255) NOT NULL,
    nama_lengkap         VARCHAR(100) NOT NULL,
    peran_pengguna       VARCHAR(10)  NOT NULL
                         CHECK (peran_pengguna IN ('pemilik', 'anggota')),
    kode_pemulihan_hash  VARCHAR(255),          -- hanya terisi untuk pemilik
    CONSTRAINT chk_kode_pemulihan CHECK (
        (peran_pengguna = 'pemilik' AND kode_pemulihan_hash IS NOT NULL) OR
        (peran_pengguna = 'anggota' AND kode_pemulihan_hash IS NULL)
    )
);

-- Sistem hanya boleh memiliki satu akun pemilik
CREATE UNIQUE INDEX uq_satu_pemilik
    ON pengguna (peran_pengguna)
    WHERE peran_pengguna = 'pemilik';

-- ---------------------------------------------------------------------
-- Tabel kendaraan  (Fitur: Kelola Data Kendaraan)
-- ---------------------------------------------------------------------
CREATE TABLE kendaraan (
    id_kendaraan     SERIAL       PRIMARY KEY,
    nama_kendaraan   VARCHAR(100) NOT NULL,
    jenis_kendaraan  VARCHAR(50)  NOT NULL,     -- mis. Sepeda Motor, Mobil
    merek_kendaraan  VARCHAR(50)  NOT NULL,
    nomor_polisi     VARCHAR(15)  NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- Tabel pengeluaran  (Fitur: Catatan, Riwayat, Hapus, Total Pengeluaran)
-- ---------------------------------------------------------------------
CREATE TABLE pengeluaran (
    id_pengeluaran     SERIAL       PRIMARY KEY,
    tanggal_transaksi  DATE         NOT NULL,
    kategori_biaya     VARCHAR(30)  NOT NULL
                       CHECK (kategori_biaya IN (
                           'Bahan Bakar', 'Parkir', 'Tol',
                           'Pajak Kendaraan', 'Perawatan Kendaraan')),
    nominal_biaya      INTEGER      NOT NULL CHECK (nominal_biaya > 0),
    keterangan_biaya   VARCHAR(255) NOT NULL,
    id_kendaraan       INTEGER      NOT NULL,
    id_pencatat        INTEGER      NOT NULL,
    CONSTRAINT fk_pengeluaran_kendaraan
        FOREIGN KEY (id_kendaraan) REFERENCES kendaraan (id_kendaraan)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_pengeluaran_pencatat
        FOREIGN KEY (id_pencatat)  REFERENCES pengguna (id_pengguna)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE INDEX idx_pengeluaran_tanggal  ON pengeluaran (tanggal_transaksi);
CREATE INDEX idx_pengeluaran_pencatat ON pengeluaran (id_pencatat);

-- =====================================================================
-- Contoh query yang dipakai program (opsional, dalam bentuk komentar)
-- =====================================================================
-- Riwayat anggota (hanya miliknya):
--   SELECT * FROM pengeluaran WHERE id_pencatat = %s ORDER BY tanggal_transaksi;
-- Total per kategori dalam rentang tanggal:
--   SELECT kategori_biaya, SUM(nominal_biaya) AS total_pengeluaran
--   FROM pengeluaran
--   WHERE tanggal_transaksi BETWEEN %s AND %s
--   GROUP BY kategori_biaya;
