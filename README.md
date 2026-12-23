# RondaNet Aplikasi web berbasis Flask untuk mendeteksi dan mengklasifikasikan pola koneksi jaringan yang mencurigakan menggunakan pendekatan Hybrid Machine Learning (Random Forest + kNN Anomaly Detection) dengan dataset NSL-KDD.

## Jalankan
    pip install -r requirements.txt
    python app.py
Buka http://127.0.0.1:10000. Saat pertama kali, model dilatih dan dataset diunduh (butuh internet).

## Batasan
Eksperimen pada dataset lama NSL-KDD, bukan alat deteksi real-time. Akurasi KDDTest+ sekitar 89% (Random Forest saja sekitar 77%). Metode dipilih setelah membandingkan beberapa varian pada data uji ini, jadi angkanya bisa sedikit optimistis.

## API
Isi `API_KEY` di `.env` (buat dengan `python -c "import secrets; print(secrets.token_hex(24))"`).

    POST /api/v1/periksa
    Header: X-API-Key: <kunci>
    Body:   {"baris": "<satu atau beberapa baris CSV NSL-KDD>"}
