"""
KASRA : Sistem Pencatatan dan Pengelolaan Biaya Operasional
        Kendaraan Pribadi Berbasis Console

Alur program mengikuti flowchart:
  Menu awal (Registrasi*, Login, Lupa Password, Keluar)
    -> Menu Pemilik   (kendaraan, anggota, catat, riwayat, hapus,
                       ubah password, total, logout)
    -> Menu Anggota   (catat, riwayat saya, ubah password, logout)
  * Registrasi hanya tampil jika belum ada akun pemilik.

Database : PostgreSQL (skema ada di kasra.sql)
Library  : psycopg2   ->  pip install psycopg2-binary
"""

import calendar
import ctypes
import getpass
import hashlib
import hmac
import os
import re
import secrets
import shutil
import string
import textwrap
import time
from datetime import date, datetime

import psycopg2

# =====================================================================
# KONFIGURASI DATABASE (bisa diubah lewat environment variable) ----
# =====================================================================
DB_CONFIG = {
    "host": "localhost",
    "port": "5432",
    "dbname": "kasra",
    "user": "postgres",
    "password": "madifa",
}

KATEGORI = [
    "Bahan Bakar",
    "Parkir",
    "Tol",
    "Pajak Kendaraan",
    "Perawatan Kendaraan",
]

NAMA_BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]

conn = None  # koneksi global ke database


# =====================================================================
# DATABASE
# =====================================================================
def koneksi_database():
    """Membuka koneksi ke PostgreSQL. Mengembalikan True jika berhasil."""
    global conn
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return True
    except psycopg2.Error as e:
        print("\n[!] Gagal terhubung ke database PostgreSQL.")
        print("    Pastikan PostgreSQL berjalan, database sudah dibuat,")
        print("    dan skema kasra.sql sudah dijalankan.")
        print("    Detail:", str(e).strip())
        return False


def jalankan(sql, params=(), hasil=None):
    """
    Menjalankan query.
      hasil = None     -> tanpa pengembalian (INSERT/UPDATE/DELETE)
      hasil = "satu"   -> mengembalikan satu baris (atau None)
      hasil = "semua"  -> mengembalikan list semua baris
    """
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            data = None
            if hasil == "satu":
                data = cur.fetchone()
            elif hasil == "semua":
                data = cur.fetchall()
        conn.commit()
        return data
    except psycopg2.Error:
        conn.rollback()
        raise


# =====================================================================
# KEAMANAN (hash password & kode pemulihan)
# =====================================================================
def buat_hash(teks):
    """Hash PBKDF2-SHA256 dengan salt acak, format: salt$hash."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", teks.encode(), bytes.fromhex(salt), 200_000)
    return salt + "$" + dk.hex()


def cek_hash(teks, tersimpan):
    """Memeriksa apakah teks cocok dengan hash yang tersimpan."""
    try:
        salt, hash_asli = tersimpan.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", teks.encode(), bytes.fromhex(salt), 200_000)
        return hmac.compare_digest(dk.hex(), hash_asli)
    except (ValueError, AttributeError):
        return False


def buat_kode_pemulihan():
    """Kode pemulihan acak, contoh: K7F2-9QXA-M3WD."""
    huruf = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # tanpa karakter membingungkan
    bagian = ["".join(secrets.choice(huruf) for _ in range(4)) for _ in range(3)]
    return "-".join(bagian)


# =====================================================================
# UTILITAS TAMPILAN & INPUT
# =====================================================================
def lebar_layar():
    """Lebar terminal saat ini (dikurangi 1 supaya tidak turun baris)."""
    return shutil.get_terminal_size((100, 20)).columns - 1


def garis(karakter="=", panjang=None):
    if panjang is None:
        panjang = lebar_layar()
    print(karakter * panjang)


def bersihkan_layar():
    """Membersihkan layar supaya tiap menu tampil seperti halaman baru."""
    os.system("cls" if os.name == "nt" else "clear")


def judul(teks):
    bersihkan_layar()
    tampilkan_logo()
    print()
    garis()
    print(teks.upper().center(lebar_layar()))
    garis()


# =====================================================================
# LOGO
# =====================================================================
IKON = r"""
       .--------.
     .'          '.
   .'    ______    '.
  /     /  Rp  \     \
  |-----|      |-----|
  \     \______/     /
   '.      ||      .'
     '.    ||    .'
       '--------'
