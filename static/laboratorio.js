import { createTube } from "./tubo.js";
import { createChart } from "./grafica.js";

const $ = (id) => document.getElementById(id);
const fmt = (value, digits = 1) =>
  Number(value).toLocaleString("es", { maximumFractionDigits: digits });
const texNumber = (value, digits = 1) => fmt(value, digits).replace(",", "{,}");
const defaults = { temperature: 175, brake: 1.6, start: 0, end: 30, step: 0.2 };
const key = "franck-hertz.lab.v1:" + location.pathname;
const iconPaths = {
  atom: '<ellipse cx="12" cy="12" rx="10" ry="4"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(120 12 12)"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/>',
  orbit:
    '<circle cx="12" cy="12" r="2"/><ellipse cx="12" cy="12" rx="10" ry="5" transform="rotate(-35 12 12)"/><path d="M4 8a9 9 0 0 1 15-2M20 16a9 9 0 0 1-14 3"/>',
  sliders:
    '<path d="M4 6h7m5 0h4M4 12h2m5 0h9M4 18h9m5 0h2"/><circle cx="13.5" cy="6" r="2.5"/><circle cx="8.5" cy="12" r="2.5"/><circle cx="15.5" cy="18" r="2.5"/>',
  pulse: '<path d="M2 13h4l3-8 4 15 3-10 2 3h4"/>',
  notebook:
    '<rect x="6" y="3" width="14" height="18" rx="2"/><path d="M4 7h4m-4 5h4m-4 5h4m3-9h6m-6 4h5"/>',
  book: '<path d="M3 4c4-1 7 0 9 2 2-2 5-3 9-2v14c-4-1-7 0-9 2-2-2-5-3-9-2zm9 2v14"/>',
  history: '<path d="M3 11a9 9 0 1 1 2 7M3 5v6h6m3-4v5l3 2"/>',
  target:
    '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 1v4m11 7h-4M12 23v-4M1 12h4"/>',
  play: '<path d="m7 4 13 8-13 8z"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
  layers: '<path d="m2 8 10-5 10 5-10 5zm1 5 9 5 9-5m-18 5 9 5 9-5"/>',
};
for (const el of document.querySelectorAll("[data-icon]")) {
  el.innerHTML =
    '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">' +
    iconPaths[el.dataset.icon] +
    "</svg>";
}
const fresh = {
  runs: [],
  series: [],
  pairs: [],
  points: [],
  probeVoltage: 12,
  settings: { ...defaults },
  correction: 0,
  active: null,
  compare: null,
  cursors: {},
  indices: {},
  prediction: "",
  conclusion: "",
  estimate: "",
  uncertainty: "",
  page: "inicio",
};
let state = fresh;
try {
  const saved = sessionStorage.getItem(key);
  if (saved) state = { ...fresh, ...JSON.parse(saved) };
} catch {
  /* A restricted browser can still run the lab in memory. */
}
let pending = null,
  lastReply = null,
  ready = false,
  progress = null,
  replayFrame,
  toastTimer,
  waitTimer,
  saveWarning = false;
let inspecting = !!state.active;
let manualReading = null;
const tube = createTube($("tube"));
const chart = createChart($("chart"), selectSample);
const active = () => state.runs.find((r) => r.id === state.active);
const other = () => state.runs.find((r) => r.id === state.compare && r.id !== state.active);
const position = () => state.indices[state.active] ?? 0;
const marks = () => state.cursors[state.active] ?? {};
const averages = (values) => values.reduce((a, b) => a + b, 0) / values.length;
const spread = (values) =>
  Math.sqrt(values.reduce((a, v) => a + (v - averages(values)) ** 2, 0) / (values.length - 1));

