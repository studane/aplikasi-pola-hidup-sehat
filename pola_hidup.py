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