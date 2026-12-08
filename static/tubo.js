// Longitudinal cutaway. Distances and the number of particles are illustrative.
const EXCITATION_EV = 4.89;
const palette = {
  night: "#0d192b",
  label: "#c3d3e4",
  muted: "#91a6bf",
  glass: "#8baac1",
  electron: "#6fe0fc",
  cathode: "#ffa975",
  impact: "#ffd98b",
};

const clamp = (n, min, max) => Math.min(max, Math.max(min, n));
const number = new Intl.NumberFormat("es", { maximumFractionDigits: 1 });
const format = (value) => number.format(value);

function line(ctx, points, color, width = 1) {
  ctx.beginPath();
  points.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();
}

function ellipse(ctx, x, y, rx, ry, fill, stroke) {
  ctx.beginPath();
  ctx.ellipse(x, y, rx, ry, 0, 0, 2 * Math.PI);
  if (fill) {
    ctx.fillStyle = fill;
    ctx.fill();
  }
  if (stroke) {
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 1;
    ctx.stroke();
  }
}

function tint(ctx, x, y, r, color) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, color);
  g.addColorStop(1, "transparent");
  ctx.fillStyle = g;
  ctx.fillRect(x - r, y - r, r * 2, r * 2);
}

function label(ctx, text, x, y, size, color, align = "center") {
  ctx.font = "500 " + size + 'px "Inter", system-ui, sans-serif';
  ctx.textAlign = align;
  ctx.textBaseline = "middle";
  ctx.fillStyle = color;
  ctx.fillText(text, x, y);
}

function arrow(ctx, x1, x2, y, color) {
  const direction = Math.sign(x2 - x1);
  line(
    ctx,
    [
      [x1, y],
      [x2, y],
      [x2 - 4 * direction, y - 3],
    ],
    color,
    1.4,
  );
  line(
    ctx,
    [
      [x2, y],
      [x2 - 4 * direction, y + 3],
    ],
    color,
    1.4,
  );
}

// Antoine coefficients for saturated Hg (NIST WebBook); the ratio governs the illustration.
function densityAt(temperature) {
  const kelvin = temperature + 273.15;
  return 10 ** (4.85767 - 3007.129 / (kelvin - 10.001)) / kelvin;
}

// Use the same particle locations while changing oven temperature, so changing
// the gas density does not make the entire tube flicker.
const atoms = [];
let seed = 77437;
function random() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
}
for (let i = 0; i < 105; i++) atoms.push([random(), random(), random()]);

function geometry(w, h) {
  const mid = h * 0.46;
  const ry = Math.min(h * 0.198, w * 0.128);
  return {
    w,
    h,
    mid,
    ry,
    x0: w * 0.064,
    x1: w * 0.937,
    cathode: w * 0.222,
    grid: w * 0.69,
    collector: w * 0.856,
    compact: w < 425,
  };
}

function trajectory(g, s, ratio) {
  const span = g.grid - g.cathode;
  const emitted = 0.26;
  const acceleration = Math.max(0, s.voltage - 1.15);
  const impacts = [];
  let fraction = 0;
  // Excitations occur only after threshold; a longer free path in cold vapor
  // can carry an electron all the way to the grid without any collision.
  if (acceleration > 0) {
    for (let i = 0; i < 28; i++) {
      const threshold = ((i + 1) * EXCITATION_EV - emitted) / acceleration;
      const freePath = (0.012 + 0.004 * Math.sin(i * 2.4)) / ratio;
      fraction = Math.max(fraction, threshold) + freePath;
      if (fraction >= 1) break;
      impacts.push(g.cathode + fraction * span);
    }
  }
  const kinetic = Math.max(0, acceleration + emitted - impacts.length * EXCITATION_EV);
  const reaches = kinetic >= s.brake;
  const reach = reaches ? 1 : kinetic / s.brake;
  const stop = g.grid + (g.collector - g.grid) * reach;
  const path = [];
  let elapsed = 0;
  let lossCount = 0;
  function add(x, y, energy) {
    const last = path.at(-1);
    if (last) elapsed += Math.hypot(x - last.x, y - last.y) / Math.sqrt(Math.max(0.13, energy));
    path.push({ x, y, elapsed, energy: Math.max(0, energy) });
  }
  for (let j = 0; j <= 100; j++) {
    const t = j / 100,
      x = g.cathode + t * span;
    while (lossCount < impacts.length && impacts[lossCount] <= x) lossCount++;
    add(x, g.mid, emitted + acceleration * t - lossCount * EXCITATION_EV);
  }
  for (let j = 1; j <= 32; j++) {
    const t = j / 32;
    add(g.grid + (stop - g.grid) * t, g.mid, kinetic - s.brake * reach * t);
  }
  if (!reaches) {
    for (let j = 1; j <= 32; j++) {
      const t = j / 32;
      add(stop - (stop - g.grid) * t, g.mid + g.ry * 0.17 * t, kinetic * t);
    }
  }
  return { path, impacts, reaches, elapsed };
}

