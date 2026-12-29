import sqlite3
from math import isfinite
from abc import ABC, abstractmethod
from datetime import date, datetime
from pathlib import Path

DATABASE = Path(__file__).with_name("pola_hidup.db")

def cek_tanggal(teks):
    try:
        return date.fromisoformat(teks).isoformat()
    except ValueError:
        raise ValueError("Pilih tanggal yang valid.") from None

def cek_jam(teks):
    try:
        return datetime.strptime(teks, "%H:%M")
    except ValueError:
        raise ValueError("Gunakan format jam 24 jam, misalnya 06:30.") from None

def angka(teks):
    try:
        nilai = float(str(teks).replace(",", "."))
    except ValueError:
        raise ValueError("Isian harus berupa angka.") from None
    if not isfinite(nilai) or nilai < 0:
        raise ValueError("Masukkan angka valid yang tidak negatif.")
    return nilai

class Mahasiswa:
    def __init__(self, nim, nama):
        self.__nim = nim.strip()
        self.nama = " ".join(nama.split())
        if not self.__nim or not self.nama:
            raise ValueError("NIM dan nama wajib diisi.")

    def getNim(self):
        return self.__nim

class AktivitasHarian(ABC):
    def __init__(self, tanggal, isi, nilai):
        self.id = None
        self.tanggal = cek_tanggal(tanggal)
        self.isi = str(isi).strip()
        self.nilai = str(nilai).strip()
        if not self.isi or not self.nilai:
            raise ValueError("Lengkapi kedua isian aktivitas.")

    @abstractmethod
    def hitungNilai(self):
        pass

class AktivitasTidur(AktivitasHarian):
    jenis = "tidur"

    def hitungNilai(self):
        mulai = cek_jam(self.isi)
        bangun = cek_jam(self.nilai)
        # Jika melewati tengah malam, sisa pembagian memberi durasi yang benar.
        menit = (bangun.hour - mulai.hour) * 60 + bangun.minute - mulai.minute
        if menit == 0:
            raise ValueError("Jam tidur dan bangun harus berbeda.")
        return (menit % 1440) / 60

    def __str__(self):
        jam = f"{round(self.hitungNilai(), 2):g}".replace(".", ",")
        return f"{self.isi} – {self.nilai} ({jam} jam)"

class CatatanMakan(AktivitasHarian):
    jenis = "makan"

    def hitungNilai(self):
        cek_jam(self.nilai)
        return 1  # Satu catatan berarti satu kali makan.

    def __str__(self):
        return f"{self.isi} pukul {self.nilai}"

class CatatanAir(AktivitasHarian):
    jenis = "air"

    def hitungNilai(self):
        jumlah = angka(self.isi)
        target = angka(self.nilai)
        if target == 0:
            raise ValueError("Target air harus lebih dari nol.")
        persen = jumlah / target * 100
        if not isfinite(persen):
            raise ValueError("Periksa kembali jumlah dan target air.")
        return persen

    def __str__(self):
        return f"{angka(self.isi):g} dari {angka(self.nilai):g} mL"

class AktivitasOlahraga(AktivitasHarian):
    jenis = "olahraga"

    def hitungNilai(self):
        menit = angka(self.nilai)
        if not 0 < menit <= 1440:
            raise ValueError("Durasi harus lebih dari 0 dan maksimal 1.440 menit.")
        return menit

    def __str__(self):
        return f"{self.isi} selama {self.hitungNilai():g} menit"

def buat_aktivitas(jenis, tanggal, isi, nilai):
    if jenis == "tidur":
        kegiatan = AktivitasTidur(tanggal, isi, nilai)
    elif jenis == "makan":
        kegiatan = CatatanMakan(tanggal, isi, nilai)
    elif jenis == "air":
        kegiatan = CatatanAir(tanggal, isi, nilai)
    elif jenis == "olahraga":
        kegiatan = AktivitasOlahraga(tanggal, isi, nilai)
    else:
        raise ValueError("Jenis aktivitas tidak tersedia.")
    kegiatan.hitungNilai() 
    return kegiatan

class EvaluasiPolaHidup:
    def __init__(self, data):
        self.data = data

    def ringkasan(self):
        total = {}
        for kegiatan in self.data:
            jenis = kegiatan.jenis
            total[jenis] = total.get(jenis, 0) + kegiatan.hitungNilai()

        satuan = {"tidur": " jam", "makan": " kali", "air": "%", "olahraga": " menit"}
        hasil = {}
        for jenis in satuan:
            if jenis in total:
                hasil[jenis] = f"{round(total[jenis], 2):g}".replace(".", ",") + satuan[jenis]
            else:
                hasil[jenis] = "Belum ada"
        return hasil

