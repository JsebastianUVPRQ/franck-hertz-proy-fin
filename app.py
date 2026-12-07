from pathlib import Path
import secrets

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from instrument import decimal, sweep_chart, tube_diagram
from physics import Settings, acquire, fit_minima, zero_reading


st.set_page_config(page_title="Franck–Hertz · Laboratorio", page_icon="⚛", layout="wide")
ROOT = Path(__file__).resolve().parent
st.html(ROOT / "style.css")
ss = st.session_state


def new_seed():
    return secrets.randbits(32)


def reset_readers():
    run = ss.runs[ss.run_selector]
    ss.cursor_a = float(run.volts[len(run.volts) // 4])
    ss.cursor_b = float(run.volts[len(run.volts) // 2])
    ss.order = max((m["order"] for m in ss.marks[ss.run_selector]), default=0) + 1
    ss.compare_id = -1
    ss.mark_feedback = ""


if "runs" not in ss:
    ss.offset = np.random.default_rng().uniform(1.8, 3.8)
    ss.zero, ss.zero_error, ss.calibrated = 0., 0., False
    ss.runs = {0: acquire(Settings(), 0., 0., False, 1925)}
    ss.marks = {0: []}
    ss.run_selector = 0
    reset_readers()


def run_name(run_id):
    return "Referencia de ejemplo" if run_id == 0 else f"Barrido {run_id:02d}"


def calibrate():
    ss.zero, ss.zero_error = zero_reading(ss.offset, ss.integration, new_seed())
    ss.calibrated = True


def save_sweep(settings):
    run_id = max(ss.runs) + 1
    ss.runs[run_id] = acquire(settings, ss.offset, ss.zero, ss.calibrated, new_seed())
    ss.marks[run_id] = []
    previous = ss.run_selector
    ss.run_selector = run_id
    reset_readers()
    if previous != 0:
        ss.compare_id = previous


def snap_cursor(which):
    volts = ss.runs[ss.run_selector].volts
    ss[which] = float(volts[np.argmin(np.abs(volts - ss[which]))])


def select_point():
    points = ss.get("signal_plot", {}).get("selection", {}).get("points", [])
    if not points:
        return
    point = points[-1]
    if point.get("curve_number", point.get("curveNumber", 0)) == 0 and "x" in point:
        which = "cursor_a" if ss.target == "A" else "cursor_b"
        ss[which] = float(point["x"])
        snap_cursor(which)


def save_mark():
    run = ss.runs[ss.run_selector]
    marks = ss.marks[ss.run_selector]
    idx = int(np.argmin(np.abs(run.volts - ss.cursor_a)))
    order = int(ss.order)
    voltage = float(run.volts[idx])
    if run.clipped[idx] or run.discharge[idx]:
        ss.mark_feedback = "El punto está en descarga o fuera de escala. Elige otro mínimo."
    elif any(m["order"] == order or m["index"] == idx for m in marks):
        ss.mark_feedback = "Este punto o este orden ya está registrado."
    elif any((order - m["order"]) * (voltage - m["volts"]) <= 0 for m in marks):
        ss.mark_feedback = "El orden debe aumentar con la tensión del mínimo."
    else:
        uncertainty = np.hypot(ss.read_error, run.settings.step_v / np.sqrt(12))
        marks.append(dict(order=order, index=idx, volts=voltage, uncertainty=float(uncertainty)))
        ss.order = max(m["order"] for m in marks) + 1
        ss.mark_feedback = ""


def remove_mark(run_id, order):
    ss.marks[run_id] = [m for m in ss.marks[run_id] if m["order"] != order]
    ss.order = max((m["order"] for m in ss.marks[run_id]), default=0) + 1
    ss.mark_feedback = ""


def section(title, subtitle=""):
    st.html(f'<div class="fh-panel-title">{title}</div><p class="fh-panel-sub">{subtitle}</p>')


def data_table(run, run_id):
    s = run.settings
    return pd.DataFrame({
        "barrido": run_id, "V_a_V": run.volts, "I_cruda_pA": run.raw_pa,
        "I_corregida_pA": np.round(run.current_pa, 5), "fuera_de_escala": run.clipped,
        "descarga": run.discharge, "T_horno_C": s.temperature_c, "V_frenado_V": s.retard_v,
        "paso_V": s.step_v, "integracion_ms": s.integration_ms, "cero_pA": run.zero_pa,
        "calibrado": run.calibrated, "semilla_ruido": run.seed,
    })


def controls():
    section("Controles del tubo", "Condiciones para el próximo barrido.")
    temperature = st.slider("Temperatura del horno", 30, 200, 165, 1, format="%d °C")
    retard = st.slider("Tensión de frenado", 0., 4., 1.5, .1, format="%.1f V")
    end = st.slider("Tensión de aceleración", 2, 60, 30, 1, format="%d V",
                    help="Tensión aplicada al esquema y límite superior del barrido desde 0 V.")
    with st.expander("Resolución e integración"):
        left, right = st.columns(2)
        step = left.selectbox("Paso (V)", [.1, .2, .5, 1.], index=1, format_func=lambda n: decimal(n))
        integration = right.selectbox("Integración (ms)", [10, 20, 50, 100], index=1, key="integration")
    st.button("Medir cero", icon=":material/adjust:", on_click=calibrate,
              help="Interrumpe la emisión, promedia 32 lecturas y restablece la fuente.", width="stretch")
    status = (f"Cero medido · {decimal(ss.zero, 2)} ± {decimal(ss.zero_error, 2)} pA"
              if ss.calibrated else "Cero del picoamperímetro pendiente")
    st.caption(status)
    settings = Settings(temperature, retard, end, step, integration)
    if st.button("Adquirir barrido", icon=":material/play_arrow:", type="primary", width="stretch"):
        save_sweep(settings)
    st.caption(f"De 0 a {end} V · {round(end / step) + 1} lecturas")
    return settings


def instrument_panel(prepared):
    run_ids = list(reversed(ss.runs))
    section("Corriente colectora", "Señal registrada por el picoamperímetro")
    lcol, rcol = st.columns(2)
    active_id = lcol.selectbox("Barrido de trabajo", run_ids, format_func=run_name,
                               key="run_selector", on_change=reset_readers)
    comparison_id = rcol.selectbox("Superponer", [-1] + [i for i in run_ids if i != active_id],
                                   format_func=lambda n: "Ninguno" if n == -1 else run_name(n), key="compare_id")
    run = ss.runs[active_id]
    s = run.settings
    zero_label = " · Cero corregido" if run.calibrated else (" · Sin calibrar" if active_id else "")
    st.html(f'<div class="fh-meta">{s.temperature_c} °C &nbsp;·&nbsp; Frenado {decimal(s.retard_v)} V &nbsp;·&nbsp; Paso {decimal(s.step_v)} V &nbsp;·&nbsp; {len(run.volts)} puntos{zero_label}</div>')
    if s != prepared:
        st.caption("El tubo muestra los ajustes nuevos. La gráfica conserva las condiciones del barrido seleccionado.")
    comp = (run_name(comparison_id), ss.runs[comparison_id]) if comparison_id in ss.runs else None
    cursors = [("A", ss.cursor_a), ("B", ss.cursor_b)]
    chart = sweep_chart(run, run_name(active_id), comp, cursors, ss.marks[active_id])
    st.plotly_chart(chart, theme=None, key="signal_plot", on_select=select_point,
                    selection_mode="points", config={"displaylogo":False,"scrollZoom":False,"displayModeBar":"hover"},
                    alt="Corriente colectora frente al voltaje acelerador. Los cursores también se ajustan con el teclado.")
    if run.clipped.any():
        first = np.flatnonzero(run.clipped)[0]
        st.warning(f"Fondo de escala desde {decimal(run.volts[first])} V. Las lecturas recortadas están señaladas con ×.")
    if active_id == 0:
        st.caption("El barrido de ejemplo permite ensayar la lectura. Adquiere uno propio para registrar mínimos.")
    with st.expander("Cursores de lectura", expanded=True):
        c1, c2, c3 = st.columns([1, 1, 1.2])
        for col, label, key in [(c1, "Cursor A (V)", "cursor_a"), (c2, "Cursor B (V)", "cursor_b")]:
            col.number_input(label, min_value=0., max_value=float(run.volts[-1]), step=s.step_v,
                             format="%.2f", key=key, on_change=snap_cursor, args=(key,))
        c3.radio("Clic en la curva mueve", ["A", "B"], horizontal=True, key="target")
        ia = run.current_pa[np.argmin(abs(run.volts - ss.cursor_a))]
        ib = run.current_pa[np.argmin(abs(run.volts - ss.cursor_b))]
        st.html(f'<div class="fh-values"><span>Lectura A<b>{decimal(ia)} pA</b></span><span>Lectura B<b>{decimal(ib)} pA</b></span><span>Separación |ΔV|<b>{decimal(abs(ss.cursor_b-ss.cursor_a), 2)} V</b></span></div>')
    return active_id


def notebook(active_id):
    run = ss.runs[active_id]
    section("Cuaderno de medición", f"{run_name(active_id)} · Selección de mínimos, ajuste y datos crudos.")
    if active_id == 0:
        st.info("Adquiere un barrido en la mesa experimental para abrir su registro de mínimos.")
    else:
        with st.container(key="analysis-panel"):
            section("Registrar un mínimo", f"El cursor A está en {decimal(ss.cursor_a, 2)} V. Sitúalo sobre un mínimo en la mesa experimental.")
            a, b = st.columns(2)
            a.number_input("Orden del mínimo", min_value=1, step=1, key="order",
                           help="Deja un salto en el orden si omites un mínimo intermedio.")
            b.number_input("Incertidumbre de localización (V)", 0., 5., .15, .05, key="read_error",
                           help="Incertidumbre estándar que asignas al centro del mínimo. Se combina con el paso del barrido.")
            st.button("Registrar posición de A", on_click=save_mark, icon=":material/add_location_alt:")
            if ss.mark_feedback:
                st.warning(ss.mark_feedback)
    marks = sorted(ss.marks[active_id], key=lambda m: m["order"])
    if marks:
        mark_table = pd.DataFrame([{"n":m["order"], "V_n_V":m["volts"], "u_V":round(m["uncertainty"], 5)} for m in marks])
        st.dataframe(mark_table, hide_index=True)
        a, b = st.columns(2, vertical_alignment="bottom")
        to_remove = a.selectbox("Marca que deseas retirar", [m["order"] for m in marks],
                                format_func=lambda n: f"Mínimo {n}", key=f"remove_{active_id}")
        b.button("Retirar marca", on_click=remove_mark, args=(active_id, to_remove))
        st.download_button("Exportar marcas (CSV)", mark_table.to_csv(index=False), f"minimos_{active_id:02d}.csv",
                           "text/csv", on_click="ignore")
    if len(marks) >= 3:
        intercept, slope, error, residuals, chi2 = fit_minima(marks)
        section("Ajuste de las posiciones", "Modelo lineal ponderado por la incertidumbre de cada mínimo.")
        a, b, c = st.columns(3)
        a.metric("Pendiente ΔV", f"{decimal(slope, 2)} ± {decimal(error, 2)} V")
        b.metric("Intercepto", f"{decimal(intercept, 2)} V")
        c.metric("χ² / grados de libertad", f"{decimal(chi2, 2)} / {len(marks)-2}")
        fig = go.Figure(go.Scatter(x=[m["order"] for m in marks], y=residuals, mode="markers",
                                   error_y=dict(array=[m["uncertainty"] for m in marks], visible=True),
                                   marker=dict(color="#09756a", size=8)))
        fig.add_hline(y=0, line_color="#667c73", line_dash="dot")
        fig.update_layout(height=230, margin=dict(l=10,r=10,t=10,b=10), xaxis_title="Orden del mínimo",
                          yaxis_title="Residuo (V)", xaxis_dtick=1, showlegend=False)
        st.plotly_chart(fig, key="residuals", config={"displaylogo":False})
        st.caption("Usa la pendiente para expresar la energía transferida. Examina los residuos y repite el barrido para contrastar tu incertidumbre.")
    elif active_id != 0:
        st.caption(f"El ajuste se habilita con tres mínimos marcados. Registrados: {len(marks)}.")
    with st.expander("Datos crudos y condiciones de adquisición"):
        frame = data_table(run, active_id)
        st.dataframe(frame, hide_index=True, height=255)
        st.download_button("Descargar barrido (CSV)", frame.to_csv(index=False), f"franck_hertz_{active_id:02d}.csv",
                           "text/csv", icon=":material/download:", on_click="ignore")
    st.caption("Los registros permanecen en esta sesión. El CSV conserva las lecturas y las condiciones de adquisición.")


st.html("""
<div class="fh-mast"><div class="fh-brand"><i aria-hidden="true">φ</i>Laboratorio de física moderna</div><div class="fh-course">Física Fundamental V</div></div>
<div class="fh-hero"><h1>Franck–Hertz</h1><p>¿Por qué cae la corriente colectora al aumentar la tensión que acelera los electrones?</p></div>
""")
mesa, notas, teoria = st.tabs(["Mesa experimental", "Cuaderno", "Fundamentos"])
with mesa, st.container(key="bench-grid"):
    with st.container(key="instrument-controls"):
        settings = controls()
    st.html(tube_diagram(settings))
    with st.container(key="acquisition-plot"):
        active_id = instrument_panel(settings)
with notas:
    notebook(active_id)
with teoria:
    st.markdown((ROOT / "fundamentos.md").read_text(encoding="utf-8"))