function glassShape(ctx, g) {
  const { x0, x1, ry, mid } = g,
    shoulder = ry * 0.92,
    neck = ry * 0.4;
  ctx.beginPath();
  ctx.moveTo(x0, mid - neck);
  ctx.bezierCurveTo(
    x0 + shoulder * 0.26,
    mid - neck,
    x0 + shoulder * 0.62,
    mid - ry,
    x0 + shoulder,
    mid - ry,
  );
  ctx.lineTo(x1 - shoulder, mid - ry);
  ctx.bezierCurveTo(
    x1 - shoulder * 0.62,
    mid - ry,
    x1 - shoulder * 0.27,
    mid - neck,
    x1,
    mid - neck,
  );
  ctx.lineTo(x1, mid + neck);
  ctx.bezierCurveTo(
    x1 - shoulder * 0.27,
    mid + neck,
    x1 - shoulder * 0.62,
    mid + ry,
    x1 - shoulder,
    mid + ry,
  );
  ctx.lineTo(x0 + shoulder, mid + ry);
  ctx.bezierCurveTo(
    x0 + shoulder * 0.62,
    mid + ry,
    x0 + shoulder * 0.26,
    mid + neck,
    x0,
    mid + neck,
  );
  ctx.closePath();
}

function vessel(ctx, g, ratio) {
  const { x0, x1, mid, ry, cathode, grid, collector } = g;
  const glass = ctx.createLinearGradient(0, mid - ry, 0, mid + ry);
  [
    [0, "#58768d"],
    [0.028, "#264359"],
    [0.1, "#244052"],
    [0.27, "#15283c"],
    [0.72, "#101f32"],
    [0.94, "#213d50"],
    [1, "#547085"],
  ].forEach(([t, c]) => glass.addColorStop(t, c));
  glassShape(ctx, g);
  ctx.fillStyle = glass;
  ctx.fill();
  ctx.strokeStyle = palette.glass;
  ctx.lineWidth = 1.1;
  ctx.stroke();
  ctx.save();
  ctx.clip();
  tint(ctx, cathode, mid, ry * 1.45, "#c95e323f");
  tint(ctx, grid - ry * 0.75, mid + ry * 0.17, ry * 1.45, "#1b80ae26");
  const n = Math.min(atoms.length, Math.round(2 + 54 * ratio ** 0.37));
  for (const [ax, ay, depth] of atoms.slice(0, n)) {
    const px = x0 + (x1 - x0) * (0.06 + 0.88 * ax),
      py = mid + ry * (ay - 0.5) * 1.82;
    ellipse(
      ctx,
      px,
      py,
      0.8 + depth * 1.45,
      0.8 + depth * 1.45,
      "rgba(157,193,211," + (0.3 + depth * 0.36) + ")",
    );
  }
  // Feedthroughs and a tungsten-like heater behind the emitting sleeve.
  line(
    ctx,
    [
      [x0, mid - ry * 0.2],
      [cathode - ry * 0.47, mid - ry * 0.2],
    ],
    "#c79672",
    2,
  );
  line(
    ctx,
    [
      [x0, mid + ry * 0.2],
      [cathode - ry * 0.47, mid + ry * 0.2],
    ],
    "#9f775d",
    2,
  );
  const coil = [];
  for (let i = 0; i <= 85; i++) {
    const angle = (i / 85) * 8 * Math.PI;
    coil.push([cathode - ry * 0.71 + (ry * 0.59 * i) / 85, mid + Math.sin(angle) * ry * 0.24]);
  }
  line(ctx, coil, "#f8a373", 1.65);
  ellipse(ctx, cathode, mid, ry * 0.06 + 0.8, ry * 0.39, "#bd8060", "#f4bf8e");
  // Grid projected as a thin wire mesh with visible intersections.
  const gr = ry * 0.112,
    gh = ry * 0.7;
  ellipse(ctx, grid, mid, gr, gh, "#89b4c61c", "#b3c1c9");
  for (let j = -4; j <= 4; j++) {
    const t = j / 5,
      dx = gr * Math.sqrt(1 - t * t);
    line(
      ctx,
      [
        [grid - dx, mid + gh * t],
        [grid + dx, mid + gh * t],
      ],
      "#99abb6",
      0.8,
    );
  }
  line(
    ctx,
    [
      [grid, mid - gh],
      [grid, mid + gh],
    ],
    "#9caeba",
    0.8,
  );
  line(
    ctx,
    [
      [grid, mid + gh],
      [grid, mid + ry],
    ],
    "#86939d",
    1.5,
  );
  // Curved collector cup and its connection to the electrometer.
  line(
    ctx,
    [
      [collector, mid],
      [x1, mid],
    ],
    "#b9c3cd",
    2,
  );
  ctx.beginPath();
  ctx.moveTo(collector - 4, mid - ry * 0.48);
  ctx.quadraticCurveTo(collector + ry * 0.18, mid, collector - 4, mid + ry * 0.48);
  ctx.strokeStyle = "#c0ced6";
  ctx.lineWidth = 3.4;
  ctx.stroke();
  ctx.restore();
  for (const [x, sign] of [
    [x0, -1],
    [x1, 1],
  ]) {
    const length = Math.min(18, g.w * 0.035);
    ctx.fillStyle = "#627383";
    ctx.fillRect(Math.min(x, x + sign * length), mid - ry * 0.23, length, ry * 0.46);
    for (let j = 0; j < 4; j++) {
      const offset = (sign * (j + 0.5) * length) / 4;
      line(
        ctx,
        [
          [x + offset, mid - ry * 0.22],
          [x + offset, mid + ry * 0.22],
        ],
        "#27394d",
      );
    }
  }
  const left = x0 + ry * 0.95,
    right = x1 - ry * 0.95;
  line(
    ctx,
    [
      [left, mid - ry + 3],
      [right, mid - ry + 3],
    ],
    "#bad8e246",
    0.85,
  );
  line(
    ctx,
    [
      [left + 4, mid + ry - 3],
      [right - 4, mid + ry - 3],
    ],
    "#b2dae12b",
    0.85,
  );
}

