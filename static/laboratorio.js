import { createTube } from "./tubo.js";
import { createChart } from "./grafica.js";
import { createNavigation } from "./navegacion.js";

import { investigation, compatiblePoints, pointLabel } from "./cronica.js";

const $ = (id) => document.getElementById(id);
const fmt = (value, digits = 1) =>
  Number(value).toLocaleString("es", { maximumFractionDigits: digits });
const texNumber = (value, digits = 1) => fmt(value, digits).replace(",", "{,}");
const defaults = { temperature: 175, brake: 1.6, start: 0, end: 30, step: 0.2 };
// Discard notebooks left by versions that wrote to browser storage.
try { sessionStorage.removeItem("franck-hertz.lab.v1:" + location.pathname); }
catch { /* The current practice works without storage access. */ }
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
const state = {
  runs: [],
  series: [],
  pairs: [],
  points: [],
  drops: {},
  valleyNotes: {},
  historyRead: false,
  part: "meter",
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
  editPair: null,
  preparation: null,
  referenceId: null,
};
let pending = null,
  lastReply = null,
  ready = false,
  progress = null,
  replayFrame,
  toastTimer,
  waitTimer;
let inspecting = !!state.active;
let manualReading = null;
const tube = createTube($("tube"), {
  showTrajectory: false,
  onPart(part) {
    selectPart(part);
    $("part-" + part).focus({preventScroll: true});
  }
});
const guideTube = createTube($("guide-tube"));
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
function nextLabel(n) {
  let label = "";
  for (let i = n + 1; i > 0; i = Math.floor((i - 1) / 26))
    label = String.fromCharCode(65 + ((i - 1) % 26)) + label;
  return label;
}
function showPage(target) {
  document.querySelectorAll(".page").forEach((el) => (el.hidden = el.id !== target));
  for (const b of document.querySelectorAll("header [data-go]")) {
    if (b.dataset.go === target) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  }
  state.page = target;
  if (target === "inicio") {
    const evidence = [state.prediction.trim() ? "predicción anotada" : "predicción pendiente",
      state.series.length + " series de cero", state.runs.length + " corridas",
      state.pairs.length + " intervalos", state.conclusion.trim() ? "conclusión anotada" : "conclusión pendiente"];
    $("route-evidence").textContent = "En tu cuaderno · " + evidence.join(" · ");
  }
  if (target === "cuaderno") renderNotes();
  if (target === "banco") {
    renderBank();
    requestAnimationFrame(() => chart.draw());
  }
}
function manualStep(control, explicit) {
  if (explicit === "zero") return ["zero", ["zero", "correction"].includes(control) ? control : "correction"];
  if (explicit === "measure")
    return ["measure", ["chart", "mark-a", "mark-b", "sample"].includes(control) ? control : "sample"];
  if (control?.startsWith("row-")) return ["measure", control];
  const topics = {
    zero: ["open-cal", "correction", "zero", "part-meter", "meter-cal"],
    point: ["probe", "probe-voltage", "part-accelerator"],
    path: ["phase", "path-summary"],
    scan: ["scan", "brake", "start", "end", "temperature", "step", "finish-cal", "part-oven", "part-brake",
      "drop-start", "drop-end", "drop-readout", "show-curve", "inspect-path"],
    compare: ["compare-run", "active-run"],
    measure: ["sample", "chart", "mark-a", "mark-b", "keep-pair", "view-pair", "next-pair", "measure-valleys", "cursor-prompt"],
  };
  for (const [topic, ids] of Object.entries(topics)) {
    if (ids.includes(control))
      return [topic, control === "finish-cal" ? "scan" : control];
  }
  const scene = investigation(state, active(), referenceRun(), defaults);
  if (scene.number === 2) return ["zero", "open-cal"];
  if (scene.number === 3 && scene.action === "point") return ["point", "part-accelerator"];
  if (scene.number === 6) return ["compare", "contrast-title"];
  if (scene.number === 5 || active() && !state.preparation) return ["measure", "sample"];
  return ["scan", "scan"];
}
function post(type, fields = {}) {
  window.parent.postMessage(
    { isStreamlitMessage: true, type: "streamlit:" + type, ...fields },
    "*",
  );
}
function busy() {
  $("scan").disabled = !!pending || !ready || progress !== null;
  $("points-next").disabled = $("scan").disabled;
  $("zero").disabled = !!pending || !ready;
  $("probe").disabled = !!pending || !ready || progress !== null;
  $("scan").lastChild.textContent =
    pending?.action === "scan"
      ? " Calculando…"
      : progress !== null
        ? " Adquiriendo…"
        : $("scan").dataset.label || "Adquirir barrido";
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
    const request = pending;
    pending = null;
    clearTimeout(waitTimer);
    if (reply.error) notify(reply.error);
    else if (reply.run) {
      const run = reply.run;
      run.id = nextLabel(state.runs.length);
      run.date = new Date().toISOString();
      state.runs.push(run);
      if (request.preparation === "reference") state.referenceId = run.id;
      if (state.compare === run.id) state.compare = null;
      state.active = run.id;
      if (request.preparation) state.compare = request.compareWith || null;
      state.preparation = null;
      state.editPair = null;
      state.indices[run.id] = 0;
      inspecting = true;
      fillRunSelectors();
      animateRun(run);
      notify("Corrida " + run.id + " adquirida.");
    } else if (reply.point) {
      manualReading = reply.point;
      state.points.push(manualReading);
      inspecting = false;
      renderBank();
      if (state.page === "cuaderno") renderNotes();
      notify("Lectura puntual guardada en el cuaderno.");
    } else if (reply.series) {
      state.series.push({ ...reply.series, date: new Date().toISOString() });
      renderCal();
      renderBank();
      if (state.page === "cuaderno") renderNotes();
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
  progress = 1;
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
    const title = describe(r);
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
  state.editPair = null;
  if (state.compare === state.active) state.compare = null;
  inspecting = true;
  fillRunSelectors();
  renderBank();
});
$("compare-run").addEventListener("change", (e) => {
  state.compare = e.target.value || null;
  updatePlot();
});
function describe(run) {
  const s = run.settings;
  return (
    "Corrida " + run.id +
    " · " + fmt(s.start) + "–" + fmt(s.end) + " V · " +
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
  const pointSettings = r && inspecting ? r.settings : state.settings;
  const pointCorrection = r && inspecting ? r.correction : state.correction;
  const points = compatiblePoints(state.points, pointSettings, pointCorrection);
  chart.show(r, c, i, k, progress ?? undefined, points, state.drops[r?.id]);
  $("see-points").hidden = !points.length || !!r;
  $("point-result").textContent = manualReading && !inspecting ? "Punto registrado · " + pointLabel(manualReading) : "";
  $("points-next").hidden = !!r || $("scan").dataset.label !== "Recorrer el voltaje";
  $("chart-empty").hidden = !!r || points.length > 0;
  $("ambiguous").hidden = !r;
  $("drop-readout").textContent = dropDescription(r);
  $("drop-next").hidden = state.drops[r?.id]?.end == null;
  $("drop-end").disabled = state.drops[r?.id]?.start == null || progress !== null;
  $("drop-start").disabled = progress !== null;
  for (const id of ["sample", "mark-a", "mark-b"]) $(id).disabled = !r || progress !== null;
  $("run-label").textContent = r ? "Corrida " + r.id : "Sin corrida";
  $("plot-legend").textContent = r
    ? "Azul continuo · " +
      describe(r) +
      (c ? "  /  Ámbar discontinuo · " + describe(c) : "") +
      (r.saturated.some(Boolean) || c?.saturated.some(Boolean) ? "  /  ▲ Sobreescala" : "")
    : "";
  if (points.length) $("plot-legend").textContent += "  ◆ Puntos manuales a " +
    fmt(pointSettings.temperature) + " °C, frenado " + fmt(pointSettings.brake) + " V · " +
    points.slice(-2).map(pointLabel).join(" / ");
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
            "Cursor " + letter +
            " · " +
            (k[letter] != null
              ? fmt(r.voltage[k[letter]]) + " V, " + fmt(r.current[k[letter]]) + " pA"
              : "sin marcar"),
        )
        .join("     /     ")
    : "";
  const existing = matchingPair();
  const editing = state.editPair != null && state.pairs[state.editPair]?.run === r?.id;
  $("keep-pair").textContent = editing ? "Actualizar intervalo" : "Anotar intervalo";
  $("keep-pair").disabled = !r || progress !== null || k.A == null || k.B == null ||
    k.A === k.B || existing !== -1;
  $("view-pair").hidden = existing === -1;
  $("next-pair").hidden = existing === -1 && !editing;
  $("go-contrasts").hidden = state.pairs.length < 2;
  $("cursor-prompt").textContent = editing
    ? "Revisa los cursores y actualiza este intervalo. Si cambias las marcas, revisa la nueva separación en el cuaderno."
    : k.A == null ? "Marca con A el fondo de un valle y con B el del siguiente."
    : k.B == null ? "Ahora mueve el cursor al fondo del valle vecino y marca B."
    : existing === -1 ? "Compara las dos lecturas y anota el intervalo si los valles son vecinos."
    : "Este intervalo ya está en tu cuaderno. Mide otro par para contrastar la separación.";
  const cfg = r && inspecting ? r.settings : state.settings;
  $("tube-mode").textContent = point
    ? "Punto manual · " + fmt(point.temperature) + " °C"
    : r && inspecting
      ? "Muestra · corrida " + r.id
      : "Vista de ajustes";
  const tubeValues = {
    temperature: point?.temperature ?? cfg.temperature,
    brake: point?.brake ?? cfg.brake,
    voltage: point?.voltage ?? (r && inspecting ? r.voltage[i] : state.probeVoltage),
    saturated: point?.saturated ?? !!(r && inspecting && r.saturated[i]),
  };
  tube.update(tubeValues);
  guideTube.update(tubeValues);
  if ($("path-details").open) drawEnergy();
}

