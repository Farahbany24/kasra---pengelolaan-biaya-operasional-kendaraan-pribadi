[README.md](https://github.com/user-attachments/files/36312003/README.md)
# KASRA — Pengelolaan Biaya Operasional Kendaraan Pribadi

**KASRA** adalah aplikasi berbasis console (terminal) untuk mencatat dan mengelola biaya operasional kendaraan pribadi, seperti bahan bakar, parkir, tol, pajak, dan perawatan. Aplikasi ini ditulis dengan Python dan menyimpan data di PostgreSQL.

Aplikasi mendukung dua peran: **Pemilik** (mengelola semuanya) dan **Anggota keluarga** (hanya mencatat dan melihat catatannya sendiri).

---

## Fitur

### Umum
- Registrasi akun pemilik (hanya bisa dilakukan sekali; menu registrasi otomatis hilang setelah pemilik ada)
- Login dan logout
- Pemulihan password pemilik memakai **kode pemulihan** (ditampilkan satu kali saat registrasi)
- Ubah password (dengan verifikasi password lama)

### Pemilik
- **Kelola kendaraan**: tambah, lihat, ubah, hapus
- **Kelola anggota keluarga**: buat akun, lihat, ubah data, hapus, reset password
- **Catat pengeluaran** untuk kendaraan tertentu
- **Lihat riwayat** seluruh pengeluaran
- **Hapus catatan** pengeluaran
- **Lihat total pengeluaran** per kategori (satu atau semua), berdasarkan bulan atau rentang tanggal

### Anggota keluarga
- Catat pengeluaran
- Lihat riwayat pengeluaran milik sendiri
- Ubah password

### Kategori biaya
`Bahan Bakar` · `Parkir` · `Tol` · `Pajak Kendaraan` · `Perawatan Kendaraan`

---

## Teknologi

| Komponen | Keterangan |
|---|---|
| Bahasa | Python 3 |
| Database | PostgreSQL |
| Library | `psycopg2-binary` |

---

## Struktur Proyek

```
.
├── index.py           # Program utama (semua logika aplikasi)
├── kasra.sql          # Skema database PostgreSQL
├── requirements.txt   # Dependensi Python
└── README.md
```

---

## Struktur Database

Skema lengkap ada di `kasra.sql`, terdiri dari tiga tabel:

| Tabel | Fungsi |
|---|---|
| `pengguna` | Akun pemilik dan anggota (password dan kode pemulihan disimpan dalam bentuk hash) |
| `kendaraan` | Data kendaraan: nama, jenis, merek, nomor polisi |
| `pengeluaran` | Catatan biaya, terhubung ke kendaraan dan pengguna pencatat |

Aturan penting di level database:
- Hanya boleh ada **satu** akun pemilik.
- Nominal biaya harus lebih dari 0.
- Nomor polisi dan username harus unik.
- Kendaraan atau pengguna yang sudah dipakai di catatan pengeluaran tidak bisa dihapus (`ON DELETE RESTRICT`).

---

## Instalasi

### 1. Siapkan prasyarat
- Python 3.8 atau lebih baru
- PostgreSQL yang sudah berjalan

### 2. Instal dependensi
```bash
pip install -r requirements.txt
```

### 3. Buat database dan jalankan skema
```bash
createdb -U postgres kasra
psql -U postgres -d kasra -f kasra.sql
```

> **Peringatan:** `kasra.sql` diawali perintah `DROP TABLE IF EXISTS`, sehingga menjalankannya lagi akan **menghapus semua data** yang ada.

### 4. Atur koneksi database
Buka `index.py`, lalu sesuaikan `DB_CONFIG` di bagian atas file:

```python
DB_CONFIG = {
    "host": "localhost",
    "port": "5432",
    "dbname": "kasra",
    "user": "postgres",
    "password": "PASSWORD_ANDA",
}
```

### 5. Jalankan aplikasi
```bash
python index.py
```

---

## Alur Penggunaan

1. **Pertama kali:** pilih *Registrasi Pemilik*, lalu **catat kode pemulihan** yang tampil. Kode ini hanya muncul sekali dan tidak bisa dilihat lagi.
2. **Login** sebagai pemilik, lalu tambahkan data kendaraan.
3. (Opsional) Buat akun anggota keluarga lewat menu *Kelola data anggota keluarga*.
4. Pemilik dan anggota dapat mulai **mencatat pengeluaran**.
5. Pemilik dapat melihat **total pengeluaran** per kategori dan periode.

### Menu aplikasi

**Menu awal:** Registrasi Pemilik (jika belum ada) · Login · Lupa Password (Pemilik) · Keluar

**Menu pemilik**
```
1. Kelola data kendaraan
2. Kelola data anggota keluarga
3. Catat pengeluaran
4. Lihat riwayat pengeluaran
5. Hapus catatan pengeluaran
6. Ubah password
7. Lihat total pengeluaran
0. Logout
```

**Menu anggota**
```
1. Catat pengeluaran
2. Lihat riwayat saya
3. Ubah password
0. Logout
```

---

## Aturan Validasi Input

| Input | Aturan |
|---|---|
| Nama lengkap | Hanya huruf |
| Username | Wajib kombinasi angka dan simbol, tanpa spasi (contoh: `budi_01`) |
| Password | Minimal 6 karakter, wajib kombinasi huruf, angka, dan simbol |
| Nama kendaraan | Minimal 5 karakter, tanpa simbol, tidak boleh sama dengan kendaraan lain |
| Jenis kendaraan | Hanya `Motor` atau `Mobil` |
| Merek kendaraan | Minimal 3 karakter, hanya huruf |
| Nomor polisi | Minimal 3 karakter, tanpa simbol, harus unik. Diformat otomatis (`n1234ab` menjadi `N 1234 AB`) |
| Tanggal | Format `YYYY-MM-DD` (contoh: `2026-11-19`) |
| Nominal biaya | Bilangan bulat lebih dari 0 |

---

## Keamanan

- Password dan kode pemulihan di-hash dengan **PBKDF2-HMAC-SHA256** (200.000 iterasi) memakai salt acak.
- Query database memakai parameter (`%s`) untuk mencegah SQL injection.
- Input password disembunyikan menggunakan `getpass`.
- Reset password anggota oleh pemilik memerlukan verifikasi password pemilik.

---

## Catatan

- Jangan commit password database asli ke repositori publik. Ganti nilai `password` di `DB_CONFIG` dengan milik Anda sendiri.
- Jika kode pemulihan pemilik hilang dan password terlupa, password pemilik tidak dapat dipulihkan lewat aplikasi.
- Di Windows, jendela console akan dimaksimalkan otomatis agar tampilan logo rapi.
