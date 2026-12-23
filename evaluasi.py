"""Ringkasan performa model pada seluruh data uji KDDTest+."""
from sklearn.metrics import confusion_matrix
from model import fitur

NAMA = ("duration protocol_type service flag src_bytes dst_bytes land wrong_fragment urgent hot "
    "num_failed_logins logged_in num_compromised root_shell su_attempted num_root num_file_creations "
    "num_shells num_access_files num_outbound_cmds is_host_login is_guest_login count srv_count "
    "serror_rate srv_serror_rate rerror_rate srv_rerror_rate same_srv_rate diff_srv_rate "
    "srv_diff_host_rate dst_host_count dst_host_srv_count dst_host_same_srv_rate "
    "dst_host_diff_srv_rate dst_host_same_src_port_rate dst_host_srv_diff_host_rate "
    "dst_host_serror_rate dst_host_srv_serror_rate dst_host_rerror_rate dst_host_srv_rerror_rate").split()

KATEGORI = {
    "DoS (membanjiri layanan)": "apache2 back land mailbomb neptune pod processtable smurf teardrop udpstorm worm",
    "Probe (pengintaian)": "ipsweep mscan nmap portsweep saint satan",
    "R2L (akses dari luar)": "ftp_write guess_passwd imap multihop named phf sendmail snmpgetattack snmpguess spy warezclient warezmaster xlock xsnoop",
    "U2R (naik hak akses)": "buffer_overflow httptunnel loadmodule perl ps rootkit sqlattack xterm",
}


def ringkasan(model, kolom, df):
    pred = model.predict(fitur(df, kolom))
    asli = df[41] != "normal"
    tn, fp, fn, tp = (int(v) for v in confusion_matrix(asli, pred).ravel())
    jenis = []
    for nama, isi in KATEGORI.items():
        m = df[41].isin(isi.split())
        jenis.append({"nama": nama, "total": int(m.sum()), "kena": int(pred[m].sum())})
    # Gabungkan kembali kolom hasil one-hot ke fitur asalnya
    bobot = {}
    for k, v in zip(kolom, model.feature_importances_):
        i = int(k.split("_")[0])
        bobot[NAMA[i]] = bobot.get(NAMA[i], 0) + float(v)
    return {"tn": tn, "fp": fp, "fn": fn, "tp": tp, "jenis": jenis,
            "fitur": sorted(bobot.items(), key=lambda x: -x[1])[:8]}
