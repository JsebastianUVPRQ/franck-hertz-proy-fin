// El avance se deduce de medidas persistidas para que sobreviva a la navegación y a la recarga.
const fmt = (n) => Number(n).toLocaleString("es", { maximumFractionDigits: 2 });
export function pointLabel(p) {
  return fmt(p.voltage) + " V → " + fmt(p.current) + " pA";
}
export function compatiblePoints(points, settings, correction) {
  return points.filter((p) => p.temperature === settings.temperature &&
    p.brake === settings.brake && p.correction === correction);
}
function scene(number, title, hint, action, label, part) {
  return {number, title, hint, action, label, part};
}
function adjacentIntervals(pairs, id) {
  const spans = pairs.filter((p) => p.run === id).map((p) => [Math.min(p.a,p.b), Math.max(p.a,p.b)]);
  return spans.some(([, end]) => spans.some(([start]) => start === end));
}
export function investigation(state, run, reference, defaults) {
  const prepared = state.preparation;
  if (prepared) {
    const q = { reference: "¿Qué revela el barrido de referencia?", repeat: "¿Se repite tu medida?",
      cold: "¿Qué ocurre cuando hay menos colisiones?", high: "¿Qué puedes afirmar cuando el medidor alcanza su tope?" };
    const s = state.settings;
    return scene(prepared === "reference" ? 4 : 6, q[prepared],
      "Adquiere de " + fmt(s.start) + " a " + fmt(s.end) + " V en pasos de " + fmt(s.step) +
      " V, con el horno a " + fmt(s.temperature) + " °C y frenado de " + fmt(s.brake) + " V." +
      (prepared === "reference" && run ? " Se superpondrá la corrida " + run.id + " que acabas de examinar." :
       reference && prepared !== "reference" ? " La referencia " + reference.id + " aparecerá superpuesta." : ""),
      "scan", "", prepared === "cold" ? "oven" : "accelerator");
  }
  if (run) {
    const measured = reference && adjacentIntervals(state.pairs, reference.id);
    if (measured && state.drops[reference.id]?.end != null) {
      const entered = (v) => v !== "" && Number.isFinite(Number(v)) && Number(v) >= 0;
      if (!adjacentIntervals(state.pairs.filter((p) => entered(p.interval)), reference.id) ||
          !entered(state.estimate) || !entered(state.uncertainty))
        return scene(5, "¿Son compatibles tus dos intervalos?", "Anota sus diferencias de voltaje en el cuaderno, estima la energía y justifica la incertidumbre con el paso, el ancho de cada valle y la dispersión.", "intervals", "Interpretar mis intervalos", "brake");
      const matches = (r, settings) => r.correction === reference.correction &&
        Object.keys(settings).every((k) => r.settings[k] === settings[k]);
      const conditions = [
        ["repeat", defaults, "¿Se repite tu medida?", "Repetir la referencia", "accelerator"],
        ["cold", {...defaults, temperature: 35}, "¿Qué ocurre cuando hay menos colisiones?", "Preparar horno frío", "oven"],
        ["high", {...defaults, end: 55}, "¿Qué puedes afirmar cuando el medidor alcanza su tope?", "Preparar voltaje alto", "accelerator"]
      ];
      for (const [mode, settings, title, label, part] of conditions) {
        if (!state.runs.some((r) => r !== reference && matches(r, settings)))
          return scene(6, title, "Tienes dos intervalos contiguos en la corrida " + reference.id +
            ". Compara con ella la próxima medición y observa dónde cambia la forma de la curva.", mode, label, part);
      }
      return scene(6, "¿Hasta dónde llega tu evidencia?", "Reúne la predicción, las separaciones y los contrastes. Cita una corrida que sostenga tu interpretación y un tramo donde deje de sostenerla.", "conclude", "Defender mi conclusión", "meter");
    }
    // Three minima of this single-channel Hg model span at least two excitation spacings.
    const narrowRange = run.settings.end - run.settings.start < 2 * 4.89;
    if (state.valleyNotes[run.id] || run.saturated.some(Boolean) || run.settings.temperature <= 35 || narrowRange)
      return scene(4, "¿Permite esta curva distinguir los valles?",
        "La corrida " + run.id + " queda en tu cuaderno. " +
        (run.saturated.some(Boolean) ? "Las marcas ▲ identifican lecturas recortadas. " :
        run.settings.temperature <= 35 ? "Con el horno frío hay pocos choques. " :
        narrowRange ? "Este barrido cubre poco voltaje para comparar tres valles consecutivos. " : "") +
        "Anota dónde pierdes la señal y contrasta con una referencia a 175 °C.", "reference", "Preparar referencia", "oven");
    if (state.drops[run.id]?.end == null)
      return scene(4, "¿Qué ocurrió con la corriente?", "Lee tu predicción junto a la curva " + run.id +
        ". Señala un tramo en el que suba el voltaje y baje la corriente. ¿Supera esa caída las fluctuaciones que mediste en el cero?", "show-curve", "", "brake");
    if (adjacentIntervals(state.pairs, run.id))
      return scene(5, "¿Son compatibles tus dos separaciones?", "Usa el paso del barrido y el ancho de los valles para defender una incertidumbre. Prepara también una referencia para probar los contrastes.", "reference", "Preparar referencia", "oven");
    return scene(5, "¿Fue una caída aislada o vuelve a ocurrir?", "Busca tres valles consecutivos. Marca el primero y el segundo, guarda el intervalo y usa el valle compartido para medir el siguiente.", "measure", "Medir la separación", "brake");
  }
  const baseline = state.series[0];
  const verified = baseline && state.series.slice(1).some((series) =>
    series.correction !== baseline.correction || Math.abs(baseline.values.reduce((sum,v) => sum + v, 0) / baseline.values.length) < 0.05);
  if (!verified)
    return scene(2, "Antes de confiar en una caída", "Desconecta el colector. Por esa entrada deberían circular cero picoamperios. ¿Qué marca tu instrumento? Mide doce veces, corrige el promedio residual y verifica el ajuste.", "open-cal", "", "meter");
  const pts = compatiblePoints(state.points, state.settings, state.correction);
  const last = pts.at(-1), first = last && pts.find((p) => p.voltage !== last.voltage);
  if (!first) return scene(3, "¿Cómo se construye una curva?", last ?
    "Has registrado " + pointLabel(last) + ". Cambia solo la aceleración y mide de nuevo para construir otro punto." :
    "Conecta el colector y elige un voltaje en la fuente aceleradora. Registra la corriente y repite a otro voltaje manteniendo horno y frenado.", "point", "Operar la fuente aceleradora", "accelerator");
  const atReference = Object.keys(defaults).every((k) => state.settings[k] === defaults[k]);
  return scene(3, "Entre tus dos lecturas", pointLabel(first) + " y " + pointLabel(last) +
    ". Ya sabes qué representa un punto. Entre estas dos lecturas, ¿qué pudo pasar inadvertido? El barrido medirá de 0 a 30 V en pasos de 0,2 V.", atReference ? "scan" : "reference", atReference ? "" : "Preparar referencia", "accelerator");
}
