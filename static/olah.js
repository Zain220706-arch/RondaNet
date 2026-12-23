let csvBersih = "";

function isiTabel(id, kepala, baris) {
  const tabel = $(id);
  tabel.replaceChildren();
  [kepala, ...baris].forEach((r) => {
    const tr = tabel.insertRow();
    r.forEach((v) => (tr.insertCell().textContent = v ?? "-"));
  });
}

$("data-mentah").onchange = () => {
  $("unduh-bersih").disabled = true;
  $("hasil-olah").hidden = true;
};

$("proses").onclick = async () => {
  const berkas = $("data-mentah").files[0];
  if (!berkas) return ($("status-olah").textContent = "Pilih berkas CSV dulu.");
  const form = new FormData();
  form.append("berkas", berkas);
  document.querySelectorAll("[name=opsi]:checked").forEach((c) => form.append("opsi", c.value));
  $("status-olah").textContent = "Memproses…";
  try {
    const res = await fetch("/api/olah", { method: "POST", body: form });
    if (res.status === 413) throw new Error("Berkas melebihi 5 MB.");
    const h = await res.json();
    if (!res.ok) throw new Error(h.error);
    csvBersih = h.csv;
    isiTabel("t-ringkas", ["", "Baris", "Kolom", "Nilai kosong"], [
      ["Sebelum", h.sebelum.baris, h.sebelum.kolom, h.sebelum.kosong],
      ["Sesudah", h.sesudah.baris, h.sesudah.kolom, h.sesudah.kosong],
    ]);
    isiTabel("t-pratinjau", h.pratinjau.columns, h.pratinjau.data);
    isiTabel("t-statistik", ["Kolom", "Rata-rata", "Median", "Std", "Min", "Maks"], h.statistik);
    isiTabel("t-korelasi", ["", ...h.korelasi.columns], h.korelasi.data.map((r, i) => [h.korelasi.index[i], ...r]));
    isiTabel("t-catatan", ["Perbaikan", "Jumlah"], h.catatan.length ? h.catatan : [["Tidak ada yang perlu diperbaiki", 0]]);
    const kosong = h.sebelum.kosong;
    $("lingkaran").replaceChildren(
      donat("Kelengkapan data asli", ["Terisi", "Kosong"], [h.sel - kosong, kosong]),
      ...h.lingkaran.map((g) => donat(g.judul, g.label, g.nilai)));
    $("distribusi").replaceChildren(...h.grafik.map(tegak));
    [...$("t-korelasi").rows].slice(1).forEach((tr) => [...tr.cells].slice(1).forEach((sel) => {
      const r = Number(sel.textContent);
      if (!Number.isNaN(r)) sel.style.background = `rgba(${r > 0 ? "61,220,151" : "255,138,61"},${Math.abs(r) * 0.6})`;
    }));
    $("hasil-olah").hidden = false;
    $("unduh-bersih").disabled = false;
    $("status-olah").textContent = `Selesai. ${h.sesudah.dibuang} baris dibuang (duplikat di data asli: ${h.sebelum.duplikat}).`;
  } catch (e) {
    $("status-olah").textContent = e.message || "Gagal memproses data.";
  }
};

$("unduh-bersih").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csvBersih], { type: "text/csv" }));
  a.download = "data_bersih.csv";
  a.click();
  URL.revokeObjectURL(a.href);
};

function buat(tag, kelas, teks = "") {
  const el = document.createElement(tag);
  el.className = kelas;
  el.textContent = teks;
  return el;
}

function donat(judul, label, nilai) {
  const warna = ["#3ddc97", "#ff8a3d", "#f2d45c", "#8fb8ff", "#d68cf0", "#7a8f86"];
  const total = nilai.reduce((a, b) => a + b, 0) || 1;
  let jalan = 0;
  const irisan = nilai.map((n, i) => `${warna[i]} ${(jalan / total) * 100}% ${((jalan += n) / total) * 100}%`);
  const kotak = buat("figure", "donat");
  const bulat = buat("div", "bulat");
  bulat.style.background = `conic-gradient(${irisan.join(",")})`;
  const daftar = buat("ul", "");
  label.forEach((l, i) => {
    const li = buat("li", "", `${l}: ${((nilai[i] / total) * 100).toFixed(1)}% (${nilai[i]})`);
    li.style.borderColor = warna[i];
    daftar.append(li);
  });
  kotak.append(buat("figcaption", "", judul), bulat, daftar);
  return kotak;
}

function tegak(g) {
  const kotak = buat("figure", "tegak");
  const area = buat("div", "tiang");
  const maks = Math.max(...g.nilai) || 1;
  g.nilai.forEach((n, i) => {
    const kolom = buat("div", "");
    const isi = buat("i", "");
    isi.style.height = `${(n / maks) * 120}px`;
    kolom.append(buat("b", "", n), isi, buat("span", "", g.label[i]));
    area.append(kolom);
  });
  kotak.append(buat("figcaption", "", g.judul), area);
  return kotak;
}
