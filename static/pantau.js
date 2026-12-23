let putaran = null;

function berhenti() {
  clearInterval(putaran);
  putaran = null;
  $("pantau").textContent = "Mulai pemantauan";
}

$("pantau").onclick = () => {
  if (putaran) return berhenti();
  let i = 0;
  $("log").replaceChildren();
  $("pantau").textContent = "Hentikan pemantauan";
  putaran = setInterval(() => {
    if (i >= data.length) return berhenti();
    const d = data[i++];
    const curiga = d.skor >= $("ambang").value / 100;
    const li = document.createElement("li");
    if (curiga) li.className = "curiga";
    li.textContent = `Koneksi ${i}: ${d.protokol}/${d.layanan}, skor ${Math.round(d.skor * 100)}%, ${curiga ? "PERINGATAN" : "aman"}`;
    $("log").prepend(li);
    if ($("log").children.length > 8) $("log").lastChild.remove();
  }, 600);
};
