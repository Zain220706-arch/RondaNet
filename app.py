from functools import lru_cache
import pandas as pd
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from api import api
from olah import olah
from evaluasi import NAMA, ringkasan
from model import URL, fitur, muat_model

load_dotenv()
app = Flask(__name__)
app.register_blueprint(api)
app.register_blueprint(olah)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # batas unggah 5 MB
model, kolom = muat_model()


@lru_cache
def data_contoh():
    return pd.read_csv(URL + "KDDTest%2B.txt", header=None)


def analisis(df):
    if df.shape[1] < 41:
        raise ValueError("CSV harus berformat NSL-KDD: minimal 41 kolom, tanpa header.")
    X = fitur(df, kolom)
    skor = model.predict_proba(X)[:, 1]
    alasan = model.alasan(X, NAMA)
    label = df[41] if df.shape[1] > 41 else [None] * len(df)
    return [
        {"protokol": str(p), "layanan": str(s), "flag": str(f),
         "skor": round(float(k), 3),
         "asli": None if a is None else str(a), "alasan": r}
        for p, s, f, k, a, r in zip(df[1], df[2], df[3], skor, label, alasan)
    ]


app.config["ANALISIS"] = analisis


@app.get("/")
def beranda():
    return render_template("index.html")


@lru_cache
def performa():
    return ringkasan(model, kolom, data_contoh())


@app.get("/api/model")
def info_model():
    return jsonify(performa())


@app.post("/api/contoh")
def contoh():
    return jsonify(analisis(data_contoh().sample(1000).reset_index(drop=True)))


@app.post("/api/unggah")
def unggah():
    berkas = request.files.get("berkas")
    if not berkas or not berkas.filename.lower().endswith((".csv", ".txt")):
        return jsonify(error="Pilih berkas .csv atau .txt."), 400
    try:
        return jsonify(analisis(pd.read_csv(berkas, header=None, nrows=5000)))
    except Exception:
        return jsonify(error="Berkas tidak terbaca. Pakai format NSL-KDD tanpa header."), 400


if __name__ == "__main__":
    app.run()