function drawEnergy() {
  const fraction = Number($("phase").value) / 100;
  const t = guideTube.inspect(fraction);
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
  else guideTube.pause(false);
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
function referenceRun() {
  return state.runs.find((r) => r.id === state.referenceId) || state.runs.find((r) => Object.keys(defaults).every((k) => r.settings[k] === defaults[k]));
}
function renderProcedure() {
  const run = active();
  const ref = referenceRun();
  const scene = investigation(state, run, ref, defaults);
  $("scene-number").textContent = "Siguiente paso sugerido";
  $("procedure-title").textContent = scene.title;
  $("procedure-hint").textContent = scene.hint;
  const custom = !["open-cal", "scan", "show-curve"].includes(scene.action);
  const action = custom ? "story-action" : scene.action;
  $("story-action").hidden = !custom;
  $("story-action").textContent = scene.label;
  $("story-action").dataset.action = scene.action;
  $("scan").dataset.label = scene.number === 3 && scene.action === "scan" ? "Recorrer el voltaje" : "Adquirir barrido";
  for (const id of ["open-cal", "scan", "show-curve", "story-action"]) {
    $(id).classList.toggle("primary", id === action);
    $(id).classList.toggle("secondary", id !== action);
  }
  const buttons = $(action).parentElement;
  if (buttons.firstElementChild !== $(action)) buttons.prepend($(action));
  $("show-curve").hidden = !run;
  document.querySelectorAll("[data-part]").forEach((b) => {
    b.classList.toggle("suggested", b.dataset.part === scene.part);
    b.setAttribute("aria-pressed", String(b.dataset.part === state.part));
    b.setAttribute("aria-expanded", String($("controls").open && b.dataset.part === state.part));
  });
  document.querySelectorAll("[data-panel]").forEach((el) => { el.hidden = el.dataset.panel !== state.part; });
  $("part-explanation").textContent = {
    oven: "El horno fija la temperatura del vapor de mercurio. Con T en kelvin, n = P/(k_B T), donde P es la presión de vapor. Al enfriar disminuye la densidad y crece el recorrido libre medio λ = 1/(nσ). Predice cómo cambiará el contraste de los valles.",
    accelerator: "La fuente acelera electrones desde el cátodo hasta la rejilla. Elige un voltaje para medir un punto o ajusta los extremos del barrido.",
    brake: "Entre la rejilla y el colector el campo frena a los electrones. Tras perder energía cerca de la rejilla, algunos ya no superan esa barrera y la corriente disminuye.",
    meter: "El colector recoge los electrones que superan el frenado. El picoamperímetro mide la carga que llega por unidad de tiempo."
  }[state.part];
  $("curve-story").hidden = !run;
  $("back-to-sample").hidden = !run;
  $("curve-prediction").textContent = state.prediction || "Todavía puedes escribir tu predicción en Exploración.";
  $("contrast-actions").querySelector('[data-prepare="reference"]').hidden = !!ref;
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
  if ($("valley-note").dataset.run !== state.active) {
    $("valley-note").dataset.run = state.active || "";
    $("valley-note").value = state.valleyNotes[state.active] || "";
    $("ambiguous").open = false;
  }
  renderProcedure();
  updatePlot();
  renderTable();
  busy();
}
for (const name of Object.keys(defaults)) {
  const el = $(name);
  el.value = state.settings[name];
  el.addEventListener("input", () => {
    if (!el.value || !el.validity.valid) return;
    state.preparation = null;
    state.settings[name] = Number(el.value);
    inspecting = false;
    manualReading = null;
    renderBank();
  });
}
$("probe-voltage").value = state.probeVoltage;
$("probe-voltage").oninput = (e) => {
  state.probeVoltage = Number(e.target.value);
  inspecting = false;
  manualReading = null;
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
      selectPart(field.closest("[data-panel]").dataset.panel);
      field.focus();
      field.reportValidity();
      return;
    }
  }
  if (state.settings.start >= state.settings.end) {
    selectPart("accelerator");
    notify("El voltaje final debe superar al inicial.");
    $("end").focus();
    return;
  }
  const compareWith = state.preparation === "reference" ? state.active : referenceRun()?.id;
  send("scan", { settings: { ...state.settings }, preparation: state.preparation, compareWith });
};
$("see-points").onclick = () => nav.reveal("plot-legend");
$("points-next").onclick = () => {
  nav.reveal("scan");
  $("scan").click();
};
$("show-curve").onclick = () => {
  $("status").hidden = true;
  if (active()) selectSample(position());
  nav.reveal("chart");
};
function selectPart(part, scroll = true) {
  state.part = part;
  $("controls").open = true;
  renderProcedure();
  if (scroll) {
    const button = $("part-" + part);
    button.scrollIntoView({block: "center", behavior: "instant"});
    if (compactBench.matches) {
      const main = $("contenido");
      const input = document.querySelector('[data-panel="' + part + '"] :is(input, button)');
      const excess = input.getBoundingClientRect().bottom - main.getBoundingClientRect().bottom + 20;
      const room = button.getBoundingClientRect().top - main.getBoundingClientRect().top - 12;
      if (excess > 0) main.scrollBy({top: Math.min(excess, Math.max(0, room)), behavior: "instant"});
    }
  }
}
document.querySelectorAll("[data-part]").forEach((button) => {
  button.onclick = () => selectPart(button.dataset.part);
  button.onkeydown = (e) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      selectPart(button.dataset.part);
      $("controls").querySelector('[data-panel]:not([hidden]) :is(input,button)').focus();
    }
  };
});
$("story-action").onclick = () => {
  const action = $("story-action").dataset.action;
  if (action === "point") {
    selectPart("accelerator");
    $("probe-voltage").focus({preventScroll: true});
  } else if (action === "measure") nav.reveal("sample");
  else if (action === "intervals") nav.go("cuaderno", "pairs");
  else if (action === "conclude") nav.go("cuaderno", "interpretation");
  else prepare(action);
};
$("inspect-path").onclick = () => {
  selectPart("brake");
  $("part-brake").focus({preventScroll: true});
  $("return-to-drop").hidden = false;
};
$("measure-valleys").onclick = () => nav.reveal("cursor-prompt");
$("return-to-drop").onclick = () => nav.reveal("sample");
$("back-to-sample").onclick = () => nav.go("banco", "sample");
$("go-contrasts").onclick = () => nav.reveal("contrast-title");
$("notebook-contrasts").onclick = () => nav.go("banco", "contrast-title", { from: "interpretation" });
$("contrast-actions").onclick = (event) => {
  const mode = event.target.closest("[data-prepare]")?.dataset.prepare;
  if (mode) prepare(mode);
};
function prepare(mode) {
  const ref = referenceRun();
  state.settings = { ...defaults };
  if (mode === "cold") state.settings.temperature = 35;
  if (mode === "high") state.settings.end = 55;
  if (ref && mode !== "reference") state.correction = ref.correction;
  state.preparation = mode;
  for (const name of Object.keys(defaults)) $(name).value = state.settings[name];
  inspecting = false;
  manualReading = null;
  renderBank();
  nav.reveal("scan");
}
function selectSample(i) {
  if (!active() || progress !== null) return;
  state.indices[state.active] = Number(i);
  inspecting = true;
  updatePlot();
}
$("sample").oninput = (e) => selectSample(e.target.value);
for (const letter of ["A", "B"])
  $("mark-" + letter.toLowerCase()).onclick = () => {
    if (!active() || progress !== null) return;
    state.cursors[state.active] = { ...marks(), [letter]: position() };
    updatePlot();
  };