function impact(ctx, x, y, r) {
  line(
    ctx,
    [
      [x, y - r],
      [x + r, y],
      [x, y + r],
      [x - r, y],
      [x, y - r],
    ],
    palette.impact,
    1,
  );
}

function foreground(ctx, g, s, tr, showTrajectory) {
  const { w, h, mid, ry, cathode, grid, collector, compact } = g;
  const textSize = compact ? 10.5 : 12;
  const labelY = Math.max(13, mid - ry - 29);
  if (s.saturated && labelY > 25) {
    label(ctx, "Picoamperímetro fuera de escala", w / 2, labelY - 18, textSize, palette.impact);
  }
  for (const [x, dx, name] of [
    [cathode, -ry * 0.45, "Cátodo"],
    [grid, -ry * 0.4, "Rejilla"],
    [collector, ry * 0.17, "Colector"],
  ]) {
    const xx = x + dx;
    line(
      ctx,
      [
        [x, mid - ry - 2],
        [xx, labelY + 11],
        [xx, labelY + 8],
      ],
      "#59718b",
      0.8,
    );
    label(ctx, name, xx, labelY, textSize, palette.label);
  }
  if (showTrajectory) {
    ctx.save();
    ctx.setLineDash([2, 5]);
    line(
      ctx,
      tr.path.map((p) => [p.x, p.y]),
      "#7ee5fe55",
      1,
    );
    ctx.restore();
    // Keep every collision in the trajectory, but thin the drawn marks at high voltage.
    let previous = -100;
    tr.impacts.forEach((x) => {
      if (x - previous > 8) {
        impact(ctx, x, mid, 2.6);
        previous = x;
      }
    });
  }
  const fieldY = mid + ry + 12,
    fieldLabelY = fieldY + 13;
  const accelHalf = (grid - cathode) * (0.12 + 0.25 * Math.min(1, s.voltage / 40));
  const ac = (cathode + grid) / 2,
    br = (grid + collector) / 2;
  if (s.voltage > 0) arrow(ctx, ac - accelHalf, ac + accelHalf, fieldY, "#66bed7");
  const brakeHalf = (collector - grid) * (0.1 + 0.28 * Math.min(1, s.brake / 5));
  if (s.brake > 0) arrow(ctx, br + brakeHalf, br - brakeHalf, fieldY, "#b6a3de");
  if (!showTrajectory) return;
  label(ctx, "Aceleración", ac, fieldLabelY, textSize, palette.muted);
  label(ctx, "Frenado", br, fieldLabelY, textSize, palette.muted);
  const legendY = h - Math.max(13, Math.min(20, h * 0.078));
  const legend = [
    ["electron", "Electrón"],
    ["hg", "Vapor de Hg"],
    ["impact", "Excitación"],
  ];
  ctx.font = "500 " + textSize + 'px "Inter", system-ui, sans-serif';
  const lengths = legend.map(([, name]) => ctx.measureText(name).width + 15);
  const gap = compact ? 15 : 25;
  let cursor = (w - lengths.reduce((a, b) => a + b, 0) - gap * 2) / 2;
  legend.forEach(([kind, name], i) => {
    if (kind === "impact") impact(ctx, cursor + 4, legendY, 3.2);
    else
      ellipse(
        ctx,
        cursor + 4,
        legendY,
        kind === "hg" ? 2.2 : 2.9,
        kind === "hg" ? 2.2 : 2.9,
        kind === "electron" ? palette.electron : "#92acbd",
      );
    label(ctx, name, cursor + 13, legendY, textSize, palette.label, "left");
    cursor += lengths[i] + gap;
  });
}

