import secrets
from datetime import date
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from pola_hidup import (DATABASE, Mahasiswa, KoneksiDatabase, RiwayatAktivitas,
                        EvaluasiPolaHidup, buat_aktivitas, cek_tanggal)

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config["DATABASE"] = DATABASE

FORM = {
    "tidur": ("Tidur", "Jam tidur", "time", "Jam bangun", "time"),
    "makan": ("Makan", "Makanan", "text", "Jam makan", "time"),
    "air": ("Air putih", "Total pada tanggal ini (mL)", "number", "Target pribadi (mL)", "number"),
    "olahraga": ("Olahraga", "Jenis olahraga", "text", "Durasi (menit)", "number")
}

def get_db():
    if "koneksi" not in g:
        g.koneksi = KoneksiDatabase(app.config["DATABASE"])
        g.koneksi.init_db()
    return g.koneksi

@app.teardown_appcontext
def close_db(error):
    if "koneksi" in g:
        g.koneksi.db.close()