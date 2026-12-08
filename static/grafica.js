// Every plotted vertex corresponds to one acquired sample. Selection snaps in x.
export function createChart(canvas, onSelect) {
  const ctx = canvas.getContext("2d");
  let run,
    comparison,
    index = 0,
    marks = {},
    points = [],
    descent,
    visible = 0,
    frame;
  const left = 52,
    right = 16,
    top = 15,
    bottom = 43;
  let xmin, xmax, width;

  function draw() {
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 20) return;
    width = rect.width;
    const height = rect.height,
      dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    xmin = Math.min(run?.voltage[0] ?? 0, comparison?.voltage[0] ?? Infinity, ...points.map((p) => p.voltage));
    xmax = Math.max(run?.voltage.at(-1) ?? 30, comparison?.voltage.at(-1) ?? -Infinity, ...points.map((p) => p.voltage));
    const maxI = Math.max(10, ...points.map((p) => p.current), ...(run?.current ?? (points.length ? [] : [100])), ...(comparison?.current ?? []));
    const ymin = Math.min(
      0,
      Math.floor(Math.min(...points.map((p) => p.current), ...(run?.current ?? [0]), ...(comparison?.current ?? [])) / 5) * 5,
    );
    const tick = maxI > 100 ? 50 : maxI > 40 ? 20 : maxI > 20 ? 10 : 5;
    const ymax = Math.ceil(maxI / tick) * tick;
    const x = (v) => left + ((v - xmin) / (xmax - xmin)) * (width - left - right);
    const y = (i) => top + ((ymax - i) / (ymax - ymin)) * (height - bottom - top);
    function line(x0, y0, x1, y1, color) {
      ctx.strokeStyle = color;
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.lineTo(x1, y1);
      ctx.stroke();
    }
    ctx.font = "11px Consolas, monospace";
    ctx.fillStyle = "#9fb3c7";
    ctx.lineWidth = 1;
    const xTicks = width < 420 ? 4 : 6;
    for (let k = 0; k <= xTicks; k++) {
      const v = xmin + ((xmax - xmin) * k) / xTicks;
      line(x(v), top, x(v), height - bottom, "#25364a");
      ctx.textAlign = "center";
      ctx.fillText(
        v.toLocaleString("es", { maximumFractionDigits: 2 }),
        x(v),
        height - bottom + 17,
      );
    }
    for (let i = 0; i <= ymax; i += tick) {
      line(left, y(i), width - right, y(i), "#25364a");
      ctx.textAlign = "right";
      ctx.fillText(i, left - 8, y(i) + 4);
    }
    ctx.textAlign = "center";
    ctx.font = "12px 'DM Sans',sans-serif";
    ctx.fillText("Voltaje de aceleración (V)", (width + left - right) / 2, height - 4);
    ctx.save();
    ctx.translate(12, (height - bottom + top) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText("Corriente (pA)", 0, 0);
    ctx.restore();
    function trace(series, color, dashed, count) {
      if (!series) return;
      ctx.strokeStyle = color;
      ctx.lineWidth = dashed ? 1.7 : 2;
      ctx.setLineDash(dashed ? [5, 4] : []);
      ctx.beginPath();
      for (let k = 0; k < count; k++) {
        const xx = x(series.voltage[k]),
          yy = y(series.current[k]);
        if (k === 0) ctx.moveTo(xx, yy);
        else ctx.lineTo(xx, yy);
      }
      ctx.stroke();
      ctx.setLineDash([]);
      for (let k = 0; k < count; k++) {
        if (!series.saturated[k]) continue;
        const xx = x(series.voltage[k]),
          yy = y(series.current[k]);
        ctx.fillStyle = "#efc58c";
        ctx.beginPath();
        ctx.moveTo(xx, yy - 4);
        ctx.lineTo(xx - 3, yy + 2);
        ctx.lineTo(xx + 3, yy + 2);
        ctx.fill();
      }
    }
    trace(comparison, "#e7bf88", true, comparison?.voltage.length);
    trace(run, "#83d5ff", false, visible);
    ctx.fillStyle = "#f2d294";
    for (const point of points) {
      const xx = x(point.voltage), yy = y(point.current);
      ctx.beginPath();
      ctx.moveTo(xx, yy - 5);
      ctx.lineTo(xx + 5, yy);
      ctx.lineTo(xx, yy + 5);
      ctx.lineTo(xx - 5, yy);
      ctx.closePath();
      ctx.fill();
    }
    if (!run || visible === 0) return;
    if (descent?.end < visible) {
      ctx.strokeStyle = "#efa18a";
      ctx.lineWidth = 3;
      ctx.beginPath();
      for (let k = descent.start; k <= descent.end; k++) {
        const xx = x(run.voltage[k]), yy = y(run.current[k]);
        if (k === descent.start) ctx.moveTo(xx, yy);
        else ctx.lineTo(xx, yy);
      }
      ctx.stroke();
    }
    const cursor = Math.min(index, visible - 1),
      cx = x(run.voltage[cursor]),
      cy = y(run.current[cursor]);
    ctx.lineWidth = 1;
    ctx.setLineDash([2, 4]);
    line(cx, top, cx, height - bottom, "#abc1cf");
    ctx.setLineDash([]);
    ctx.fillStyle = "#b7f4dc";
    ctx.beginPath();
    ctx.arc(cx, cy, 4, 0, Math.PI * 2);
    ctx.fill();
    for (const [letter, k] of Object.entries(marks)) {
      if (k == null || k >= visible) continue;
      const xx = x(run.voltage[k]),
        yy = y(run.current[k]);
      ctx.strokeStyle = "#b4eed7";
      ctx.strokeRect(xx - 4, yy - 4, 8, 8);
      ctx.fillStyle = "#c4f4e2";
      ctx.textAlign = "center";
      ctx.font = "bold 14px Consolas,monospace";
      ctx.fillText(letter, xx, Math.max(13, yy - 9));
    }
  }
  const observer = new ResizeObserver(draw);
  observer.observe(canvas);
  function selectAt(clientX) {
    if (!run) return;
    const v =
      xmin +
      ((clientX - canvas.getBoundingClientRect().left - left) / (width - left - right)) *
        (xmax - xmin);
    let nearest = 0;
    for (let k = 1; k < visible; k++)
      if (Math.abs(run.voltage[k] - v) < Math.abs(run.voltage[nearest] - v)) nearest = k;
    onSelect(nearest);
  }
  canvas.addEventListener("click", (e) => {
    canvas.focus({ preventScroll: true });
    selectAt(e.clientX);
  });
  canvas.addEventListener("keydown", (e) => {
    if (!run || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
    e.preventDefault();
    const next =
      e.key === "Home"
        ? 0
        : e.key === "End"
          ? visible - 1
          : index + (e.key === "ArrowRight" ? 1 : -1);
    onSelect(Math.max(0, Math.min(visible - 1, next)));
  });
  return {
    show(active, other, i, markers, count, manualPoints, drop) {
      points = manualPoints;
      descent = drop;
      run = active;
      comparison = other;
      index = i;
      marks = markers || {};
      visible = count ?? active?.voltage.length ?? 0;
      canvas.setAttribute("aria-valuemin", 0);
      canvas.setAttribute("aria-valuemax", Math.max(0, (active?.voltage.length ?? 1) - 1));
      canvas.setAttribute("aria-valuenow", i);
      canvas.setAttribute(
        "aria-valuetext",
        active ? active.voltage[i] + " V, " + active.current[i] + " pA" :
          points.length ? points.length + " lecturas puntuales" : "Sin datos",
      );
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(draw);
    },
    draw,
  };
}
