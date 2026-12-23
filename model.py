"""Model hibrida: Random Forest (serangan yang dikenal) + kNN anomali (pola asing)."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import MinMaxScaler

URL = "https://raw.githubusercontent.com/defcom17/NSL_KDD/master/"
FILE_MODEL = Path(__file__).with_name("model_v2.joblib")


def fitur(df, kolom=None):
    X = pd.get_dummies(df.iloc[:, :41], columns=[1, 2, 3])
    X.columns = X.columns.astype(str)
    return X if kolom is None else X.reindex(columns=kolom, fill_value=0)


class Hibrida:
    def fit(self, X, serangan):
        self.rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1).fit(X, serangan)
        self.feature_importances_ = self.rf.feature_importances_
        self.skala = MinMaxScaler().fit(self._log(X))
        normal = self._siap(X)[~np.asarray(serangan)]
        latih, validasi = train_test_split(normal, test_size=0.2, random_state=42)
        self.knn = NearestNeighbors(n_neighbors=5, n_jobs=-1).fit(latih[::3])
        # Batas anomali ditentukan dari data latih normal, bukan dari data uji
        self.batas = np.percentile(self._jarak(validasi), 98)
        z = self._siap(X)[~np.asarray(serangan)]
        self.rata, self.sebar = z.mean(axis=0), z.std(axis=0) + 0.05
        return self

    def alasan(self, X, nama):
        """Tiga ukuran yang paling berbeda dari lalu lintas normal."""
        selisih = (self._siap(X) - self.rata) / self.sebar
        angka = [i for i, k in enumerate(X.columns) if "_" not in k]  # tanpa kolom one-hot
        hasil = []
        for baris in selisih[:, angka]:
            urut = np.argsort(-np.abs(baris))[:3]
            hasil.append([f"{nama[int(X.columns[angka[i]])]} {'jauh di atas' if baris[i] > 0 else 'jauh di bawah'} normal"
                          for i in urut if abs(baris[i]) > 2])
        return hasil

    def _log(self, X):
        X = X.astype(float)
        for k in ["0", "4", "5"]:  # durasi dan jumlah byte sangat timpang
            X[k] = np.log1p(X[k])
        return X

    def _siap(self, X):
        return np.clip(self.skala.transform(self._log(X)), -1, 3)

    def _jarak(self, Z):
        return self.knn.kneighbors(Z)[0].mean(axis=1)

    def predict_proba(self, X):
        # Skor anomali diskalakan agar tepat di batas bernilai 0.5
        anomali = np.clip(0.5 * self._jarak(self._siap(X)) / self.batas, 0, 1)
        skor = np.maximum(self.rf.predict_proba(X)[:, 1], anomali)
        return np.column_stack([1 - skor, skor])

    def predict(self, X):
        return self.predict_proba(X)[:, 1] > 0.5


def muat_model():
    if FILE_MODEL.exists():
        return joblib.load(FILE_MODEL)
    df = pd.read_csv(URL + "KDDTrain%2B.txt", header=None)
    X = fitur(df)
    paket = (Hibrida().fit(X, (df[41] != "normal").to_numpy()), list(X.columns))
    joblib.dump(paket, FILE_MODEL)
    return paket