function notify(message) {
  clearTimeout(toastTimer);
  $("status").textContent = message;
  $("status").hidden = false;
  toastTimer = setTimeout(() => ($("status").hidden = true), 4600);
}
function save() {
  try {
    sessionStorage.setItem(key, JSON.stringify(state));
  } catch {
    if (!saveWarning) {
      saveWarning = true;
      notify("El almacenamiento de la pestaña está lleno. Descarga las corridas y el cuaderno.");
    }
  }
}
function nextLabel(n) {
  let label = "";
  for (let i = n + 1; i > 0; i = Math.floor((i - 1) / 26))
    label = String.fromCharCode(65 + ((i - 1) % 26)) + label;
  return label;
}
function go(id, moveFocus = true) {
  const target = ["historia", "hipotesis"].includes(id) ? "inicio" : id;
  if (!["inicio", "banco", "cuaderno", "guia"].includes(target)) return;
  document.querySelectorAll(".page").forEach((el) => (el.hidden = el.id !== target));
  for (const b of document.querySelectorAll("header [data-go]")) {
    if (b.dataset.go === target) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  }
  state.page = target;
  save();
  if (target === "cuaderno") renderNotes();
  if (target === "banco") {
    renderBank();
    requestAnimationFrame(() => chart.draw());
  }
  if (moveFocus) {
    const el = id === target ? $("contenido") : $(id);
    if (el !== $("contenido")) el.tabIndex = -1;
    el.focus({ preventScroll: true });
    if (id === target) $("contenido").scrollTo(0, 0);
    else el.scrollIntoView({ block: "start" });
  }
}
document.addEventListener("click", (event) => {
  const b = event.target.closest("[data-go]");
  if (b) go(b.dataset.go);
});
function post(type, fields = {}) {
  window.parent.postMessage(
    { isStreamlitMessage: true, type: "streamlit:" + type, ...fields },
    "*",
  );
}
function busy() {
  $("scan").disabled = !!pending || !ready || progress !== null;
  $("zero").disabled = !!pending || !ready;
  $("probe").disabled = !!pending || !ready || progress !== null;
  $("scan").lastChild.textContent =
    pending?.action === "scan"
      ? " Calculando…"
      : progress !== null
        ? " Adquiriendo…"
        : "Adquirir barrido";
}
function send(action, fields = {}) {
  if (!ready || pending) return;
  const id = Array.from(crypto.getRandomValues(new Uint32Array(4)), (v) =>
    v.toString(16).padStart(8, "0"),
  ).join("");
  pending = { id, action, correction: state.correction, ...fields };
  busy();
  post("setComponentValue", { value: pending, dataType: "json" });
  waitTimer = setTimeout(() => {
    if (pending) {
      pending = null;
      busy();
      notify("El servidor tardó en responder. Puedes repetir la adquisición.");
    }
  }, 30000);
}
window.addEventListener("message", (event) => {
  if (event.source !== window.parent || event.data?.type !== "streamlit:render") return;
  ready = true;
  const reply = event.data.args?.reply;
  if (reply?.id && reply.id === pending?.id && reply.id !== lastReply) {
    lastReply = reply.id;
    pending = null;
    clearTimeout(waitTimer);
    if (reply.error) notify(reply.error);
    else if (reply.run) {
      const run = reply.run;
      run.id = nextLabel(state.runs.length);
      run.date = new Date().toISOString();
      state.runs.push(run);
      if (state.compare === run.id) state.compare = null;
      state.active = run.id;
      state.indices[run.id] = 0;
      inspecting = true;
      fillRunSelectors();
      save();
      animateRun(run);
      notify("Corrida " + run.id + " adquirida.");
    } else if (reply.point) {
      manualReading = reply.point;
      state.points.push(manualReading);
      inspecting = false;
      save();
      updatePlot();
      notify("Lectura puntual guardada en el cuaderno.");
    } else if (reply.series) {
      state.series.push({ ...reply.series, date: new Date().toISOString() });
      renderCal();
      renderNotes();
      save();
    }
  }
  busy();
  post("setFrameHeight", { height: window.innerHeight });
});
post("componentReady", { apiVersion: 1 });

