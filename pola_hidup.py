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