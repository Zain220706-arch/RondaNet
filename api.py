"""REST API untuk aplikasi lain. Wajib menyertakan header X-API-Key."""
import hmac
import io
import os
import pandas as pd
from flask import Blueprint, current_app, jsonify, request

api = Blueprint("api", __name__, url_prefix="/api/v1")


@api.post("/periksa")
def periksa():
    kunci = os.getenv("API_KEY", "")
    if len(kunci) < 16 or kunci.startswith("ganti"):
        return jsonify(error="API_KEY di .env belum diisi (minimal 16 karakter)."), 503
    if not hmac.compare_digest(request.headers.get("X-API-Key", "").encode(), kunci.encode()):
        return jsonify(error="API key salah."), 401
    try:
        baris = (request.get_json(silent=True) or {})["baris"]
        df = pd.read_csv(io.StringIO(baris), header=None, nrows=100)
        return jsonify(current_app.config["ANALISIS"](df))
    except Exception:
        return jsonify(error='Kirim JSON {"baris": "<baris CSV format NSL-KDD>"}.'), 400