function animateRun(run) {
  cancelAnimationFrame(replayFrame);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches || state.page !== "banco") {
    progress = null;
    renderBank();
    return;
  }
  const start = performance.now();
  function advance(now) {
    if (active() !== run || state.page !== "banco") {
      progress = null;
      renderBank();
      return;
    }
    progress = Math.min(
      run.voltage.length,
      Math.max(1, Math.ceil(((now - start) / 1200) * run.voltage.length)),
    );
    state.indices[run.id] = progress - 1;
    if (progress === run.voltage.length) {
      progress = null;
      save();
    }
    updatePlot();
    busy();
    if (progress !== null) replayFrame = requestAnimationFrame(advance);
    else renderBank();
  }
  renderBank();
  replayFrame = requestAnimationFrame(advance);
}
function addOption(select, value, label) {
  const option = document.createElement("option");
  option.value = value;
  option.text = label;
  select.add(option);
}
function fillRunSelectors() {
  const a = $("active-run"),
    b = $("compare-run");
  a.replaceChildren();
  b.replaceChildren();
  if (!state.runs.length) addOption(a, "", "Sin datos");
  addOption(b, "", "Ninguna");
  for (const r of state.runs) {
    const title =
      r.id + " · " + fmt(r.settings.temperature) + " °C · " + fmt(r.settings.brake) + " V de freno";
    addOption(a, r.id, title);
    if (r.id !== state.active) addOption(b, r.id, title);
  }
  a.disabled = !state.runs.length;
  b.disabled = state.runs.length < 2;
  a.value = state.active ?? "";
  b.value = state.compare ?? "";
}
$("active-run").addEventListener("change", (e) => {
  state.active = e.target.value;
  if (state.compare === state.active) state.compare = null;
  inspecting = true;
  save();
  fillRunSelectors();
  renderBank();
});
$("compare-run").addEventListener("change", (e) => {
  state.compare = e.target.value || null;
  save();
  updatePlot();
});
function describe(run) {
  const s = run.settings;
  return (
    run.id +
    " · " +
    fmt(s.temperature) +
    " °C · frenado " +
    fmt(s.brake) +
    " V · paso " +
    fmt(s.step) +
    " V"
  );
}
function updatePlot() {
  const r = active(),
    c = other(),
    i = position(),
    k = marks();
  chart.show(r, c, i, k, progress ?? undefined);
  $("chart-empty").hidden = !!r;
  $("run-label").textContent = r ? "Corrida " + r.id : "Sin corrida";
  $("plot-legend").textContent = r
    ? "Azul continuo · " +
      describe(r) +
      (c ? "  /  Ámbar discontinuo · " + describe(c) : "") +
      (r.saturated.some(Boolean) || c?.saturated.some(Boolean) ? "  /  ▲ Sobreescala" : "")
    : "";
  $("inspection").hidden = !r;
  $("sample").max = r ? r.voltage.length - 1 : 0;
  $("sample").value = i;
  const point = inspecting ? null : manualReading;
  $("current").textContent = point ? fmt(point.current) : r && inspecting ? fmt(r.current[i]) : "—";
  $("meter-caption").textContent = point
    ? "Punto manual · " + fmt(point.voltage) + " V" + (point.saturated ? " · SOBREESCALA" : "")
    : r && inspecting
      ? "Muestra " +
        (i + 1) +
        " · " +
        fmt(r.voltage[i]) +
        " V" +
        (r.saturated[i] ? " · SOBREESCALA" : "")
      : "Esperando medición";
  $("sample-value").textContent = r ? fmt(r.voltage[i]) + " V · " + fmt(r.current[i]) + " pA" : "";
  $("marks-line").textContent = r
    ? ["A", "B"]
        .map(
          (letter) =>
            letter +
            " · " +
            (k[letter] != null
              ? fmt(r.voltage[k[letter]]) + " V, " + fmt(r.current[k[letter]]) + " pA"
              : "sin marcar"),
        )
        .join("     /     ")
    : "";
  $("keep-pair").disabled = !r || k.A == null || k.B == null || k.A === k.B;
  const cfg = r && inspecting ? r.settings : state.settings;
  $("tube-mode").textContent = point
    ? "Punto manual · " + fmt(point.temperature) + " °C"
    : r && inspecting
      ? "Muestra · corrida " + r.id
      : "Vista de ajustes";
  tube.update({
    temperature: point?.temperature ?? cfg.temperature,
    brake: point?.brake ?? cfg.brake,
    voltage: point?.voltage ?? (r && inspecting ? r.voltage[i] : state.probeVoltage),
    saturated: point?.saturated ?? !!(r && inspecting && r.saturated[i]),
  });
  if ($("path-details").open) drawEnergy();
}

