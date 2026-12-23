const persen = (a, b) => (b ? (a / b) * 100 : 0).toFixed(1) + "%";

function batang(label, nilai, maks, teks) {
  const el = document.createElement("div");
  el.className = "batang lebar";
  el.innerHTML = "<b></b><span><i></i></span><em></em>";
  el.querySelector("b").textContent = label;
  el.querySelector("i").style.width = persen(nilai, maks);
  el.querySelector("em").textContent = teks;
  return el;
}

async function muatPerforma() {
  try {
    const res = await fetch("/api/model");
    if (!res.ok) throw new Error();
    const m = await res.json();
    const total = m.tn + m.fp + m.fn + m.tp;
    $("skor").textContent = `Akurasi ${persen(m.tp + m.tn, total)}, presisi ${persen(m.tp, m.tp + m.fp)}, recall ${persen(m.tp, m.tp + m.fn)} pada ${total} data uji (ambang 50%).`;
    $("matriks").replaceChildren(...[
      ["Serangan tertangkap", m.tp], ["Serangan lolos", m.fn],
      ["Alarm palsu", m.fp], ["Normal dikenali", m.tn],
    ].map(([label, n]) => {
      const d = document.createElement("div");
      d.innerHTML = "<strong></strong>";
      d.querySelector("strong").textContent = n;
      d.append(label);
      return d;
    }));
    $("jenis-serangan").replaceChildren(...m.jenis.map((j) =>
      batang(j.nama, j.kena, j.total, `${j.kena} dari ${j.total}`)));
    $("penting").replaceChildren(...m.fitur.map(([n, v]) =>
      batang(n, v, m.fitur[0][1], (v * 100).toFixed(1) + "%")));
  } catch {
    $("skor").textContent = "Performa gagal dimuat. Muat ulang halaman.";
  }
}

document.querySelectorAll("nav button").forEach((tombol) => {
  tombol.onclick = () => {
    document.querySelectorAll("nav button").forEach((t) => {
      t.setAttribute("aria-pressed", t === tombol);
      $(t.dataset.tab).hidden = t !== tombol;
    });
    if (tombol.dataset.tab === "performa") muatPerforma();
    else if (data.length) gambar();
  };
});

$("unduh").onclick = () => {
  const batas = $("ambang").value / 100;
  const baris = data.map((d, i) => [i + 1, d.protokol, d.layanan, d.flag, d.skor, d.skor >= batas ? "dicurigai" : "normal"]);
  const csv = [["baris", "protokol", "layanan", "flag", "skor", "hasil"], ...baris]
    .map((r) => r.map((v) => `"${String(v).replace(/^[=+\-@]/, "'$&").replace(/"/g, '""')}"`).join(",")).join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  a.download = "laporan_rondanet.csv";
  a.click();
  URL.revokeObjectURL(a.href);
};