function dropDescription(r) {
  const d = state.drops[r?.id];
  if (d?.start == null) return "";
  const sampleText = (i) => pointLabel({voltage: r.voltage[i], current: r.current[i]});
  if (d.end == null) return "Inicio en " + sampleText(d.start) + ". Elige ahora el final.";
  return "Corrida " + r.id + " · " + sampleText(d.start) + " / " + sampleText(d.end) +
    ". La corriente cayó " + fmt(r.current[d.start] - r.current[d.end]) + " pA.";
}
$("drop-start").onclick = () => {
  if (!active() || progress !== null) return;
  state.drops[state.active] = {start: position()};
  renderBank();
  nav.reveal("sample");
};
$("drop-end").onclick = () => {
  const r = active(), d = state.drops[r?.id], end = position();
  if (d?.start == null || progress !== null) return;
  if (end <= d.start || r.current[end] >= r.current[d.start]) {
    notify("Elige un voltaje mayor cuya corriente sea menor que la de tu muestra inicial.");
    return;
  }
  d.end = end;
  renderBank();
  nav.reveal("drop-readout");
};
$("save-valley").onclick = () => {
  if (!active()) return;
  const note = $("valley-note");
  if (!note.value.trim()) { note.value = ""; note.reportValidity(); return; }
  state.valleyNotes[state.active] = note.value.trim();
  renderBank();
  notify("Observación guardada en la corrida " + state.active + ".");
  nav.reveal("procedure-title");
};
function matchingPair() {
  const { A, B } = marks();
  return state.pairs.findIndex((p) => p.run === state.active &&
    ((p.a === A && p.b === B) || (p.a === B && p.b === A)));
}
$("keep-pair").onclick = () => {
  const r = active(),
    k = marks();
  if (!r || progress !== null || k.A == null || k.B == null || k.A === k.B || matchingPair() !== -1) return;
  const editing = state.pairs[state.editPair];
  const coordinates = { run: r.id, a: k.A, b: k.B, sample: position(), interval: "" };
  if (editing?.run === r.id) {
    Object.assign(editing, coordinates);
    renderEstimateChoices();
  }
  else state.pairs.push({ ...coordinates, note: "" });
  state.editPair = null;
  renderBank();
  notify(editing ? "Marcas actualizadas. Revisa la nueva separación en el cuaderno." : "Intervalo anotado en el cuaderno.");
  nav.reveal("view-pair");
};
$("view-pair").onclick = () => {
  const i = matchingPair();
  if (i !== -1) nav.go("cuaderno", "pair-" + i, { from: "sample" });
};
$("next-pair").onclick = () => {
  state.editPair = null;
  state.cursors[state.active] = { A: Math.max(marks().A, marks().B) };
  updatePlot();
  nav.reveal("sample");
};
function revisitPair(i) {
  const pair = state.pairs[i];
  state.active = pair.run;
  if (state.compare === pair.run) state.compare = null;
  state.editPair = i;
  state.cursors[pair.run] = { A: pair.a, B: pair.b };
  state.indices[pair.run] = pair.sample ?? pair.b;
  inspecting = true;
  fillRunSelectors();
  nav.go("banco", "sample", { from: "pair-" + i });
}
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
      b.id = "row-" + i;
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
  $("cal-comparison").replaceChildren();
  for (const [i, series] of state.series.slice(-2).entries()) {
    const row = document.createElement("p");
    const title = document.createElement("strong");
    title.textContent = "Serie " + (Math.max(0, state.series.length - 2) + i + 1);
    row.append(title, " · corrección " + fmt(series.correction) + " pA",
      document.createElement("br"), "Promedio " + fmt(averages(series.values), 2) +
      " pA · dispersión " + fmt(spread(series.values), 2) + " pA");
    $("cal-comparison").append(row);
  }
  $("cal-feedback").textContent = state.series.length >= 2 ? "Compara los dos promedios y sus dispersiones. Al conectar el colector también verás fluctuaciones. ¿Qué cambio considerarías suficientemente grande para investigarlo?" : c ? "Suma el promedio residual a la corrección usada en la última serie. Repite y compara ambos promedios con su dispersión." : "Toma la primera serie antes de ajustar la corrección.";
  if (c) {
    const u = spread(c.values) / Math.sqrt(c.values.length);
    $("cal-feedback").textContent += " La incertidumbre estadística de esta media es s/√N = " +
      fmt(u, 2) + " pA. " + (Math.abs(averages(c.values)) > 2 * u
        ? "El promedio residual supera dos incertidumbres de la media. Revisa la corrección."
        : "El cero queda a menos de dos incertidumbres de la media de esta serie.");
  }
}
$("meter-cal").onclick = () => $("open-cal").click();
$("open-cal").onclick = () => {
  selectPart("meter", false);
  renderCal();
  $("cal-dialog").showModal();
};
function commitCorrection() {
  const input = $("correction");
  if (!input.value || !input.reportValidity()) return false;
  if (Number(input.value) !== state.correction) state.preparation = null;
  state.correction = Number(input.value);
  return true;
}
$("zero").onclick = () => {
  if (commitCorrection()) send("zero");
};
$("finish-cal").onclick = () => {
  if (commitCorrection()) {
    $("cal-dialog").close();
    selectPart("accelerator");
    $("part-accelerator").focus({preventScroll: true});
  }
};
$("close-cal").onclick = () => $("cal-dialog").close();
$("cal-dialog").addEventListener("close", renderBank);