function drawEnergy() {
  const fraction = Number($("phase").value) / 100;
  const t = tube.inspect(fraction);
  if (!t) return;
  const plot = $("energy-profile"),
    ctx = plot.getContext("2d");
  const { width, height } = plot.getBoundingClientRect();
  if (!width || !height) return;
  const dpr = Math.min(devicePixelRatio || 1, 2);
  plot.width = Math.round(width * dpr);
  plot.height = Math.round(height * dpr);
  ctx.scale(dpr, dpr);
  const left = 30,
    right = width - 35,
    base = height - 24,
    high = Math.max(1, ...t.path.map((p) => p.energy));
  const x = (p) => left + ((p.x - t.g.cathode) / (t.g.collector - t.g.cathode)) * (right - left);
  const y = (p) => base - (p.energy / high) * (base - 17);
  ctx.font = "12px 'DM Sans',sans-serif";
  ctx.fillStyle = "#b0c0cb";
  ctx.textAlign = "center";
  for (const [pos, name] of [
    [t.g.cathode, "Cátodo"],
    [t.g.grid, "Rejilla"],
    [t.g.collector, "Colector"],
  ]) {
    const xx = x({ x: pos });
    ctx.strokeStyle = "#304456";
    ctx.beginPath();
    ctx.moveTo(xx, 8);
    ctx.lineTo(xx, base);
    ctx.stroke();
    ctx.fillText(name, xx, height - 4);
  }
  ctx.beginPath();
  ctx.moveTo(left, base);
  ctx.lineTo(right, base);
  ctx.stroke();
  ctx.beginPath();
  t.path.forEach((p, i) => (i ? ctx.lineTo(x(p), y(p)) : ctx.moveTo(x(p), y(p))));
  ctx.strokeStyle = "#88dac6";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(x(t.sample), y(t.sample), 4, 0, 2 * Math.PI);
  ctx.fillStyle = "#f4c68b";
  ctx.fill();
  $("phase-out").textContent = Math.round(fraction * 100) + " %";
  $("path-observation").textContent =
    t.sample.x < t.g.grid
      ? "Entre cátodo y rejilla · ascenso por aceleración y pérdidas en los choques excitadores."
      : t.reaches
        ? "Región de frenado · este electrón conserva energía suficiente para llegar al colector."
        : "Región de frenado · este electrón se detiene y regresa hacia la rejilla.";
  plot.setAttribute(
    "aria-label",
    "Energía cinética relativa a lo largo del tubo. " + $("path-observation").textContent,
  );
}
$("phase").oninput = drawEnergy;
$("path-details").addEventListener("toggle", () => {
  if ($("path-details").open) drawEnergy();
  else tube.pause(false);
});
new ResizeObserver(() => {
  if ($("path-details").open) drawEnergy();
}).observe($("energy-profile"));
function settingsChanged() {
  const r = active();
  return (
    !!r &&
    (Object.keys(defaults).some((k) => r.settings[k] !== state.settings[k]) ||
      r.correction !== state.correction)
  );
}
function renderBank() {
  const { temperature, brake, start, end } = state.settings;
  $("settings-summary").textContent =
    `${fmt(temperature)} °C · freno ${fmt(brake)} V · barrido ${fmt(start)}–${fmt(end)} V`;
  $("temperature-out").textContent = fmt(state.settings.temperature) + " °C";
  $("brake-out").textContent = fmt(state.settings.brake) + " V";
  $("probe-out").textContent = fmt(state.probeVoltage) + " V";
  $("config-state").textContent = settingsChanged()
    ? "Ajustes modificados. Adquiere otra corrida para aplicarlos."
    : active()
      ? "Los ajustes coinciden con la corrida seleccionada."
      : "Ajustes listos para la primera corrida.";
  $("csv").disabled = !active();
  updatePlot();
  renderTable();
  busy();
}
for (const name of Object.keys(defaults)) {
  const el = $(name);
  el.value = state.settings[name];
  el.addEventListener("input", () => {
    if (!el.value || !el.validity.valid) return;
    state.settings[name] = Number(el.value);
    inspecting = false;
    manualReading = null;
    save();
    renderBank();
  });
}
$("probe-voltage").value = state.probeVoltage;
$("probe-voltage").oninput = (e) => {
  state.probeVoltage = Number(e.target.value);
  inspecting = false;
  manualReading = null;
  save();
  renderBank();
};
$("probe").onclick = () =>
  send("point", {
    temperature: state.settings.temperature,
    brake: state.settings.brake,
    voltage: state.probeVoltage,
  });
