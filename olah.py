"""Pembersihan data dan EDA untuk CSV apa saja (berjudul kolom)."""
import json
import re
from collections import Counter
import numpy as np
import pandas as pd
from flask import Blueprint, jsonify, request

olah = Blueprint("olah", __name__)


KOSONG = {"", "-", "?", "na", "n/a", "nan", "null", "none", "kosong"}


def ke_angka(teks, indo):
    t = re.sub(r"(?i)^rp\.?|[\s%]", "", teks)
    if not (re.search(r"\d", t) and re.fullmatch(r"-?[\dOol.,]+", t)):
        return np.nan
    t = t.replace("O", "0").replace("o", "0").replace("l", "1")
    if indo and re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t):
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(,\d{3}){2,}(\.\d+)?", t):
        t = t.replace(",", "")
    else:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return np.nan


def bersihkan(df, opsi):
    awal, catatan = len(df), Counter()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    for c in df.columns:
        asli = df[c]
        teks = asli.str.strip().str.replace(r"\s+", " ", regex=True)
        catatan["Spasi berlebih dirapikan"] += int((asli.notna() & (asli != teks)).sum())
        hilang = teks.str.lower().isin(KOSONG)
        catatan["Penanda kosong (-, ?, N/A) dikenali"] += int((hilang & (teks != "")).sum())
        teks = teks.mask(hilang)
        isi = teks.dropna()
        indo = isi.str.contains(r"(?i)^rp|\d\.\d{3}\.\d{3}|^\d{1,3}\.000$").any()
        angka = teks.map(lambda v: ke_angka(v, indo), na_action="ignore").astype(float)
        berkode = isi.str.match(r"0\d").any()  # nomor HP atau kode: jangan diubah
        if len(isi) and not berkode and angka.notna().sum() >= 0.6 * len(isi):
            biasa = pd.to_numeric(isi, errors="coerce")
            catatan["Format angka diperbaiki (Rp, titik, koma, huruf O)"] += int(
                (angka[isi.index].notna() & (biasa != angka[isi.index])).sum())
            catatan["Teks di kolom angka dikosongkan"] += int(angka[isi.index].isna().sum())
            if "negatif" in opsi:
                catatan["Angka negatif dikosongkan"] += int((angka < 0).sum())
                angka = angka.mask(angka < 0)
            df[c] = angka
        else:
            if "huruf" in opsi and not berkode and isi.str.lower().nunique() <= 30:
                baru = teks.str.title()
                catatan["Huruf besar/kecil diseragamkan"] += int((teks.notna() & (teks != baru)).sum())
                teks = baru
            df[c] = teks
    df = df.dropna(how="all").dropna(axis=1, how="all")
    if "duplikat" in opsi:
        n = len(df)
        df = df.drop_duplicates()
        catatan["Baris duplikat dihapus"] += n - len(df)
    if "isi" in opsi:
        for c in df.columns:
            n = int(df[c].isna().sum())
            if n:
                nilai = df[c].median() if pd.api.types.is_numeric_dtype(df[c]) else df[c].mode()[0]
                df[c] = df[c].fillna(nilai)
                catatan["Nilai kosong diisi"] += n
    if "outlier" in opsi:
        angka = df.select_dtypes("number")
        q1, q3 = angka.quantile(0.25), angka.quantile(0.75)
        iqr = q3 - q1
        n = len(df)
        df = df[~((angka < q1 - 1.5 * iqr) | (angka > q3 + 1.5 * iqr)).any(axis=1)]
        catatan["Baris outlier dibuang"] += n - len(df)
    return df, awal - len(df), [[k, v] for k, v in catatan.items() if v]


def eda(df):
    angka = df.select_dtypes("number").replace([np.inf, -np.inf], np.nan)
    statistik = [[c, *[None if pd.isna(v) else round(float(v), 2)
                       for v in (s.mean(), s.median(), s.std(), s.min(), s.max())]]
                 for c, s in angka.items()]
    grafik = []
    for c in angka.columns[:6]:
        isi = angka[c].dropna()
        if len(isi):
            jumlah, tepi = np.histogram(isi, bins=10)
            grafik.append({"judul": c, "label": [f"{v:.4g}" for v in tepi[:-1]], "nilai": jumlah.tolist()})
    lingkaran = []
    for c in df.columns.difference(angka.columns):
        hitung = df[c].value_counts()
        if not 0 < len(hitung) < max(len(df), 2) or len(lingkaran) == 4:
            continue  # lewati kolom yang isinya unik semua (misalnya nama)
        label, nilai = [str(v) for v in hitung.index[:5]], hitung.tolist()[:5]
        if len(hitung) > 5:
            label.append("Lainnya")
            nilai.append(int(hitung.iloc[5:].sum()))
        lingkaran.append({"judul": c, "label": label, "nilai": nilai})
    korelasi = json.loads(angka.iloc[:, :8].corr().round(2).to_json(orient="split"))
    return {"statistik": statistik, "grafik": grafik, "lingkaran": lingkaran, "korelasi": korelasi}


def aman(v):  # cegah rumus berbahaya saat CSV dibuka di Excel
    return "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v


@olah.post("/api/olah")
def proses():
    berkas = request.files.get("berkas")
    try:
        df = pd.read_csv(berkas, sep=None, engine="python", dtype=str, keep_default_na=False)
        sebelum = {"baris": len(df), "kolom": df.shape[1], "kosong": int(df.apply(lambda s: s.str.strip().str.lower().isin(KOSONG)).sum().sum()),
                   "duplikat": int(df.duplicated().sum())}
        kelengkapan = sebelum["baris"] * sebelum["kolom"]
        df, dibuang, catatan = bersihkan(df, request.form.getlist("opsi"))
        return jsonify(
            catatan=catatan,
            sel=kelengkapan,
            sebelum=sebelum,
            sesudah={"baris": len(df), "kolom": df.shape[1], "kosong": int(df.isna().sum().sum()), "dibuang": dibuang},
            pratinjau=json.loads(df.head(8).to_json(orient="split", date_format="iso")),
            csv=df.map(aman).to_csv(index=False),
            **eda(df),
        )
    except Exception:
        return jsonify(error="CSV tidak terbaca. Pastikan baris pertama berisi nama kolom."), 400
