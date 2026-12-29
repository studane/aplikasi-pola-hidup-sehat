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

@app.before_request
def cek_form():
    if "token" not in session:
        session["token"] = secrets.token_hex(16)
    if request.method == "POST" and request.form.get("token") != session["token"]:
        abort(400, "Formulir kedaluwarsa. Muat ulang halaman.")

def riwayat():
    if "nim" not in session:
        abort(403, "Buka profil dahulu.")
    return RiwayatAktivitas(get_db().db, session["nim"])

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        try:
            orang = Mahasiswa(request.form["nim"], request.form["nama"])
            get_db().bukaProfil(orang)
            session.clear()
            session["nim"] = orang.getNim()
            session["nama"] = orang.nama
            return redirect(url_for("index"))
        except ValueError as error:
            flash(str(error))

    if "nim" not in session:
        return render_template("index.html")

    try:
        tanggal = cek_tanggal(request.args.get("tanggal", date.today().isoformat()))
    except ValueError as error:
        flash(str(error))
        return redirect(url_for("index"))

    semua = request.args.get("semua") == "1"
    hari_ini = riwayat().lihat(tanggal)
    hasil = EvaluasiPolaHidup(hari_ini).ringkasan()
    data = riwayat().lihat() if semua else hari_ini
    return render_template("index.html", tanggal=tanggal, semua=semua, hasil=hasil,
                           data=data, pilihan=FORM)

@app.route("/tambah/<jenis>", methods=["GET", "POST"])
def tambah(jenis):
    if jenis not in FORM:
        abort(404)
    return formulir(jenis, None)

@app.route("/ubah/<int:nomor>", methods=["GET", "POST"])
def ubah(nomor):
    lama = riwayat().cari(nomor)
    if lama is None:
        abort(404)
    return formulir(lama.jenis, lama)

def formulir(jenis, lama):
    daftar = riwayat()
    tanggal = lama.tanggal if lama else request.args.get("tanggal", date.today().isoformat())
    if request.method == "POST":
        try:
            f = request.form
            baru = buat_aktivitas(jenis, f["tanggal"], f["isi"], f["nilai"])
            daftar.simpan(baru, lama.id if lama else None)
            flash("Catatan berhasil disimpan.")
            return redirect(url_for("index", tanggal=baru.tanggal))
        except ValueError as error:
            flash(str(error))
    return render_template("form.html", jenis=jenis, kolom=FORM[jenis],
                           tanggal=tanggal, lama=lama)

@app.route("/hapus/<int:nomor>", methods=["POST"])
def hapus(nomor):
    daftar = riwayat()
    lama = daftar.cari(nomor)
    if lama is None:
        abort(404)
    daftar.hapus(nomor)
    flash("Catatan berhasil dihapus.")
    return redirect(url_for("index", tanggal=lama.tanggal))

@app.route("/keluar", methods=["POST"])
def keluar():
    session.clear()
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run()