$("scan").onclick = () => {
  for (const name of Object.keys(defaults)) {
    const field = $(name);
    if (!field.checkValidity() || field.value === "") {
      $("controls").open = true;
      field.focus();
      field.reportValidity();
      return;
    }
  }
  if (state.settings.start >= state.settings.end) {
    $("controls").open = true;
    notify("El voltaje final debe superar al inicial.");
    $("end").focus();
    return;
  }
  send("scan", { settings: { ...state.settings } });
};
function selectSample(i) {
  if (!active() || progress !== null) return;
  state.indices[state.active] = Number(i);
  inspecting = true;
  save();
  updatePlot();
}
$("sample").oninput = (e) => selectSample(e.target.value);
for (const letter of ["A", "B"])
  $("mark-" + letter.toLowerCase()).onclick = () => {
    if (!active() || progress !== null) return;
    state.cursors[state.active] = { ...marks(), [letter]: position() };
    save();
    updatePlot();
  };
$("keep-pair").onclick = () => {
  const r = active(),
    k = marks();
  if (!r || k.A == null || k.B == null || k.A === k.B) return;
  state.pairs.push({ run: r.id, a: k.A, b: k.B, interval: "", note: "" });
  save();
  notify("Intervalo anotado en el cuaderno.");
};
function renderTable() {
  if (!$("sample-table").open) return;
  const rows = document.createDocumentFragment(),
    r = active();
  if (r)
    r.voltage.forEach((v, i) => {
      const tr = document.createElement("tr"),
        td = document.createElement("td"),
        b = document.createElement("button");
      b.textContent = String(i + 1);
      b.setAttribute("aria-label", "Inspeccionar muestra " + (i + 1));
      b.onclick = () => selectSample(i);
      td.append(b);
      tr.append(td);
      for (const value of [
        fmt(v),
        fmt(r.current[i]),
        r.saturated[i] ? "▲ Sobreescala" : "En rango",
      ]) {
        const cell = document.createElement("td");
        cell.textContent = value;
        tr.append(cell);
      }
      rows.append(tr);
    });
  $("samples").replaceChildren(rows);
}
$("sample-table").addEventListener("toggle", renderTable);
function download(name, body, mime) {
  const link = document.createElement("a"),
    url = URL.createObjectURL(new Blob([body], { type: mime }));
  link.href = url;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
$("csv").onclick = () => {
  const r = active();
  if (!r) return;
  const s = r.settings;
  const header =
    "corrida,muestra,voltaje_V,corriente_pA,horno_C,frenado_V,inicio_V,fin_V,paso_V,correccion_pA,rango_pA,resolucion_pA,saturada,semilla";
  const rows = r.voltage.map((v, i) =>
    [
      r.id,
      i + 1,
      v,
      r.current[i],
      s.temperature,
      s.brake,
      s.start,
      s.end,
      s.step,
      r.correction,
      r.scale,
      r.resolution,
      Number(r.saturated[i]),
      r.seed,
    ].join(","),
  );
  download(
    "franck-hertz-" + r.id + ".csv",
    [header, ...rows].join("\r\n") + "\r\n",
    "text/csv;charset=utf-8",
  );
};

function renderCal() {
  const c = state.series.at(-1);
  $("correction").value = state.correction;
  $("cal-values").textContent = c
    ? c.values.map((v) => fmt(v)).join(" · ") + " pA"
    : "Esperando la primera serie.";
  $("cal-feedback").textContent = c
    ? "Serie con ajuste " +
      fmt(c.correction) +
      " pA. Promedio " +
      fmt(averages(c.values), 2) +
      " pA · dispersión muestral " +
      fmt(spread(c.values), 2) +
      " pA."
    : "Ajusta el cero después de medir la entrada.";
}
$("open-cal").onclick = () => {
  renderCal();
  $("cal-dialog").showModal();
};
function commitCorrection() {
  const input = $("correction");
  if (!input.value || !input.reportValidity()) return false;
  state.correction = Number(input.value);
  save();
  return true;
}
$("zero").onclick = () => {
  if (commitCorrection()) send("zero");
};
$("finish-cal").onclick = () => {
  if (commitCorrection()) $("cal-dialog").close();
};
$("close-cal").onclick = () => $("cal-dialog").close();
$("cal-dialog").addEventListener("close", renderBank);

for (const id of ["prediction", "estimate", "uncertainty", "conclusion"]) {
  $(id).value = state[id];
  $(id).addEventListener("input", () => {
    state[id] = $(id).value;
    save();
  });
}
function renderNotes() {
  $("saved-pred").textContent = state.prediction || "Aún puedes registrar tu hipótesis inicial.";
  const log = $("cal-log");
  log.replaceChildren();
  const points = $("manual-points");
  points.replaceChildren();
  if (!state.points.length)
    points.textContent = "Usa «Leer un punto» para registrar una lectura a voltaje fijo.";
  for (const pt of state.points) {
    const p = document.createElement("p");
    p.textContent =
      fmt(pt.voltage) +
      " V · " +
      fmt(pt.current) +
      " pA · horno " +
      fmt(pt.temperature) +
      " °C · frenado " +
      fmt(pt.brake) +
      " V" +
      (pt.saturated ? " · sobreescala" : "");
    points.append(p);
  }
  if (!state.series.length) log.textContent = "Pendiente de calibración.";
  for (const [i, c] of state.series.entries()) {
    const d = document.createElement("details"),
      s = document.createElement("summary"),
      p = document.createElement("p");
    s.textContent = "Serie " + (i + 1) + " · promedio " + fmt(averages(c.values), 2) + " pA";
    p.append(
      "Corrección " + fmt(c.correction) + " pA · ",
      LabMath.inline(String.raw`s = ${texNumber(spread(c.values), 2)}\,\mathrm{pA}`),
      ". Lecturas: " + c.values.map((v) => fmt(v)).join(", ") + " pA.",
    );
    d.append(s, p);
    log.append(d);
  }
  const list = $("pairs");
  list.replaceChildren();
  if (!state.pairs.length)
    list.textContent = "Coloca A y B en el simulador y pulsa «Anotar intervalo».";
  state.pairs.forEach((p, i) => {
    const r = state.runs.find((run) => run.id === p.run);
    if (!r) return;
    const block = document.createElement("div");
    block.className = "pair-record";
    const title = document.createElement("strong");
    title.append(
      "Corrida " + r.id + " · ",
      LabMath.inline(String.raw`V_A = ${texNumber(r.voltage[p.a])}\,\mathrm V`),
      " · ",
      LabMath.inline(String.raw`V_B = ${texNumber(r.voltage[p.b])}\,\mathrm V`),
    );
    const conditions = document.createElement("small");
    conditions.textContent =
      describe(r) + (r.saturated[p.a] || r.saturated[p.b] ? " · Marca en sobreescala" : "");
    block.append(title, conditions);
    for (const [field, label] of [
      ["interval", "Tu diferencia "],
      ["note", "Validez del tramo y observaciones"],
    ]) {
      const lab = document.createElement("label"),
        input = document.createElement("input");
      lab.textContent = label;
      input.className = "pair-note";
      input.type = field === "interval" ? "number" : "text";
      if (field === "interval") {
        lab.append(LabMath.inline(String.raw`\Delta V=\lvert V_B-V_A\rvert`), " (V)");
        input.step = "any";
        input.min = "0";
      }
      input.value = p[field];
      input.oninput = () => {
        state.pairs[i][field] = input.value;
        save();
      };
      lab.append(input);
      block.append(lab);
    }
    list.append(block);
  });
}
$("export-notes").onclick = () => {
  const lines = [
    "FRANCK–HERTZ · CUADERNO DE CAMPO",
    "",
    "Predicción",
    state.prediction || "Sin anotar",
    "",
    "Calibración",
  ];
  state.series.forEach((c, i) =>
    lines.push(
      "Serie " +
        (i + 1) +
        ": ajuste " +
        fmt(c.correction) +
        " pA; lecturas (pA): " +
        c.values.map((v) => fmt(v)).join(" / "),
    ),
  );
  lines.push("", "Corridas");
  state.points.forEach((p) =>
    lines.push(
      "Punto manual: " +
        fmt(p.voltage) +
        " V, " +
        fmt(p.current) +
        " pA, " +
        fmt(p.temperature) +
        " °C, frenado " +
        fmt(p.brake) +
        " V" +
        (p.saturated ? " · sobreescala" : ""),
    ),
  );
  state.runs.forEach((r) =>
    lines.push(
      describe(r) +
        " · " +
        fmt(r.settings.start) +
        "–" +
        fmt(r.settings.end) +
        " V · cero " +
        fmt(r.correction) +
        " pA · semilla " +
        r.seed,
    ),
  );
  lines.push("", "Intervalos");
  state.pairs.forEach((p) => {
    const r = state.runs.find((el) => el.id === p.run);
    lines.push(
      "Corrida " +
        p.run +
        " · A " +
        fmt(r.voltage[p.a]) +
        " V · B " +
        fmt(r.voltage[p.b]) +
        " V · ΔV anotado " +
        (p.interval || "—") +
        " V · " +
        p.note,
    );
  });
  lines.push(
    "",
    "Energía estimada: " + (state.estimate || "—") + " eV",
    "Incertidumbre: " + (state.uncertainty || "—") + " eV",
    "",
    state.conclusion,
  );
  download("cuaderno-franck-hertz.txt", lines.join("\r\n"), "text/plain;charset=utf-8");
};
async function loadGuide() {
  try {
    const response = await fetch("soporte.html");
    if (!response.ok) throw Error();
    const doc = new DOMParser().parseFromString(await response.text(), "text/html");
    LabMath.typeset(doc);
    // Save the typeset document before moving its sections into the app.
    // The resulting HTML opens offline, including directly from a file URL.
    doc.querySelectorAll("script").forEach((script) => script.remove());
    const file = new Blob(["<!doctype html>\n", doc.documentElement.outerHTML], {
      type: "text/html;charset=utf-8",
    });
    $("download-guide").href = URL.createObjectURL(file);
    document.head.append(doc.getElementById("guide-typography"));
    $("guide-body").replaceChildren(...doc.querySelector("main").children);
  } catch {
    const a = document.createElement("a");
    a.href = "soporte.html";
    a.textContent = "Abrir el documento de soporte";
    $("guide-body").replaceChildren(a);
  }
}
const compactBench = matchMedia("(max-width: 1023px)");
const fitControls = () => {
  $("controls").open = !compactBench.matches;
};
fitControls();
compactBench.addEventListener("change", fitControls);
fillRunSelectors();
renderBank();
go(state.page, false);
loadGuide();
