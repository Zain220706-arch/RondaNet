const $ = (id) => document.getElementById(id);
let data = [];
let rentang = 0;
let lama = 0;

async function kirim(url, body) {
  $("status").textContent = "Menganalisis…";
  $("contoh").disabled = true;
  const mulai = performance.now();
  try {
    const res = await fetch(url, { method: "POST", body });
    if (res.status === 413) throw new Error("Berkas melebihi 5 MB.");
    const json = await res.json();
    if (!res.ok) throw new Error(json.error);
    data = json;
    lama = performance.now() - mulai;
    $("hasil").hidden = false;
    $("status").textContent = `${data.length} koneksi dianalisis.`;
    gambar();
  } catch (e) {
    $("status").textContent = e.message || "Analisis gagal. Coba lagi.";
  } finally {
    $("contoh").disabled = false;
  }
}

function gambar() {
  const batas = $("ambang").value / 100;
  const curiga = data.filter((d) => d.skor >= batas).length;
  $("nilai").textContent = `${$("ambang").value}%`;
  $("total").textContent = data.length;
  $("curiga").textContent = curiga;
  $("ringkas").textContent = `${Math.round((curiga / data.length) * 100)}% koneksi pada data ini terlihat seperti serangan.`;

  $("protokol").replaceChildren(...["tcp", "udp", "icmp"].map((p) => {
    const semua = data.filter((d) => d.protokol === p);
    const kena = semua.filter((d) => d.skor >= batas).length;
    const baris = document.createElement("div");
    baris.className = "batang";
    baris.innerHTML = "<b></b><span><i></i></span><em></em>";
    baris.querySelector("b").textContent = p.toUpperCase();
    baris.querySelector("i").style.width = `${semua.length ? (kena / semua.length) * 100 : 0}%`;
    baris.querySelector("em").textContent = `${kena} dari ${semua.length}`;
    return baris;
  }));

  $("persen").textContent = `${(((data.length - curiga) / data.length) * 100).toFixed(1)}%`;
  $("waktu").textContent = `${Math.round(lama)} ms`;
  grafik(batas);

  const terbaru = data.map((d, i) => ({ ...d, baris: i + 1 })).slice(-5).reverse();
  $("terbaru").replaceChildren(...terbaru.map((d) => {
    const tr = document.createElement("tr");
    const kena = d.skor >= batas;
    if (kena) tr.className = "curiga";
    [d.baris, d.protokol, d.layanan, kena ? "Mencurigakan" : "Normal", kena ? "Tinggi" : "Rendah"]
      .forEach((v) => (tr.insertCell().textContent = v));
    return tr;
  }));
  const d = terbaru[0], kenaBaru = d.skor >= batas;
  $("prediksi").textContent = `Koneksi ${d.baris}: ${kenaBaru ? "mencurigakan" : "normal"}, skor kecurigaan ${Math.round(d.skor * 100)}%`;
  $("yakin").style.width = `${d.skor * 100}%`;
  $("yakin").style.background = kenaBaru ? "var(--bahaya)" : "var(--aman)";

  // Evaluasi, hanya bila berkas punya label asli
  const berlabel = data.filter((d) => d.asli !== null);
  const serangan = berlabel.filter((d) => d.asli !== "normal");
  const kena = serangan.filter((d) => d.skor >= batas).length;
  const alarmPalsu = berlabel.filter((d) => d.asli === "normal" && d.skor >= batas).length;
  $("evaluasi").textContent = berlabel.length
    ? `Dari ${serangan.length} serangan asli, ${kena} terdeteksi. Alarm palsu: ${alarmPalsu}.`
    : "";

  const teratas = data.map((d, i) => ({ ...d, baris: i + 1 }))
    .filter((d) => !$("jenis").value || d.protokol === $("jenis").value)
    .filter((d) => d.layanan.includes($("cari").value.trim().toLowerCase()))
    .sort((a, b) => b.skor - a.skor).slice(0, 15);
  $("tabel").replaceChildren(...teratas.map((d) => {
    const tr = document.createElement("tr");
    if (d.skor >= batas) tr.className = "curiga";
    [d.baris, d.protokol, d.layanan, d.flag, `${Math.round(d.skor * 100)}%`, d.asli ?? "-"]
      .forEach((v) => (tr.insertCell().textContent = v));
    const tombol = document.createElement("button");
    tombol.className = "nomor";
    tombol.textContent = d.baris;
    tombol.onclick = () => {
      $("alasan").textContent = `Baris ${d.baris}: ` + (d.alasan.length
        ? d.alasan.join("; ") + "."
        : "tidak ada ukuran angka yang menyimpang jauh dari normal.");
    };
    tr.cells[0].replaceChildren(tombol);
    return tr;
  }));
}

$("contoh").onclick = () => kirim("/api/contoh");
$("berkas").onchange = (e) => {
  if (!e.target.files[0]) return;
  const form = new FormData();
  form.append("berkas", e.target.files[0]);
  kirim("/api/unggah", form);
  e.target.value = "";
};
$("jenis").onchange = $("cari").oninput = gambar;

function grafik(batas) {
  const isi = rentang ? data.slice(-rentang) : data;
  const ukuran = Math.max(1, Math.ceil(isi.length / 25));
  const kel = [];
  for (let i = 0; i < isi.length; i += ukuran) {
    const g = isi.slice(i, i + ukuran);
    const s = g.filter((d) => d.skor >= batas).length / g.length;
    kel.push([1 - s, s]);
  }
  const garis = (k) => kel.map((v, i) => `${(i / Math.max(1, kel.length - 1)) * 600},${195 - v[k] * 185}`).join(" L");
  $("grafik").innerHTML = ["--aman", "--bahaya"].map((w, k) =>
    `<path d="M0,200 L${garis(k)} L600,200Z" fill="var(${w})" fill-opacity=".2"/><path d="M${garis(k)}" fill="none" stroke="var(${w})" stroke-width="2"/>`).join("");
  $("akhir").textContent = `${isi.length} koneksi (persentase per kelompok)`;
}

document.querySelectorAll("#rentang button").forEach((b) => (b.onclick = () => {
  rentang = Number(b.dataset.n);
  document.querySelectorAll("#rentang button").forEach((x) => x.setAttribute("aria-pressed", x === b));
  if (data.length) gambar();
}));
document.querySelector(".ke-log").onclick = () => document.querySelector("[data-tab=catatan]").click();
$("ambang").oninput = () => ($("nilai").textContent = `${$("ambang").value}%`, data.length && gambar());
kirim("/api/contoh");