class KoneksiDatabase:
    def __init__(self, lokasi=DATABASE):
        self.db = sqlite3.connect(lokasi)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")

    def init_db(self):
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS mahasiswa (
                nim TEXT PRIMARY KEY, nama TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS aktivitas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nim TEXT NOT NULL REFERENCES mahasiswa(nim),
                tanggal TEXT NOT NULL, jenis TEXT NOT NULL,
                jam_tidur TEXT, jam_bangun TEXT, makanan TEXT, jam_makan TEXT,
                jumlah_ml REAL, target_ml REAL, olahraga TEXT, durasi_menit REAL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS satu_total_air
            ON aktivitas(nim, tanggal) WHERE jenis = 'air';
        """)

    def bukaProfil(self, orang):
        nim = orang.getNim()
        baris = self.db.execute("SELECT nama FROM mahasiswa WHERE nim = ?", (nim,)).fetchone()
        if baris is None:
            self.db.execute("INSERT INTO mahasiswa (nim, nama) VALUES (?, ?)", (nim, orang.nama))
            self.db.commit()
        elif baris["nama"].casefold() != orang.nama.casefold():
            raise ValueError("Nama tidak sesuai dengan NIM yang sudah tersimpan.")

KOLOM = {"tidur": ("jam_tidur", "jam_bangun"), "makan": ("makanan", "jam_makan"),
         "air": ("jumlah_ml", "target_ml"), "olahraga": ("olahraga", "durasi_menit")}

class RiwayatAktivitas:
    def __init__(self, db, nim):
        self.db = db
        self.nim = nim

    def objek(self, baris):
        jenis = baris["jenis"]
        a, b = KOLOM[jenis]
        kegiatan = buat_aktivitas(jenis, baris["tanggal"], baris[a], baris[b])
        kegiatan.id = baris["id"]
        return kegiatan

    def lihat(self, tanggal=None):
        sql = "SELECT * FROM aktivitas WHERE nim = ?"
        parameter = [self.nim]
        if tanggal:
            sql += " AND tanggal = ?"
            parameter.append(tanggal)
        sql += " ORDER BY tanggal DESC, id DESC"
        data = []
        for baris in self.db.execute(sql, parameter).fetchall():
            data.append(self.objek(baris))
        return data

    def cari(self, nomor):
        baris = self.db.execute("SELECT * FROM aktivitas WHERE id = ? AND nim = ?",
                                (nomor, self.nim)).fetchone()
        if baris:
            return self.objek(baris)
        return None

    def simpan(self, kegiatan, nomor=None):
        # Nama kolom hanya berasal dari KOLOM. Nilai pengguna dikirim melalui ?.
        jenis = kegiatan.jenis
        a, b = KOLOM[jenis]
        isi, nilai = kegiatan.isi, kegiatan.nilai
        if jenis == "air":
            isi, nilai = angka(isi), angka(nilai)
            lama = self.db.execute(
                "SELECT id FROM aktivitas WHERE nim = ? AND tanggal = ? AND jenis = 'air'",
                (self.nim, kegiatan.tanggal)).fetchone()
            if lama and nomor is None:
                nomor = lama["id"]
            elif lama and nomor != lama["id"]:
                raise ValueError("Tanggal tujuan sudah punya catatan air. Ubah catatan itu saja.")
        elif jenis == "olahraga":
            nilai = angka(nilai)

        if nomor is None:
            self.db.execute(f"INSERT INTO aktivitas (nim, tanggal, jenis, {a}, {b}) VALUES (?, ?, ?, ?, ?)",
                            (self.nim, kegiatan.tanggal, jenis, isi, nilai))
        else:
            self.db.execute(f"UPDATE aktivitas SET tanggal = ?, {a} = ?, {b} = ? WHERE id = ? AND nim = ? AND jenis = ?",
                            (kegiatan.tanggal, isi, nilai, nomor, self.nim, jenis))
        self.db.commit()

    def hapus(self, nomor):
        self.db.execute("DELETE FROM aktivitas WHERE id = ? AND nim = ?", (nomor, self.nim))
        self.db.commit()

if __name__ == "__main__":
    koneksi = KoneksiDatabase()
    koneksi.init_db()
    koneksi.db.close()
    print("Database siap digunakan.")