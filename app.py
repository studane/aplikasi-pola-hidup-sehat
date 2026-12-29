import secrets
from datetime import date
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from pola_hidup import (DATABASE, Mahasiswa, KoneksiDatabase, RiwayatAktivitas,
                        EvaluasiPolaHidup, buat_aktivitas, cek_tanggal)