/** Render a representative electron crossing a mercury tube on the supplied canvas. */
export function createTube(canvas, { showTrajectory = true, onPart } = {}) {
  const ctx = canvas.getContext("2d");
  const base = document.createElement("canvas"),
    baseCtx = base.getContext("2d");
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let settings = { temperature: 170, voltage: 12, brake: 1.5, saturated: false };
  let dpr = 1,
    width = 0,
    height = 0,
    g,
    tr,
    frame = 0,
    lastPaint = 0;
  let phase = 0.38,
    intersecting = true,
    disposed = false,
    paused = false;
  canvas.setAttribute("role", "img");

  function paint() {
    if (!g || !tr) return;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(base, 0, 0);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!showTrajectory) return;
    const elapsed = phase * tr.elapsed;
    const next = tr.path.findIndex((p) => p.elapsed >= elapsed);
    const p = tr.path[Math.max(0, next - 1)],
      q = tr.path[Math.max(0, next)];
    const mix = clamp((elapsed - p.elapsed) / (q.elapsed - p.elapsed || 1), 0, 1);
    const x = p.x + (q.x - p.x) * mix,
      y = p.y + (q.y - p.y) * mix;
    tint(ctx, x, y, 8, "#78dffc77");
    ellipse(ctx, x, y, 2.5, 2.5, "#b6f3ff");
    if (!motion.matches && tr.impacts.some((at) => Math.abs(at - x) < 2.4)) impact(ctx, x, y, 5);
  }

  function tick(now) {
    frame = 0;
    if (disposed || paused || !g || !intersecting || document.hidden || motion.matches) return;
    if (!lastPaint || now - lastPaint >= 30) {
      if (lastPaint) phase = (phase + Math.min(now - lastPaint, 85) / 3300) % 1;
      lastPaint = now;
      paint();
    }
    frame = requestAnimationFrame(tick);
  }

  function schedule() {
    cancelAnimationFrame(frame);
    lastPaint = 0;
    if (disposed || !intersecting || document.hidden || !g) return;
    paint();
    if (showTrajectory && !motion.matches && !paused) frame = requestAnimationFrame(tick);
  }

  function rebuild() {
    if (disposed) return;
    const rect = canvas.getBoundingClientRect();
    width = Math.round(rect.width);
    height = Math.round(rect.height);
    if (!width || !height) {
      g = null;
      schedule();
      return;
    }
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    const pixelsW = Math.round(width * dpr),
      pixelsH = Math.round(height * dpr);
    if (canvas.width !== pixelsW || canvas.height !== pixelsH) {
      canvas.width = pixelsW;
      canvas.height = pixelsH;
    }
    base.width = pixelsW;
    base.height = pixelsH;
    baseCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    baseCtx.fillStyle = palette.night;
    baseCtx.fillRect(0, 0, width, height);
    g = geometry(width, height);
    const ratio = densityAt(settings.temperature) / densityAt(170);
    tr = trajectory(g, settings, ratio);
    vessel(baseCtx, g, ratio);
    foreground(baseCtx, g, settings, tr, showTrajectory);
    canvas.setAttribute(
      "aria-label",
      "Corte del tubo de mercurio a " +
        format(settings.temperature) +
        " °C, con " +
        format(settings.voltage) +
        " V de aceleración y " +
        format(settings.brake) +
        " V de frenado." + (showTrajectory ? " Trayectoria ilustrativa con " +
        tr.impacts.length +
        " excitaciones. El electrón " +
        (tr.reaches ? "alcanza el colector." : "regresa hacia la rejilla.") : "") +
        (settings.saturated ? " El picoamperímetro está saturado." : ""),
    );
    schedule();
  }
  if (onPart) {
    canvas.addEventListener("click", (event) => {
      if (!g) return;
      const rect = canvas.getBoundingClientRect();
      const x = event.clientX - rect.left, y = event.clientY - rect.top;
      if (x < g.x0 || x > g.x1 || Math.abs(y - g.mid) > g.ry + 12) return;
      let part = "oven";
      if (x >= g.collector - 8) part = "meter";
      else if (x >= g.grid - 8) part = "brake";
      else if (x > g.cathode + 8) part = "accelerator";
      onPart(part);
    });
  }
  const resize = new ResizeObserver(rebuild);
  resize.observe(canvas);
  const visibility = new IntersectionObserver((entries) => {
    intersecting = entries[0]?.isIntersecting ?? false;
    schedule();
  });
  visibility.observe(canvas);
  document.addEventListener("visibilitychange", schedule);
  motion.addEventListener("change", schedule);
  rebuild();
  return {
    pause(value) {
      paused = value;
      schedule();
    },
    inspect(fraction) {
      paused = true;
      phase = clamp(fraction, 0, 1);
      schedule();
      if (!tr) return null;
      const sample = tr.path.find((p) => p.elapsed >= phase * tr.elapsed) || tr.path.at(-1);
      return { path: tr.path, sample, g, reaches: tr.reaches };
    },
    update(values = {}) {
      if (disposed) return;
      const next = { ...settings };
      for (const key of ["temperature", "voltage", "brake"]) {
        if (Number.isFinite(values[key]))
          next[key] = clamp(
            values[key],
            key === "temperature" ? 25 : 0,
            key === "temperature" ? 300 : 200,
          );
      }
      if (typeof values.saturated === "boolean") next.saturated = values.saturated;
      if (Object.keys(next).every((k) => settings[k] === next[k])) return;
      settings = next;
      rebuild();
    },
    destroy() {
      disposed = true;
      cancelAnimationFrame(frame);
      resize.disconnect();
      visibility.disconnect();
      document.removeEventListener("visibilitychange", schedule);
      motion.removeEventListener("change", schedule);
    },
  };
}