"""

# Font blok 5x5 ("#" = terisi). Tiap piksel digambar dengan 2 karakter blok
# agar huruf terlihat tebal.
HURUF = {
    "K": ["#   #",
          "#  # ",
          "###  ",
          "#  # ",
          "#   #"],
    "A": [" ### ",
          "#   #",
          "#####",
          "#   #",
          "#   #"],
    "S": [" ####",
          "#    ",
          " ### ",
          "    #",
          "#### "],
    "R": ["#### ",
          "#   #",
          "#### ",
          "#  # ",
          "#   #"],
}


def teks_tebal(kata):
    """Mengubah kata menjadi 5 baris huruf blok tebal."""
    hasil = []
    for r in range(5):
        potongan = [HURUF[h][r] for h in kata]
        baris = "  ".join(potongan)  # jarak antarhuruf
        hasil.append(baris.replace("#", "██").replace(" ", "  "))
    return hasil


def susun_logo():
    """Banner berbingkai: ikon di kiri, teks tebal + nama lengkap aplikasi di kanan."""
    teks = teks_tebal("KASRA")
    lebar_teks = len(teks[0])
    subjudul = "Aplikasi Pengelolaan Biaya Operasional Kendaraan"

    kanan = [""] + teks + [""] + [subjudul.center(lebar_teks)] + [""]
    kanan = [k.ljust(lebar_teks) for k in kanan]

    ikon = IKON.strip("\n").split("\n")
    lebar_ikon = max(len(b) for b in ikon)
    ikon = [b.ljust(lebar_ikon) for b in ikon]

    isi = []
    for k, i in zip(kanan, ikon):
        isi.append(i + " " * 5 + k)
    lebar_isi = len(isi[0])

    # Layar sempit: ikon dibuang, hanya teks
    if lebar_layar() < lebar_isi + 10:
        isi = kanan
        lebar_isi = lebar_teks

    pad = 3
    lebar_dalam = lebar_isi + pad * 2
    baris = ["╔" + "═" * lebar_dalam + "╗",
             "║" + " " * lebar_dalam + "║"]
    for b in isi:
        baris.append("║" + " " * pad + b.ljust(lebar_isi) + " " * pad + "║")
    baris.append("║" + " " * lebar_dalam + "║")
    baris.append("╚" + "═" * lebar_dalam + "╝")
    return baris


def tampilkan_logo():
    """Mencetak banner logo di tengah layar (dipanggil di atas menu awal)."""
    baris = susun_logo()
    lebar_blok = max(len(b) for b in baris)
    geser = max(0, (lebar_layar() - lebar_blok) // 2)

    print()
    for b in baris:
        print(" " * geser + b)
    print()


def jeda():
    input("\nTekan Enter untuk melanjutkan...")


def rupiah(angka):
    """Mengubah nominal angka ke dalam format rupiah"""
    return "Rp" + f"{angka:,}".replace(",", ".")


def input_teks(label, maks=None, boleh_kosong=False):
    """Input teks; diulang sampai tidak kosong (kecuali boleh_kosong)."""
    while True:
        nilai = input(label).strip()
        if nilai == "" and not boleh_kosong:
            print("[!] Input tidak boleh kosong.")
        elif maks is not None and len(nilai) > maks:
            print(f"[!] Maksimal {maks} karakter.")
        else:
            return nilai


def input_password(label):
    """Input password (tersembunyi bila terminal mendukung)."""
    try:
        return getpass.getpass(label)
    except Exception:
        return input(label)


def input_password_baru(label="Password baru (min. 6 karakter): "):
    """Input password baru dengan validasi panjang dan konfirmasi."""
    while True:
        pw = input_password(label)
        if len(pw) < 6:
            print("[!] Password minimal 6 karakter.")
            continue
        if not password_kuat(pw):
            print("[!] Password wajib kombinasi huruf, angka, dan simbol.")
            continue
        ulang = input_password("Ulangi password baru: ")
        if pw != ulang:
            print("[!] Konfirmasi password tidak sama.")
            continue
        return pw


def input_angka_bulat(label, minimum=None, maksimum=None):
    """Input bilangan bulat dengan batas minimum/maksimum."""
    while True:
        teks = input(label).strip()
        if not teks.lstrip("-").isdigit():
            print("[!] Masukkan angka bilangan bulat.")
            continue
        angka = int(teks)
        if minimum is not None and angka < minimum:
            print(f"[!] Nilai minimal {minimum}.")
        elif maksimum is not None and angka > maksimum:
            print(f"[!] Nilai maksimal {maksimum}.")
        else:
            return angka


def input_tanggal(label):
    """Input tanggal format YYYY-MM-DD."""
    while True:
        teks = input(label).strip()
        try:
            return datetime.strptime(teks, "%Y-%m-%d").date()
        except ValueError:
            print("[!] Format tanggal salah. Gunakan YYYY-MM-DD (contoh 2026-11-19).")


def konfirmasi(pertanyaan):
    """Pertanyaan ya/tidak. Mengembalikan True bila jawabannya ya."""
    while True:
        jawab = input(pertanyaan + " (y/t): ").strip().lower()
        if jawab in ("y", "ya"):
            return True
        if jawab in ("t", "tidak", "n"):
            return False
        print("[!] Jawab dengan 'y' atau 't'.")


def hanya_huruf(teks):
    """True bila teks hanya berisi huruf (spasi antarkata boleh)."""
    return re.fullmatch(r"[A-Za-z ]+", teks) is not None


def username_valid(teks):
    """Username wajib mengandung kombinasi angka dan simbol."""
    ada_angka = any(c.isdigit() for c in teks)
    ada_simbol = any(c in string.punctuation for c in teks)
    return ada_angka and ada_simbol


def password_kuat(pw):
    """Password wajib kombinasi huruf, angka, dan simbol."""
    ada_huruf = any(c.isalpha() for c in pw)
    ada_angka = any(c.isdigit() for c in pw)
    ada_simbol = any(c in string.punctuation for c in pw)
    return ada_huruf and ada_angka and ada_simbol


def tampilkan_ketentuan_akun():
    print("Ketentuan pengisian:")
    print("  - Nama lengkap : hanya huruf")
    print("  - Username     : wajib kombinasi angka dan simbol, tanpa spasi (contoh: budi_01)")
    print("  - Password     : minimal 6 karakter, wajib kombinasi huruf, angka, dan simbol")
    print()


def input_cek(label, cek, maks=None, boleh_kosong=False):
    """Input teks yang divalidasi. cek(nilai) -> None bila valid, atau pesan error."""
    while True:
        nilai = input_teks(label, maks=maks, boleh_kosong=boleh_kosong)
        if nilai == "":
            return ""
        pesan = cek(nilai)
        if pesan:
            print("[!] " + pesan)
        else:
            return nilai


def nama_kendaraan_dipakai(nama, kecuali_id=None):
    if kecuali_id is None:
        hasil = jalankan(
            "SELECT 1 FROM kendaraan WHERE LOWER(nama_kendaraan) = LOWER(%s)",
            (nama,), "satu",
        )
    else:
        hasil = jalankan(
            "SELECT 1 FROM kendaraan WHERE LOWER(nama_kendaraan) = LOWER(%s) "
            "AND id_kendaraan <> %s",
            (nama, kecuali_id), "satu",
        )
    return hasil is not None


def cek_nama_kendaraan(nama, kecuali_id=None):
    if len(nama) < 5:
        return "Nama kendaraan minimal 5 karakter."
    if not re.fullmatch(r"[A-Za-z0-9 ]+", nama):
        return "Nama kendaraan tidak boleh mengandung simbol."
    if nama_kendaraan_dipakai(nama, kecuali_id):
        return "Nama kendaraan sudah terdaftar."
    return None


def cek_jenis(jenis):
    if jenis.lower() not in ("motor", "mobil"):
        return "Jenis kendaraan hanya boleh Motor atau Mobil."
    return None


def cek_merek(merek):
    if len(merek) < 3:
        return "Merek minimal 3 karakter."
    if not hanya_huruf(merek):
        return "Merek hanya boleh berisi huruf (tanpa angka dan simbol)."
    return None


def format_nopol(teks):
    """Huruf besar + spasi otomatis. 'n1234ab' -> 'N 1234 AB'."""
    bersih = teks.replace(" ", "").upper()
    cocok = re.fullmatch(r"([A-Z]{1,2})(\d{1,4})([A-Z]{0,3})", bersih)
    if cocok:
        return " ".join(bagian for bagian in cocok.groups() if bagian)
    return " ".join(teks.upper().split())


def cek_nopol(teks, kecuali_id=None):
    if not re.fullmatch(r"[A-Za-z0-9 ]+", teks):
        return "Nomor polisi tidak boleh mengandung simbol."
    if len(teks.replace(" ", "")) < 3:
        return "Nomor polisi minimal 3 karakter."
    if nopol_dipakai(format_nopol(teks), kecuali_id):
        return "Nomor polisi sudah terdaftar."
    return None


def tampilkan_tabel(judul_kolom, baris, lebar):
    """Mencetak tabel teks. Teks yang panjang dilanjutkan ke baris berikutnya."""
    def cetak_baris(isi):
        sel = [textwrap.wrap(str(x), l) or [""] for x, l in zip(isi, lebar)]
        for n in range(max(len(c) for c in sel)):
            print(" | ".join((c[n] if n < len(c) else "").ljust(l)
                             for c, l in zip(sel, lebar)))

    garis_tabel = sum(lebar) + 3 * (len(lebar) - 1)
    cetak_baris(judul_kolom)
    print("-" * garis_tabel)
    for b in baris:
        cetak_baris(b)


# =====================================================================
# AUTENTIKASI
# =====================================================================
def ada_pemilik():
    hasil = jalankan(
        "SELECT COUNT(*) FROM pengguna WHERE peran_pengguna = 'pemilik'",
        hasil="satu",
    )
    return hasil[0] > 0


def username_dipakai(username, kecuali_id=None):
    if kecuali_id is None:
        hasil = jalankan(
            "SELECT 1 FROM pengguna WHERE LOWER(username) = LOWER(%s)",
            (username,), "satu",
        )
    else:
        hasil = jalankan(
            "SELECT 1 FROM pengguna WHERE LOWER(username) = LOWER(%s) "
            "AND id_pengguna <> %s",
            (username, kecuali_id), "satu",
        )
    return hasil is not None


def registrasi_pemilik():
    judul("Registrasi Pemilik")
    tampilkan_ketentuan_akun()
    # Ulangi sampai data valid (lengkap & username belum dipakai)
    while True:
        nama = input_teks("Nama lengkap : ", maks=100)
        if not hanya_huruf(nama):
            print("[!] Nama lengkap hanya boleh berisi huruf.\n")
            continue
        username = input_teks("Username     : ", maks=50)
        if " " in username:
            print("[!] Username tidak boleh mengandung spasi.\n")
            continue
        if not username_valid(username):
            print("[!] Username wajib kombinasi angka dan simbol.\n")
            continue
        if username_dipakai(username):
            print("[!] Username sudah digunakan. Coba lagi.\n")
            continue
        break
    password = input_password_baru("Password (min. 6 karakter): ")

    kode = buat_kode_pemulihan()
    jalankan(
        "INSERT INTO pengguna (username, password_hash, nama_lengkap, "
        "peran_pengguna, kode_pemulihan_hash) VALUES (%s, %s, %s, 'pemilik', %s)",
        (username, buat_hash(password), nama, buat_hash(kode)),
    )

    print("\n[✓] Akun pemilik berhasil dibuat.")
    garis("-")
    print("KODE PEMULIHAN ANDA (hanya ditampilkan SATU KALI):")
    print(f"\n        {kode}\n")
    print("Catat dan simpan baik-baik. Jika kode hilang, password pemilik")
    print("tidak dapat dipulihkan.")
    garis("-")
    jeda()


def lupa_password():
    judul("Lupa Password Pemilik")
    username = input_teks("Username      : ")
    kode = input_teks("Kode pemulihan: ")

    baris = jalankan(
        "SELECT id_pengguna, kode_pemulihan_hash FROM pengguna "
        "WHERE username = %s AND peran_pengguna = 'pemilik'",
        (username,), "satu",
    )
    if baris is None or not cek_hash(kode, baris[1]):
        print("\n[!] Username atau kode pemulihan salah.")
        jeda()
        return

    password_baru = input_password_baru()
    jalankan(
        "UPDATE pengguna SET password_hash = %s WHERE id_pengguna = %s",
        (buat_hash(password_baru), baris[0]),
    )
    print("\n[✓] Password baru berhasil disimpan. Silakan login.")
    jeda()


def login():
    """Mengembalikan dict pengguna bila berhasil, None bila gagal."""
    judul("Login")
    username = input_teks("Username: ")
    password = input_password("Password: ")

    baris = jalankan(
        "SELECT id_pengguna, username, password_hash, nama_lengkap, peran_pengguna "
        "FROM pengguna WHERE username = %s",
        (username,), "satu",
    )
    if baris is None or not cek_hash(password, baris[2]):
        print("\n[!] Login gagal: username atau password salah.")
        jeda()
        return None

    return {
        "id": baris[0],
        "username": baris[1],
        "nama": baris[3],
        "peran": baris[4],
    }


# =====================================================================
# KELOLA DATA KENDARAAN (pemilik)
# =====================================================================
def ambil_kendaraan():
    return jalankan(
        "SELECT id_kendaraan, nama_kendaraan, jenis_kendaraan, merek_kendaraan, "
        "nomor_polisi FROM kendaraan ORDER BY id_kendaraan",
        hasil="semua",
    )


def tampilkan_kendaraan(daftar):
    """Nomor urut 1,2,3,... (bukan ID database)."""
    baris = [[i, k[1], k[2], k[3], k[4]] for i, k in enumerate(daftar, start=1)]
    tampilkan_tabel(
        ["No", "Nama", "Jenis", "Merek", "No. Polisi"],
        baris,
        [4, 25, 15, 15, 12],
    )


def pilih_kendaraan(label="Pilih nomor kendaraan: "):
    """Menampilkan daftar & meminta nomor kendaraan. None bila tidak ada."""
    daftar = ambil_kendaraan()
    if not daftar:
        print("[!] Belum ada data kendaraan.")
        return None
    tampilkan_kendaraan(daftar)
    nomor = input_angka_bulat(label, 1, len(daftar))
    return daftar[nomor - 1]  # k[0] tetap id_kendaraan asli di database


def nopol_dipakai(nopol, kecuali_id=None):
    if kecuali_id is None:
        hasil = jalankan(
            "SELECT 1 FROM kendaraan WHERE UPPER(nomor_polisi) = %s",
            (nopol,), "satu",
        )
    else:
        hasil = jalankan(
            "SELECT 1 FROM kendaraan WHERE UPPER(nomor_polisi) = %s "
            "AND id_kendaraan <> %s",
            (nopol, kecuali_id), "satu",
        )
    return hasil is not None


def tambah_kendaraan():
    judul("Tambah Kendaraan")
    nama = input_cek("Nama kendaraan   : ", cek_nama_kendaraan, maks=100)
    jenis = input_cek("Jenis (Motor/Mobil): ", cek_jenis, maks=50).capitalize()
    merek = input_cek("Merek            : ", cek_merek, maks=50)
    nopol = format_nopol(input_cek("Nomor polisi     : ", cek_nopol, maks=15))
    jalankan(
        "INSERT INTO kendaraan (nama_kendaraan, jenis_kendaraan, merek_kendaraan, "
        "nomor_polisi) VALUES (%s, %s, %s, %s)",
        (nama, jenis, merek, nopol),
    )
    print("\n[✓] Data kendaraan berhasil disimpan.")


def lihat_kendaraan():
    judul("Daftar Kendaraan")
    daftar = ambil_kendaraan()
    if not daftar:
        print("[!] Belum ada data kendaraan.")
    else:
        tampilkan_kendaraan(daftar)


def ubah_kendaraan():
    judul("Ubah Kendaraan")
    k = pilih_kendaraan()
    if k is None:
        return
    print("\nKosongkan input jika tidak ingin mengubah bagian tersebut.")
    nama = input_cek(f"Nama [{k[1]}]: ",
                     lambda x: cek_nama_kendaraan(x, k[0]),
                     maks=100, boleh_kosong=True) or k[1]
    jenis = input_cek(f"Jenis (Motor/Mobil) [{k[2]}]: ", cek_jenis,
                      maks=50, boleh_kosong=True).capitalize() or k[2]
    merek = input_cek(f"Merek [{k[3]}]: ", cek_merek,
                      maks=50, boleh_kosong=True) or k[3]
    nopol_isi = input_cek(f"No. polisi [{k[4]}]: ",
                          lambda x: cek_nopol(x, k[0]),
                          maks=15, boleh_kosong=True)
    nopol = format_nopol(nopol_isi) if nopol_isi else k[4]
    jalankan(
        "UPDATE kendaraan SET nama_kendaraan=%s, jenis_kendaraan=%s, "
        "merek_kendaraan=%s, nomor_polisi=%s WHERE id_kendaraan=%s",
        (nama, jenis, merek, nopol, k[0]),
    )
    print("\n[✓] Perubahan data kendaraan berhasil disimpan.")


def hapus_kendaraan():
    judul("Hapus Kendaraan")
    k = pilih_kendaraan("Pilih nomor kendaraan yang dihapus: ")
    if k is None:
        return
    if not konfirmasi(f"Yakin hapus kendaraan '{k[1]}' ({k[4]})?"):
        print("Penghapusan dibatalkan.")
        return
    try:
        jalankan("DELETE FROM kendaraan WHERE id_kendaraan = %s", (k[0],))
        print("\n[✓] Data kendaraan berhasil dihapus.")
    except psycopg2.errors.ForeignKeyViolation:
        print("\n[!] Kendaraan tidak dapat dihapus karena sudah dipakai pada")
        print("    catatan pengeluaran. Hapus catatan terkait terlebih dahulu.")


def menu_kendaraan():
    """Submenu kendaraan; berulang sampai pemilik memilih Kembali."""
    while True:
        judul("Kelola Data Kendaraan")
        print("1. Tambah kendaraan")
        print("2. Lihat daftar kendaraan")
        print("3. Ubah kendaraan")
        print("4. Hapus kendaraan")
        print("0. Kembali ke menu pemilik")
        pilihan = input("Pilih: ").strip()
        if pilihan == "1":
            tambah_kendaraan()
        elif pilihan == "2":
            lihat_kendaraan()
        elif pilihan == "3":
            ubah_kendaraan()
        elif pilihan == "4":
            hapus_kendaraan()
        elif pilihan == "0":
            return
        else:
            print("[!] Pilihan tidak valid.")
        jeda()


# =====================================================================
# KELOLA DATA ANGGOTA KELUARGA (pemilik)
# =====================================================================
def ambil_anggota():
    return jalankan(
        "SELECT id_pengguna, nama_lengkap, username FROM pengguna "
        "WHERE peran_pengguna = 'anggota' ORDER BY id_pengguna",
        hasil="semua",
    )


def pilih_anggota(label="Pilih nomor anggota (0 = batal): "):
    """Menampilkan anggota dengan nomor urut 1,2,3,... lalu memilih salah satu."""
    daftar = ambil_anggota()
    if not daftar:
        print("[!] Belum ada akun anggota.")
        return None
    baris = [[i, a[1], a[2]] for i, a in enumerate(daftar, start=1)]
    tampilkan_tabel(["No", "Nama Lengkap", "Username"], baris, [4, 30, 20])
    nomor = input_angka_bulat(label, 0, len(daftar))
    if nomor == 0:
        print("\nDibatalkan.")
        return None
    return daftar[nomor - 1]  # a[0] tetap id_pengguna asli di database


def buat_akun_anggota():
    judul("Buat Akun Anggota")
    tampilkan_ketentuan_akun()
    while True:
        nama = input_teks("Nama lengkap: ", maks=100)
        if hanya_huruf(nama):
            break
        print("[!] Nama lengkap hanya boleh berisi huruf.")
    while True:
        username = input_teks("Username    : ", maks=50)
        if " " in username:
            print("[!] Username tidak boleh mengandung spasi.")
        elif not username_valid(username):
            print("[!] Username wajib kombinasi angka dan simbol.")
        elif username_dipakai(username):
            print("[!] Username sudah digunakan.")
        else:
            break
    password = input_password_baru("Password (min. 6 karakter): ")
    jalankan(
        "INSERT INTO pengguna (username, password_hash, nama_lengkap, peran_pengguna) "
        "VALUES (%s, %s, %s, 'anggota')",
        (username, buat_hash(password), nama),
    )
    print("\n[✓] Akun anggota berhasil dibuat.")


def lihat_anggota():
    judul("Daftar Pemilik dan Anggota Keluarga")
    # Tabel 1: pemilik kendaraan
    print("\n-- Pemilik Kendaraan --")
    pemilik = jalankan(
        "SELECT nama_lengkap, username FROM pengguna "
        "WHERE peran_pengguna = 'pemilik'",
        hasil="semua",
    )
    tampilkan_tabel(["Nama Lengkap", "Username"], pemilik, [30, 20])

    # Tabel 2: anggota keluarga (nomor urut mulai dari 1)
    print("\n-- Anggota Keluarga --")
    daftar = ambil_anggota()
    if not daftar:
        print("[!] Belum ada akun anggota.")
    else:
        baris = [[i, a[1], a[2]] for i, a in enumerate(daftar, start=1)]
        tampilkan_tabel(["No", "Nama Lengkap", "Username"], baris, [4, 30, 20])


def ubah_anggota():
    judul("Ubah Data Anggota")
    a = pilih_anggota()
    if a is None:
        return
    print("\nKosongkan input jika tidak ingin mengubah bagian tersebut.")
    nama = input_teks(f"Nama lengkap [{a[1]}]: ", maks=100, boleh_kosong=True) or a[1]
    while True:
        username = input_teks(f"Username [{a[2]}]: ", maks=50, boleh_kosong=True) or a[2]
        if " " in username:
            print("[!] Username tidak boleh mengandung spasi.")
        elif username_dipakai(username, kecuali_id=a[0]):
            print("[!] Username sudah digunakan.")
        else:
            break
    jalankan(
        "UPDATE pengguna SET nama_lengkap=%s, username=%s WHERE id_pengguna=%s",
        (nama, username, a[0]),
    )
    print("\n[✓] Perubahan data anggota berhasil disimpan.")


def hapus_anggota():
    judul("Hapus Akun Anggota")
    a = pilih_anggota("Pilih nomor anggota yang dihapus (0 = batal): ")
    if a is None:
        return
    if not konfirmasi(f"Yakin hapus akun '{a[1]}' ({a[2]})?"):
        print("Penghapusan dibatalkan.")
        return
    try:
        jalankan("DELETE FROM pengguna WHERE id_pengguna = %s", (a[0],))
        print("\n[✓] Akun anggota berhasil dihapus.")
    except psycopg2.errors.ForeignKeyViolation:
        print("\n[!] Akun tidak dapat dihapus karena anggota ini sudah memiliki")
        print("    catatan pengeluaran. Hapus catatan terkait terlebih dahulu.")


def verifikasi_password(pengguna, label="Masukkan password Anda untuk verifikasi: "):
    """Meminta password pengguna yang sedang login & memeriksa ke database."""
    pw = input_password(label)
    baris = jalankan(
        "SELECT password_hash FROM pengguna WHERE id_pengguna = %s",
        (pengguna["id"],), "satu",
    )
    return baris is not None and cek_hash(pw, baris[0])


def reset_password_anggota(pemilik):
    judul("Reset Password Anggota")
    if not verifikasi_password(pemilik, "Password pemilik (verifikasi): "):
        print("\n[!] Password pemilik salah.")
        return
    a = pilih_anggota("Pilih nomor anggota (0 = batal): ")
    if a is None:
        return
    password_baru = input_password_baru(f"Password baru untuk {a[2]} (min. 6 karakter): ")
    jalankan(
        "UPDATE pengguna SET password_hash = %s WHERE id_pengguna = %s",
        (buat_hash(password_baru), a[0]),
    )
    print("\n[✓] Password anggota berhasil direset.")


def menu_anggota(pemilik):
    """Submenu anggota; berulang sampai pemilik memilih Kembali."""
    while True:
        judul("Kelola Data Anggota Keluarga")
        print("1. Buat akun anggota")
        print("2. Lihat daftar anggota")
        print("3. Ubah data anggota")
        print("4. Hapus akun anggota")
        print("5. Reset password anggota")
        print("0. Kembali ke menu pemilik")
        pilihan = input("Pilih: ").strip()
        if pilihan == "1":
            buat_akun_anggota()
        elif pilihan == "2":
            lihat_anggota()
        elif pilihan == "3":
            ubah_anggota()
        elif pilihan == "4":
            hapus_anggota()
        elif pilihan == "5":
            reset_password_anggota(pemilik)
        elif pilihan == "0":
            return
        else:
            print("[!] Pilihan tidak valid.")
        jeda()


# =====================================================================
# CATAT PENGELUARAN (pemilik & anggota)
# =====================================================================
def pilih_kategori():
    print("\nKategori biaya:")
    for i, nama in enumerate(KATEGORI, start=1):
        print(f"  {i}. {nama}")
    nomor = input_angka_bulat("Pilih kategori: ", 1, len(KATEGORI))
    return KATEGORI[nomor - 1]



def catat_pengeluaran(pengguna):
    judul("Catat Pengeluaran")
    daftar = ambil_kendaraan()
    if not daftar:
        print("[!] Belum ada kendaraan terdaftar. Minta pemilik menambahkan")
        print("    data kendaraan terlebih dahulu.")
        jeda()
        return

    tanggal = input_tanggal("Tanggal transaksi (YYYY-MM-DD): ")
    kategori = pilih_kategori()
    nominal = input_angka_bulat("Nominal biaya (Rp, bilangan bulat > 0): ", minimum=1)
    keterangan = input_teks("Keterangan singkat: ", maks=255)

    print("\nDaftar kendaraan:")
    tampilkan_kendaraan(daftar)
    nomor_kendaraan = input_angka_bulat("Pilih nomor kendaraan: ", 1, len(daftar))
    id_kendaraan = daftar[nomor_kendaraan - 1][0]

    jalankan(
        "INSERT INTO pengeluaran (tanggal_transaksi, kategori_biaya, nominal_biaya, "
        "keterangan_biaya, id_kendaraan, id_pencatat) VALUES (%s,%s,%s,%s,%s,%s)",
        (tanggal, kategori, nominal, keterangan, id_kendaraan, pengguna["id"]),
    )
    print("\n[✓] Catatan pengeluaran berhasil disimpan.")
    jeda()


# =====================================================================
# RIWAYAT PENGELUARAN
# =====================================================================
SQL_RIWAYAT = (
    "SELECT p.id_pengeluaran, p.tanggal_transaksi, p.kategori_biaya, "
    "p.nominal_biaya, p.keterangan_biaya, k.nama_kendaraan, u.nama_lengkap "
    "FROM pengeluaran p "
    "JOIN kendaraan k ON k.id_kendaraan = p.id_kendaraan "
    "JOIN pengguna u ON u.id_pengguna = p.id_pencatat "
)


def ambil_riwayat(id_pencatat=None):
    """id_pencatat=None -> semua catatan (pemilik)."""
    if id_pencatat is None:
        return jalankan(
            SQL_RIWAYAT + "ORDER BY p.tanggal_transaksi, p.id_pengeluaran",
            hasil="semua",
        )
    return jalankan(
        SQL_RIWAYAT + "WHERE p.id_pencatat = %s "
        "ORDER BY p.tanggal_transaksi, p.id_pengeluaran",
        (id_pencatat,), "semua",
    )


def tampilkan_riwayat(data):
    baris = []
    for i, r in enumerate(data, start=1):
        baris.append([i, r[1].strftime("%Y-%m-%d"), r[2], rupiah(r[3]),
                      r[4], r[5], r[6]])
    tampilkan_tabel(
        ["No", "Tanggal", "Kategori", "Nominal", "Keterangan", "Kendaraan", "Pencatat"],
        baris,
        [4, 10, 19, 13, 24, 18, 18],
    )


def lihat_riwayat(pengguna):
    judul("Riwayat Pengeluaran" if pengguna["peran"] == "pemilik"
          else "Riwayat Pengeluaran Saya")
    if pengguna["peran"] == "pemilik":
        data = ambil_riwayat()
    else:
        data = ambil_riwayat(pengguna["id"])

    if not data:
        print("Riwayat pengeluaran masih kosong.")
    else:
        tampilkan_riwayat(data)
    jeda()


# =====================================================================
# HAPUS CATATAN (pemilik)
# =====================================================================
def hapus_catatan():
    judul("Hapus Catatan Pengeluaran")
    data = ambil_riwayat()
    if not data:
        print("Riwayat pengeluaran masih kosong.")
        jeda()
        return

    tampilkan_riwayat(data)
    nomor = input_angka_bulat("\nMasukkan nomor catatan yang dihapus: ")

    # Cek apakah nomor terdaftar (nomor urut tabel, bukan ID database)
    ditemukan = None
    if 1 <= nomor <= len(data):
        ditemukan = data[nomor - 1]
    if ditemukan is None:
        print("\n[!] Nomor catatan tidak ditemukan.")
        jeda()
        return

    print(f"\nCatatan: {ditemukan[1]} | {ditemukan[2]} | {rupiah(ditemukan[3])} "
          f"| {ditemukan[4]}")
    if not konfirmasi("Yakin ingin menghapus catatan ini?"):
        print("\nPenghapusan dibatalkan.")
        jeda()
        return

    jalankan("DELETE FROM pengeluaran WHERE id_pengeluaran = %s", (ditemukan[0],))
    print("\n[✓] Catatan berhasil dihapus.")
    jeda()


# =====================================================================
# UBAH PASSWORD
# =====================================================================
def ubah_password(pengguna):
    judul("Ubah Password")

    # Verifikasi password dulu (pemilik dan anggota)
    if not verifikasi_password(pengguna):
        print("\n[!] Verifikasi gagal. Password salah.")
        jeda()
        return

    lama = input_password("Password lama : ")
    baris = jalankan(
        "SELECT password_hash FROM pengguna WHERE id_pengguna = %s",
        (pengguna["id"],), "satu",
    )
    if baris is None or not cek_hash(lama, baris[0]):
        print("\n[!] Password lama salah.")
        jeda()
        return

    baru = input_password_baru()
    jalankan(
        "UPDATE pengguna SET password_hash = %s WHERE id_pengguna = %s",
        (buat_hash(baru), pengguna["id"]),
    )
    print("\n[✓] Password berhasil diubah.")
    jeda()


# =====================================================================
# TOTAL PENGELUARAN (pemilik)
# =====================================================================
def total_pengeluaran():
    judul("Total Pengeluaran")

    # 1. Pilih kategori (salah satu atau semua)
    print("Kategori biaya:")
    for i, nama in enumerate(KATEGORI, start=1):
        print(f"  {i}. {nama}")
    print(f"  {len(KATEGORI) + 1}. Semua kategori")
    pilihan = input_angka_bulat("Pilih kategori: ", 1, len(KATEGORI) + 1)
    semua_kategori = pilihan == len(KATEGORI) + 1
    kategori_dipilih = KATEGORI if semua_kategori else [KATEGORI[pilihan - 1]]

    # 2. Pilih jenis periode
    print("\nJenis periode:")
    print("  1. Bulanan")
    print("  2. Rentang tanggal")
    jenis = input_angka_bulat("Pilih periode: ", 1, 2)

    if jenis == 1:
        bulan = input_angka_bulat("Bulan (1-12): ", 1, 12)
        tahun = input_angka_bulat("Tahun (contoh 2026): ", 2000, 2100)
        tanggal_awal = date(tahun, bulan, 1)
        tanggal_akhir = date(tahun, bulan, calendar.monthrange(tahun, bulan)[1])
        label_periode = f"{NAMA_BULAN[bulan - 1]} {tahun}"
    else:
        tanggal_awal = input_tanggal("Tanggal awal  (YYYY-MM-DD): ")
        tanggal_akhir = input_tanggal("Tanggal akhir (YYYY-MM-DD): ")
        if tanggal_akhir < tanggal_awal:
            print("\n[!] Tanggal akhir tidak boleh lebih awal dari tanggal awal.")
            jeda()
            return
        label_periode = f"{tanggal_awal} s/d {tanggal_akhir}"

    # 3. Ambil catatan dari database
    data = jalankan(
        "SELECT kategori_biaya, nominal_biaya FROM pengeluaran "
        "WHERE tanggal_transaksi BETWEEN %s AND %s",
        (tanggal_awal, tanggal_akhir), "semua",
    )

    # 4. Jumlahkan nominal per kategori (perulangan + penjumlahan)
    subtotal = {nama: 0 for nama in kategori_dipilih}
    banyak = 0
    for kategori, nominal in data:
        if kategori in subtotal:
            subtotal[kategori] += nominal
            banyak += 1

    # 5. Tampilkan hasil
    print()
    garis("-")
    print(f"Periode : {label_periode}")
    garis("-")
    if banyak == 0:
        print("Tidak ada catatan pada periode ini.")
        print(f"Total   : {rupiah(0)}")
    elif not semua_kategori:
        nama = kategori_dipilih[0]
        print(f"Total pengeluaran {nama}: {rupiah(subtotal[nama])}")
        print(f"({banyak} catatan)")
    else:
        total_semua = 0
        for nama in KATEGORI:
            print(f"{nama.ljust(22)}: {rupiah(subtotal[nama]).rjust(14)}")
            total_semua += subtotal[nama]
        garis("-")
        print(f"{'TOTAL KESELURUHAN'.ljust(22)}: {rupiah(total_semua).rjust(14)}")
        print(f"({banyak} catatan)")
    garis("-")
    jeda()


# =====================================================================
# MENU PEMILIK & ANGGOTA
# =====================================================================
def menu_pemilik(pengguna):
    """Loop menu pemilik. Selesai saat logout."""
    while True:
        judul(f"Menu Pemilik - {pengguna['nama']}")
        print("1. Kelola data kendaraan")
        print("2. Kelola data anggota keluarga")
        print("3. Catat pengeluaran")
        print("4. Lihat riwayat pengeluaran")
        print("5. Hapus catatan pengeluaran")
        print("6. Ubah password")
        print("7. Lihat total pengeluaran")
        print("0. Logout")
        pilihan = input("Pilih: ").strip()

        if pilihan == "1":
            menu_kendaraan()
        elif pilihan == "2":
            menu_anggota(pengguna)
        elif pilihan == "3":
            catat_pengeluaran(pengguna)
        elif pilihan == "4":
            lihat_riwayat(pengguna)
        elif pilihan == "5":
            hapus_catatan()
        elif pilihan == "6":
            ubah_password(pengguna)
        elif pilihan == "7":
            total_pengeluaran()
        elif pilihan == "0":
            print("\nAnda telah logout.")
            return
        else:
            print("[!] Pilihan tidak valid. Masukkan angka sesuai menu.")
            jeda()


def menu_anggota_keluarga(pengguna):
    """Loop menu anggota keluarga. Selesai saat logout."""
    while True:
        judul(f"Menu Anggota - {pengguna['nama']}")
        print("1. Catat pengeluaran")
        print("2. Lihat riwayat saya")
        print("3. Ubah password")
        print("0. Logout")
        pilihan = input("Pilih: ").strip()

        if pilihan == "1":
            catat_pengeluaran(pengguna)
        elif pilihan == "2":
            lihat_riwayat(pengguna)
        elif pilihan == "3":
            ubah_password(pengguna)
        elif pilihan == "0":
            print("\nAnda telah logout.")
            return
        else:
            print("[!] Pilihan tidak valid. Masukkan angka sesuai menu.")
            jeda()


# =====================================================================
# MENU AWAL
# =====================================================================
def menu_awal():
    while True:
        judul("KASRA - Pencatatan Biaya Kendaraan")
        pemilik_ada = ada_pemilik()

        # Registrasi hanya tampil jika belum ada akun pemilik
        pilihan_menu = []
        if not pemilik_ada:
            pilihan_menu.append(("Registrasi Pemilik", "registrasi"))
        pilihan_menu.append(("Login", "login"))
        pilihan_menu.append(("Lupa Password (Pemilik)", "lupa"))
        pilihan_menu.append(("Keluar", "keluar"))

        for i, (nama, _) in enumerate(pilihan_menu, start=1):
            print(f"{i}. {nama}")
        nomor = input("Pilih: ").strip()

        if not nomor.isdigit() or not (1 <= int(nomor) <= len(pilihan_menu)):
            print("[!] Pilihan tidak valid. Masukkan angka sesuai menu.")
            jeda()
            continue

        aksi = pilihan_menu[int(nomor) - 1][1]

        if aksi == "registrasi":
            registrasi_pemilik()
        elif aksi == "login":
            pengguna = login()
            if pengguna is not None:
                if pengguna["peran"] == "pemilik":
                    menu_pemilik(pengguna)
                else:
                    menu_anggota_keluarga(pengguna)
        elif aksi == "lupa":
            if not pemilik_ada:
                print("\n[!] Belum ada akun pemilik. Lakukan registrasi terlebih dahulu.")
                jeda()
            else:
                lupa_password()
        elif aksi == "keluar":
            print("\nTerima kasih telah menggunakan KASRA. Sampai jumpa!")
            return


def layar_penuh():
    """Maksimalkan jendela konsol (hanya berpengaruh di CMD/PowerShell klasik)."""
    if os.name == "nt":
        try:
            ctypes.windll.user32.ShowWindow(
                ctypes.windll.kernel32.GetConsoleWindow(), 3)  # 3 = maximize
            time.sleep(0.3)  # beri waktu jendela selesai membesar
        except Exception:
            pass


def main():
    layar_penuh()
    if not koneksi_database():
        return
    try:
        menu_awal()
    except (KeyboardInterrupt, EOFError):
        print("\n\nProgram dihentikan.")
    except psycopg2.Error as e:
        print("\n[!] Terjadi kesalahan database:", str(e).strip())
    finally:
        conn.close()


if __name__ == "__main__":
    main()


    