for (const id of ["prediction", "conclusion"]) {
  $(id).value = state[id];
  $(id).addEventListener("input", () => {
    state[id] = $(id).value;
    if (id === "conclusion") {
      renderClosingEvidence();
    }
  });
}
function estimateChoices() {
  const choices = [];
  for (const run of state.runs) {
    const intervals = [];
    state.pairs.forEach((pair, index) => {
      if (pair.run !== run.id || !pair.interval || pair.interval === "omitido") return;
      intervals.push({ pair, index });
    });
    function addEstimate(entries, source) {
      const weights = new Map();
      let sum = 0;
      for (const { pair } of entries) {
        const low = Math.min(pair.a, pair.b), high = Math.max(pair.a, pair.b);
        weights.set(low, (weights.get(low) || 0) - 1);
        weights.set(high, (weights.get(high) || 0) + 1);
        sum += Number(pair.interval);
      }
      // Shared minima cancel in the mean of consecutive spacings.
      const sensitivity = Array.from(weights.values()).reduce((s, w) => s + Math.abs(w), 0) / entries.length;
      const key = run.id + ":" + entries.map(({ pair }) => pair.a + "-" + pair.b).join(",");
      choices.push({ key, label: fmt(sum / entries.length, 3) + " eV · " + source + " · corrida " + run.id,
        stepBound: sensitivity * run.settings.step });
    }
    for (const entry of intervals) addEstimate([entry], "intervalo " + (entry.index + 1));
    if (intervals.length > 1) addEstimate(intervals, "media de " + intervals.length + " intervalos");
  }
  return choices;
}
function renderEstimateChoices() {
  const choices = estimateChoices();
  const energy = $("estimate"), uncertainty = $("uncertainty");
  energy.replaceChildren();
  addOption(energy, "", choices.length ? "Elige tus datos" : "Registra una separación entre valles");
  for (const choice of choices) addOption(energy, choice.key, choice.label);
  energy.disabled = !choices.length;
  const selected = choices.find((c) => c.key === state.estimate);
  if (!selected) state.estimate = state.uncertainty = "";
  energy.value = state.estimate;
  uncertainty.replaceChildren();
  uncertainty.disabled = !selected;
  addOption(uncertainty, "", selected ? "Elige una cota para tu estimación" : "Elige primero una energía");
  if (selected) {
    addOption(uncertainty, "half", fmt(selected.stepBound / 2, 3) + " eV · ±½ paso por mínimo");
    addOption(uncertainty, "full", fmt(selected.stepBound, 3) + " eV · ±1 paso por mínimo");
  }
  uncertainty.value = state.uncertainty;
}
$("estimate").onchange = (event) => {
  state.estimate = event.target.value;
  state.uncertainty = "";
  renderEstimateChoices();
};
$("uncertainty").onchange = (event) => { state.uncertainty = event.target.value; };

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
    block.id = "pair-" + i;
    const title = document.createElement("strong");
    title.append(
      "Intervalo " + (i + 1) + " · Corrida " + r.id + " · ",
      LabMath.inline(String.raw`V_A = ${texNumber(r.voltage[p.a])}\,\mathrm V`),
      " · ",
      LabMath.inline(String.raw`V_B = ${texNumber(r.voltage[p.b])}\,\mathrm V`),
    );
    const conditions = document.createElement("small");
    conditions.textContent =
      describe(r) + (r.saturated[p.a] || r.saturated[p.b] ? " · Marca en sobreescala" : "");
    block.append(title, conditions);
    const intervalLabel = document.createElement("label"), interval = document.createElement("select");
    interval.id = "interval-" + i;
    const a = r.voltage[p.a], b = r.voltage[p.b];
    const difference = Number(Math.abs(b - a).toFixed(6));
    addOption(interval, "", "Elige cómo usar estas marcas");
    addOption(interval, String(difference), fmt(difference, 3) + " V · entre " + fmt(a) + " y " + fmt(b) + " V");
    addOption(interval, "omitido", "Excluir este tramo de la estimación");
    interval.value = p.interval;
    interval.onchange = () => {
      p.interval = interval.value;
      renderEstimateChoices();
      renderClosingEvidence();
    };
    intervalLabel.append("Separación entre los valles (V)", interval);
    const noteLabel = document.createElement("label"), note = document.createElement("input");
    note.id = "note-" + i;
    note.type = "text";
    note.className = "pair-note";
    note.value = p.note;
    note.oninput = () => { p.note = note.value; };
    noteLabel.append("Validez del tramo y observaciones", note);
    block.append(intervalLabel, noteLabel);
    const actions = document.createElement("div");
    actions.className = "actions";
    const review = document.createElement("button");
    review.className = "secondary";
    review.textContent = "Revisar marcas en la curva";
    review.onclick = () => revisitPair(i);
    const next = document.createElement("button");
    next.className = "text-btn";
    next.textContent = "Ir a la interpretación";
    next.onclick = () => nav.reveal("interpretation");
    actions.append(review, next);
    block.append(actions);
    list.append(block);
  });
  renderEstimateChoices();
  renderClosingEvidence();
}
function describeInterval(pair) {
  if (pair.interval === "omitido") return "tramo excluido de la estimación";
  return pair.interval ? "ΔV anotado " + fmt(Number(pair.interval), 3) + " V" : "diferencia pendiente";
}
function renderClosingEvidence() {
  $("closing-prediction").textContent = state.prediction || "Predicción pendiente.";
  $("historical-outcome").hidden = !state.historyRead;
  $("compare-history").setAttribute("aria-expanded", String(!$("historical-outcome").hidden));
  $("notebook-contrasts").hidden = false;
  const intervals = state.pairs.map((p, i) => {
    const r = state.runs.find((run) => run.id === p.run);
    if (!r) return "";
    return "Intervalo " + (i + 1) + " · Corrida " + r.id + " · " +
      fmt(r.voltage[p.a]) + " y " + fmt(r.voltage[p.b]) + " V · " + describeInterval(p);
  }).filter(Boolean);
  const ref = referenceRun();
  const runs = state.runs.map((r) => {
    const clipped = r.saturated.filter(Boolean).length;
    let purpose = "";
    if (r === ref) purpose = "Referencia";
    else if (ref && Object.keys(defaults).every((k) => r.settings[k] === ref.settings[k]) && r.correction === ref.correction)
      purpose = "Repetición";
    else if (r.settings.temperature === 35) purpose = "Horno frío";
    else if (r.settings.end >= 55) purpose = "Voltaje alto";
    return (purpose ? purpose + " · " : "") + describe(r) + (clipped ? " · " + clipped + " muestras en sobreescala" : "");
  });
  for (const [id, lines, empty] of [
    ["closing-observations", observations(), "Señala un tramo descendente en tu curva o anota por qué resulta ilegible."],
    ["closing-intervals", intervals, "Anota dos pares de mínimos vecinos para contrastar su separación."],
    ["closing-runs", runs, "Adquiere una referencia y contrástala con el horno frío y el voltaje alto."],
  ]) {
    $(id).replaceChildren(...(lines.length ? lines : [empty]).map((line) => {
      const li = document.createElement("li");
      li.textContent = line;
      return li;
    }));
  }
}
function observations() {
  return state.runs.flatMap((r) => [
    state.drops[r.id]?.end != null ? dropDescription(r) : "",
    state.valleyNotes[r.id] ? "Corrida " + r.id + " · valle ilegible · " + state.valleyNotes[r.id] : ""
  ].filter(Boolean));
}
$("compare-history").onclick = () => {
  state.historyRead = !state.historyRead;
  renderClosingEvidence();
  if (state.historyRead) nav.reveal("historical-outcome");
};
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
        " · cero " +
        fmt(r.correction) +
        " pA · semilla " +
        r.seed,
    ),
  );
  lines.push("", "Observaciones en la curva", ...observations(), "", "Intervalos");
  state.pairs.forEach((p) => {
    const r = state.runs.find((el) => el.id === p.run);
    lines.push(
      "Corrida " +
        p.run +
        " · A " +
        fmt(r.voltage[p.a]) +
        " V · B " +
        fmt(r.voltage[p.b]) +
        " V · " + describeInterval(p) + " · " +
        p.note,
    );
  });
  lines.push(
    "",
    "Energía estimada: " + (state.estimate ? $("estimate").selectedOptions[0].text : "—"),
    "Incertidumbre (cota): " + (state.uncertainty ? $("uncertainty").selectedOptions[0].text : "—"),
    "",
    $("conclusion").labels[0].textContent.trim(),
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
    $("guide-body").querySelector("details").open = false;
    $("guide-epilogue").hidden = false;
    nav.guideReady();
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
$("controls").addEventListener("toggle", renderProcedure);
fitControls();
compactBench.addEventListener("change", fitControls);
fillRunSelectors();
renderBank();
renderCal();
const nav = createNavigation(state.page, showPage, manualStep);
$("restart").onclick = () => $("reset-dialog").showModal();
$("cancel-reset").onclick = () => $("reset-dialog").close();
$("confirm-reset").onclick = () => {
  pending = null;
  clearTimeout(waitTimer);
  cancelAnimationFrame(replayFrame);
  nav.restart();
};
loadGuide();
