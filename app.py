from __future__ import annotations

import json
from dataclasses import asdict

import numpy as np
import pandas as pd
import streamlit as st

from fh_simulator.acquisition import acquire_sweep
from fh_simulator.analysis import find_current_minima, spacing_statistics
from fh_simulator.models import ExperimentConfig
from fh_simulator.physics import collision_optical_depth, gas_number_density_m3, mean_free_path_m, mercury_saturation_pressure_pa
from fh_simulator.visuals import build_current_figure, build_pressure_figure, build_tube_svg


st.set_page_config(page_title="Franck–Hertz · Cuaderno de laboratorio", page_icon="⚛️", layout="wide")

st.markdown("""
<style>
:root{--paper:#f1f2ed;--white:#fbfcf9;--ink:#172c2b;--muted:#607371;--line:#d7dfd9;--forest:#164b45;--teal:#2a8277;--copper:#c87445;--soft:#e6ece7;--night:#102a29}
.stApp{background:var(--paper);color:var(--ink)} header[data-testid="stHeader"]{background:rgba(241,242,237,.92)}
.block-container{max-width:1380px;padding:1rem 2.1rem 4rem}
[data-testid="stSidebar"]{background:var(--night);border-right:1px solid #29413e}
[data-testid="stSidebar"] *{color:#eef3ec}[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{color:#c4d1c9}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3{color:#f4f4e9}
.masthead{display:flex;align-items:center;gap:14px;padding:0 0 1rem;border-bottom:1px solid var(--line)}
.brand-mark{width:42px;height:42px;display:grid;place-items:center;border-radius:12px;background:var(--forest);color:#f5f2e8;font:700 15px Arial;letter-spacing:-1px;box-shadow:0 5px 14px #164b452e}
.brand-name{color:var(--ink);font:700 .79rem Arial;letter-spacing:.16em}.brand-sub{margin-top:4px;color:var(--muted);font:500 .65rem Arial;letter-spacing:.13em}
.mast-meta{margin-left:auto;display:flex;gap:18px;color:var(--muted);font:700 .65rem Arial;letter-spacing:.12em}.live-dot{display:inline-block;width:7px;height:7px;margin-right:7px;border-radius:50%;background:var(--teal);box-shadow:0 0 0 4px #2a827722}
.hero{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(275px,.7fr);gap:3rem;align-items:center;padding:2.15rem 0 1.6rem}
.eyebrow{color:var(--copper);font:700 .67rem Arial;letter-spacing:.17em}.hero h1{margin:.65rem 0 .9rem;color:var(--ink);font:500 clamp(2.5rem,4.5vw,4.25rem)/.99 Georgia,serif;letter-spacing:-.045em}.hero h1 em{color:var(--forest);font-weight:500}
.hero-copy{max-width:720px;color:#516562;font:400 1rem/1.72 Arial,sans-serif}
.mission{position:relative;overflow:hidden;padding:1.35rem 1.5rem 1.25rem;border:1px solid #cdd8d1;border-radius:4px 18px 18px;background:var(--soft)}.mission:after{content:'FH';position:absolute;right:13px;bottom:-31px;color:#164b450e;font:700 8rem Georgia;letter-spacing:-.12em}
.mission-kicker{color:var(--forest);font:700 .64rem Arial;letter-spacing:.15em}.mission h2{position:relative;z-index:1;margin:.75rem 0 .45rem;color:var(--ink);font:500 1.28rem/1.25 Georgia,serif}.mission p{position:relative;z-index:1;margin:0;color:#586b67;font:.86rem/1.6 Arial}.mission-foot{position:relative;z-index:1;display:flex;justify-content:space-between;margin-top:1.1rem;padding-top:.8rem;border-top:1px solid #cbd6cf;color:#6c7b76;font:700 .62rem Arial;letter-spacing:.1em}
.action-note{color:#61726e;font:.78rem/1.5 Arial}.action-note b{color:var(--ink)}
[data-testid="stButton"] button[kind="primary"]{min-height:48px;border:0;border-radius:8px;background:var(--forest);color:#fffdf5;font:700 .72rem Arial;letter-spacing:.08em;box-shadow:0 5px 15px #164b452c;transition:all .15s}
[data-testid="stButton"] button[kind="primary"]:hover{background:#21675e;transform:translateY(-1px)}
.readout{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid #cbd5cf;border-bottom:1px solid #cbd5cf;background:#fbfcf982}
.readout-cell{min-height:72px;padding:14px 18px 12px;border-right:1px solid #dce2dc}.readout-cell:last-child{border-right:0}.readout-label{color:#6d7d77;font:700 .6rem Arial;letter-spacing:.14em}.readout-value{margin-top:7px;color:var(--ink);font:600 1.02rem Arial;font-variant-numeric:tabular-nums}.readout-note{margin-top:4px;color:#72817c;font:.68rem Arial}
[data-testid="stRadio"]>label{display:none}[data-testid="stRadio"] [role="radiogroup"]{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
[data-testid="stRadio"] [role="radio"]{min-height:52px;display:flex;align-items:center;padding:0 18px;border:1px solid #d4ddd6;border-radius:10px;background:#fafbf8;color:#526662;font:700 .74rem Arial;letter-spacing:.035em;transition:all .15s}
[data-testid="stRadio"] [role="radio"]:hover{border-color:#8da9a0;background:#f7faf6}[data-testid="stRadio"] [role="radio"][aria-checked="true"]{border-color:var(--forest);background:var(--forest);color:#f5f4e9;box-shadow:0 4px 12px #164b451f}[data-testid="stRadio"] [role="radio"]>div:first-child{display:none}
.stage-heading{display:flex;gap:16px;align-items:flex-start;margin:1.65rem 0 1.1rem}.stage-number{flex:0 0 42px;height:42px;display:grid;place-items:center;border:1px solid #c7d3cc;border-radius:50%;color:var(--copper);font:700 .75rem Arial}.stage-kicker{color:var(--copper);font:700 .62rem Arial;letter-spacing:.16em}.stage-title{margin:.37rem 0 .3rem;color:var(--ink);font:500 1.72rem/1.12 Georgia,serif;letter-spacing:-.025em}.stage-desc{max-width:850px;margin:0;color:#62736f;font:.87rem/1.55 Arial}
.story-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:.8rem}.story-card{min-height:116px;padding:1rem 1.1rem;border-top:2px solid #9ab4a9;background:#fbfcf9b0}.story-card .n{color:var(--copper);font:700 .63rem Arial;letter-spacing:.12em}.story-card h3{margin:.6rem 0 .32rem;color:var(--ink);font:500 1.04rem Georgia,serif}.story-card p{margin:0;color:#697973;font:.75rem/1.45 Arial}
.panel{padding:1.1rem 1.2rem;border:1px solid #d9e0da;border-radius:12px;background:var(--white);box-shadow:0 6px 20px #223b5209}.panel-kicker{color:#73837c;font:700 .6rem Arial;letter-spacing:.13em}.panel-title{margin:.45rem 0 .35rem;color:var(--ink);font:500 1.18rem Georgia,serif}.panel-copy{margin:0;color:#62736f;font:.82rem/1.55 Arial}
.status-banner{margin:.55rem 0 .8rem;padding:.82rem 1rem;border-left:3px solid var(--copper);border-radius:0 8px 8px 0;background:#f7e9df;color:#754d36;font:.8rem/1.45 Arial}
.result-card{min-height:125px;padding:1.05rem 1.1rem;border:1px solid #d9e0da;border-radius:12px;background:var(--white)}.result-label{color:#71817b;font:700 .61rem Arial;letter-spacing:.12em}.result-value{margin:.7rem 0 .3rem;color:var(--forest);font:500 1.9rem Georgia,serif;font-variant-numeric:tabular-nums}.result-note{color:#74817c;font:.71rem/1.4 Arial}
.journal{margin-top:1.25rem;padding:1.15rem 1.3rem;border:1px solid #d9e0da;border-radius:12px;background:#e8ede8}.journal h3{margin:.35rem 0;color:var(--ink);font:500 1.25rem Georgia,serif}.journal p{margin:0 0 .7rem;color:#687771;font:.8rem/1.5 Arial}
[data-testid="stExpander"]{border:1px solid #d6dfd8;border-radius:10px;background:#fbfcf9a8}[data-testid="stExpander"] summary{color:var(--forest);font-weight:650}
[data-testid="stMetric"]{padding:.8rem;border:1px solid #dbe2dc;border-radius:10px;background:#fbfcf9}[data-testid="stMetricLabel"] p{color:#74817c;font-size:.7rem}[data-testid="stMetricValue"]{color:var(--forest);font-family:Georgia,serif}
.footer-note{margin-top:2.2rem;padding-top:.9rem;border-top:1px solid var(--line);color:#7a8781;font:.7rem/1.5 Arial}
@media(max-width:850px){.block-container{padding:.8rem 1rem 2.5rem}.hero{grid-template-columns:1fr;gap:1.1rem;padding:1.5rem 0 1rem}.readout{grid-template-columns:repeat(2,1fr)}.readout-cell:nth-child(2){border-right:0}.readout-cell:nth-child(-n+2){border-bottom:1px solid #dce2dc}.story-grid{grid-template-columns:1fr}.mast-meta{gap:8px;font-size:.55rem}[data-testid="stRadio"] [role="radiogroup"]{gap:6px}[data-testid="stRadio"] [role="radio"]{padding:0 8px;font-size:.64rem}}
</style>
""", unsafe_allow_html=True)


def stage_heading(number: str, kicker: str, title: str, description: str) -> None:
    st.markdown(
        f'<div class="stage-heading"><div class="stage-number">{number}</div><div><div class="stage-kicker">{kicker}</div>'
        f'<div class="stage-title">{title}</div><p class="stage-desc">{description}</p></div></div>',
        unsafe_allow_html=True,
    )


with st.sidebar:
    st.markdown('<div class="eyebrow" style="color:#d59365">PANEL DE CONTROL · Hg</div>', unsafe_allow_html=True)
    st.markdown("## Ajusta el montaje")
    st.caption("Los controles se aplican en la siguiente adquisición.")
    st.markdown("### Régimen del vapor")
    temperature_c = st.slider("Temperatura del horno · °C", 25.0, 220.0, 170.0, 1.0)
    retarding_v = st.slider("Potencial de frenado · V", 0.0, 5.0, 1.5, 0.1)
    st.markdown("### Barrido de aceleración")
    scan_end_v = st.slider("Voltaje final · V", 12.0, 55.0, 30.0, 0.5)
    scan_step_v = st.select_slider("Resolución de barrido · V", options=[0.10, 0.20, 0.25, 0.50], value=0.25)
    with st.expander("Instrumento y calibración"):
        beam_current_na = st.slider("Corriente de emisión · nA", 20.0, 120.0, 80.0, 1.0)
        accel_zero_error = st.slider("Cero del acelerador · V", -1.0, 1.0, 0.0, 0.05)
        retarding_zero_error = st.slider("Cero del frenado · V", -0.5, 0.5, 0.0, 0.05)
        noise_floor_na = st.slider("Ruido de entrada RMS · nA", 0.0, 2.0, 0.35, 0.05)
        saturation_na = st.slider("Rango del amperímetro · nA", 15.0, 150.0, 100.0, 1.0)
        discharge_onset_v = st.slider("Inicio de proxy de descarga · V", 25.0, 55.0, 38.0, 0.5)
        sigma_scale = st.slider("Sección eficaz efectiva · 10⁻²¹ m²", 0.2, 3.0, 1.0, 0.1,
                                help="Parámetro del modelo reducido; no es una medida de Hg.")
        seed = st.number_input("Semilla reproducible", min_value=0, max_value=2_147_483_647, value=2026, step=1)
    st.markdown('<div class="footer-note" style="border-color:#29413e;color:#b8c7bf">Cada corrida conserva semilla y condiciones instrumentales.</div>', unsafe_allow_html=True)


config = ExperimentConfig(
    temperature_c=temperature_c, retarding_voltage_v=retarding_v,
    beam_current_na=beam_current_na, effective_cross_section_m2=sigma_scale * 1e-21,
    acceleration_zero_error_v=accel_zero_error, retarding_zero_error_v=retarding_zero_error,
    noise_floor_na=noise_floor_na, saturation_na=saturation_na, discharge_onset_v=discharge_onset_v,
)
voltages = np.arange(0.0, scan_end_v + 1e-9, scan_step_v)
if not np.isclose(voltages[-1], scan_end_v):
    voltages = np.append(voltages, scan_end_v)

st.markdown(
    '<div class="masthead"><div class="brand-mark">FH</div><div><div class="brand-name">FRANCK–HERTZ</div>'
    '<div class="brand-sub">CUADERNO DE INVESTIGACIÓN · FÍSICA MODERNA</div></div>'
    '<div class="mast-meta"><span>LABORATORIO VIRTUAL</span><span><i class="live-dot"></i>EN LÍNEA</span></div></div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<section class="hero"><div><div class="eyebrow">EXPERIMENTO 01 &nbsp; / &nbsp; MERCURIO</div>'
    '<h1>La corriente cae.<br><em>¿Qué pasó con el electrón?</em></h1>'
    '<div class="hero-copy">En el tubo, los electrones ganan energía mientras atraviesan vapor de mercurio. '
    'El colector registra una señal eléctrica; los choques dentro del tubo quedan fuera de la vista. '
    'La forma de la curva será nuestra evidencia.</div></div>'
    '<aside class="mission"><div class="mission-kicker">MISIÓN DE ESTA CORRIDA</div>'
    '<h2>Reconstruye la historia a partir de los valles.</h2>'
    '<p>Mide la separación que se repite, modifica una condición y registra qué cambia en la señal.</p>'
    '<div class="mission-foot"><span>OBSERVABLE</span><span>VOLTAJE DEL COLECTOR</span></div></aside></section>',
    unsafe_allow_html=True,
)
action_note, action_button = st.columns([1.4, 0.75], gap="large", vertical_alignment="center")
with action_note:
    st.markdown('<div class="action-note"><b>Antes de medir</b> · Ajusta el horno y la barrera de frenado en el panel. La señal se adquiere al iniciar una corrida.</div>', unsafe_allow_html=True)
with action_button:
    acquire_clicked = st.button("ADQUIRIR NUEVA CORRIDA  ↗", type="primary", width="stretch")

if acquire_clicked or "acquired_data" not in st.session_state:
    st.session_state.pop("manual_v1", None)
    st.session_state.pop("manual_v2", None)
    st.session_state.manual_pairs = []
    st.session_state.acquired_data = acquire_sweep(voltages, config, int(seed))
    st.session_state.acquired_config = config
    st.session_state.acquired_scan = {"start_v": 0.0, "end_v": float(scan_end_v), "step_v": float(scan_step_v), "seed": int(seed)}
    settings = asdict(config)
    settings.pop("excitation_energy_ev", None)
    st.session_state.acquired_settings_json = json.dumps(settings, ensure_ascii=False, sort_keys=True)
    st.session_state.run_number = int(st.session_state.get("run_number", 0)) + 1
    if acquire_clicked:
        st.session_state.journey_stage = "02 · Observar"

data: pd.DataFrame = st.session_state.acquired_data
acquired_config: ExperimentConfig = st.session_state.acquired_config
acquired_scan = st.session_state.acquired_scan
run_number = int(st.session_state.get("run_number", 1))
settings_changed = (
    config != acquired_config
    or float(scan_end_v) != acquired_scan["end_v"]
    or float(scan_step_v) != acquired_scan["step_v"]
    or int(seed) != acquired_scan["seed"]
)
pressure_pa = mercury_saturation_pressure_pa(temperature_c)
density = gas_number_density_m3(temperature_c)
active_tau = collision_optical_depth(config)
active_mfp_mm = mean_free_path_m(config) * 1e3
status = "LISTA PARA MEDIR" if settings_changed else f"CORRIDA {run_number:02d} · REGISTRADA"
st.markdown(
    f'<div class="readout"><div class="readout-cell"><div class="readout-label">HORNO · Hg</div><div class="readout-value">{temperature_c:.0f} °C</div><div class="readout-note">p ≈ {pressure_pa:.3g} Pa</div></div>'
    f'<div class="readout-cell"><div class="readout-label">RETARDO</div><div class="readout-value">{retarding_v:.1f} V</div><div class="readout-note">barrera de colector</div></div>'
    f'<div class="readout-cell"><div class="readout-label">OPACIDAD DE COLISIÓN</div><div class="readout-value">τ = {active_tau:.2f}</div><div class="readout-note">λ efectiva {active_mfp_mm:.2f} mm</div></div>'
    f'<div class="readout-cell"><div class="readout-label">ESTADO</div><div class="readout-value" style="font-size:.86rem">{status}</div><div class="readout-note">semilla {int(seed)} · {len(data)} puntos</div></div></div>',
    unsafe_allow_html=True,
)
if settings_changed:
    st.markdown('<div class="status-banner">Hay controles pendientes de aplicar. Adquiere una nueva corrida antes de comparar el montaje con la señal guardada.</div>', unsafe_allow_html=True)
if np.any(data["saturado"]):
    st.markdown('<div class="status-banner">El amperímetro alcanzó el límite de escala. Las lecturas saturadas están marcadas y se excluyen del análisis automático.</div>', unsafe_allow_html=True)
if scan_end_v >= discharge_onset_v:
    st.markdown('<div class="status-banner">El barrido entra en la región de la proxy de descarga; el exceso de corriente representa degradación instrumental cualitativa.</div>', unsafe_allow_html=True)
if active_tau < 0.03:
    st.markdown('<div class="status-banner">La densidad de vapor es baja para el modelo: se esperan pocas colisiones excitadoras y los valles pueden perder visibilidad.</div>', unsafe_allow_html=True)

st.session_state.setdefault("journey_stage", "01 · Preparar")
st.markdown('<div class="eyebrow" style="margin:1.3rem 0 .55rem">RECORRIDO DE INVESTIGACIÓN</div>', unsafe_allow_html=True)
st.radio("Etapas de la investigación", ["01 · Preparar", "02 · Observar", "03 · Inferir"], horizontal=True, label_visibility="collapsed", key="journey_stage")
minima = find_current_minima(data)
stage = st.session_state.journey_stage

if stage == "01 · Preparar":
    stage_heading("01", "PREPARAR EL MONTAJE", "Define las condiciones del encuentro", "La temperatura fija la densidad del vapor; el potencial de frenado selecciona qué electrones alcanzan el colector. Sigue el recorrido antes de adquirir.")
    st.markdown('<div class="panel-kicker" style="margin:0 0 .45rem 2px">ESQUEMA DEL INSTRUMENTO · RESPONDE A LOS CONTROLES</div>', unsafe_allow_html=True)
    st.markdown(build_tube_svg(config), unsafe_allow_html=True)
    st.markdown(
        '<div class="story-grid">'
        '<article class="story-card"><div class="n">01 / EMITIR</div><h3>El cátodo libera electrones</h3><p>La emisión alimenta el haz; el modelo integra una distribución de energía inicial.</p></article>'
        '<article class="story-card"><div class="n">02 / ACELERAR</div><h3>El campo entrega energía</h3><p>Al aumentar el voltaje, cambia la energía disponible antes de cada encuentro con el vapor.</p></article>'
        '<article class="story-card"><div class="n">03 / SELECCIONAR</div><h3>La rejilla filtra el haz</h3><p>Tras una colisión, solo los electrones que superan el retardo llegan al colector.</p></article></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="footer-note">SIGUIENTE · Barre el voltaje acelerador y observa si la corriente deja una secuencia de valles.</div>', unsafe_allow_html=True)

elif stage == "02 · Observar":
    stage_heading("02", "OBSERVAR LA SEÑAL", "El colector registra lo que sobrevive", "Cada punto corresponde a una lectura del amperímetro durante la barrida. Usa el cursor para leer coordenadas y conserva la corrida cruda.")
    show_reference = st.checkbox("Superponer el transporte calculado antes del instrumento", value=False)
    chart = build_current_figure(data, acquired_config, show_reference=show_reference, minima=minima)
    with st.container(border=True):
        st.plotly_chart(chart, width="stretch", config={"displaylogo": False, "scrollZoom": True})
    st.markdown(
        f'<div class="readout"><div class="readout-cell"><div class="readout-label">BARRIDO GUARDADO</div><div class="readout-value">{acquired_scan["start_v"]:.1f}–{acquired_scan["end_v"]:.1f} V</div></div>'
        f'<div class="readout-cell"><div class="readout-label">PASO NOMINAL</div><div class="readout-value">{acquired_scan["step_v"]:.2f} V</div></div>'
        f'<div class="readout-cell"><div class="readout-label">VALLES CANDIDATOS</div><div class="readout-value">{len(minima)}</div></div>'
        f'<div class="readout-cell"><div class="readout-label">PUNTOS SATURADOS</div><div class="readout-value">{int(data["saturado"].sum())}</div></div></div>',
        unsafe_allow_html=True,
    )
    st.write("")
    st.download_button("EXPORTAR DATOS CRUDOS · CSV", data=data.to_csv(index=False, float_format="%.8g").encode("utf-8"), file_name=f"franck_hertz_corrida_{run_number:02d}.csv", mime="text/csv", type="primary")
    with st.expander("Abrir la libreta de datos crudos"):
        st.dataframe(data, width="stretch", hide_index=True)

else:
    stage_heading("03", "INTERPRETAR LA EVIDENCIA", "¿Qué intervalo resiste la repetición?", "Compara valles consecutivos, contrasta la lectura automática con tu medición manual y anota qué depende de las condiciones instrumentales.")
    manual_col, stats_col = st.columns([1, 1], gap="large")
    with manual_col:
        st.markdown('<div class="panel"><div class="panel-kicker">LECTURA CON CURSOR</div><div class="panel-title">Mide dos valles</div><p class="panel-copy">Lee el voltaje de cada valle en la gráfica e ingrésalo aquí.</p></div>', unsafe_allow_html=True)
        left_input, right_input = st.columns(2)
        with left_input:
            manual_v1 = st.number_input("Mínimo 1 · V", min_value=0.0, max_value=float(data["V_acelerador_set_V"].max()), value=None, step=0.05, placeholder="V₁", key="manual_v1")
        with right_input:
            manual_v2 = st.number_input("Mínimo 2 · V", min_value=0.0, max_value=float(data["V_acelerador_set_V"].max()), value=None, step=0.05, placeholder="V₂", key="manual_v2")
        manual_ready = manual_v1 is not None and manual_v2 is not None and manual_v2 > manual_v1
        manual_delta = manual_v2 - manual_v1 if manual_ready else None
        manual_display = f"{manual_delta:.3f} V" if manual_ready else "—"
        st.markdown(f'<div class="result-card"><div class="result-label">SEPARACIÓN DE TU LECTURA</div><div class="result-value">{manual_display}</div><div class="result-note">Incertidumbre de muestreo: {scan_step_v / np.sqrt(6):.3f} V; no incluye error de cero ni ambigüedad del valle.</div></div>', unsafe_allow_html=True)
        add_manual = st.button("Guardar esta medición", disabled=not manual_ready)
        if add_manual and manual_ready:
            st.session_state.setdefault("manual_pairs", []).append({"V_minimo_1_V": float(manual_v1), "V_minimo_2_V": float(manual_v2), "separacion_DeltaV_V": float(manual_delta), "incertidumbre_estandar_V": float(scan_step_v / np.sqrt(6))})
        if st.session_state.get("manual_pairs"):
            manual_table = pd.DataFrame(st.session_state.manual_pairs)
            st.dataframe(manual_table, width="stretch", hide_index=True)
            st.download_button("Exportar mediciones manuales", manual_table.to_csv(index=False).encode("utf-8"), "mediciones_manuales.csv", "text/csv")

    with stats_col:
        st.markdown('<div class="panel"><div class="panel-kicker">BÚSQUEDA ESTADÍSTICA</div><div class="panel-title">Candidatos en la corrida</div><p class="panel-copy">El algoritmo propone valles en lecturas no saturadas; inspecciona la gráfica antes de aceptar el conjunto.</p></div>', unsafe_allow_html=True)
        if len(minima) >= 2:
            stats = spacing_statistics(minima["V_minimo_V"].to_numpy())
            stat_a, stat_b = st.columns(2)
            with stat_a:
                st.markdown(f'<div class="result-card"><div class="result-label">MEDIA DE SEPARACIÓN</div><div class="result-value">{stats["mean_v"]:.3f} V</div><div class="result-note">{stats["n"]} intervalos consecutivos</div></div>', unsafe_allow_html=True)
            with stat_b:
                st.markdown(f'<div class="result-card"><div class="result-label">ERROR ESTÁNDAR</div><div class="result-value">{stats["sem_v"]:.3f} V</div><div class="result-note">s = {stats["std_v"]:.3f} V entre intervalos</div></div>', unsafe_allow_html=True)
            st.dataframe(minima, width="stretch", hide_index=True)
            st.download_button("Exportar valles candidatos", minima.to_csv(index=False).encode("utf-8"), "valles_candidatos.csv", "text/csv")
        else:
            st.markdown('<div class="status-banner">Esta corrida no tiene dos valles confiables. Revisa temperatura, escala del amperímetro y ruido; luego vuelve a adquirir.</div>', unsafe_allow_html=True)

    st.markdown('<div class="journal"><div class="panel-kicker">CUADERNO DE CAMPO</div><h3>Escribe una conclusión provisional</h3><p>¿Qué observación respalda tu interpretación? ¿Qué cambio experimental podría ponerla en duda?</p></div>', unsafe_allow_html=True)
    st.text_area("Nota de interpretación", placeholder="Describe la regularidad observada y la evidencia que la sostiene…", label_visibility="collapsed", key="lab_note")
    with st.expander("Modelo, calibración y límites de esta corrida"):
        st.markdown(r"""
        El motor integra determinísticamente una distribución de energía inicial y una probabilidad de colisión por tramo, \(p=1-\exp(-n\sigma\Delta z)\). Una colisión excitadora resta un umbral efectivo; el colector registra la fracción que supera el potencial de frenado.

        La presión de vapor de Hg se obtiene con una correlación Antoine y gas ideal. La señal añade ruido RMS equivalente y de disparo, cuantización, recorte por saturación y una proxy exponencial de descarga. La proxy no resuelve la física de plasma.

        El modelo agrupa niveles excitados en una transición, usa una sección eficaz efectiva ajustable y no incluye dispersión angular detallada, colisiones elásticas, carga espacial ni gradientes térmicos. Los parámetros efectivos permiten explorar dependencias, no calibrar un tubo real.
        """)
        st.plotly_chart(build_pressure_figure(temperature_c), width="stretch", config={"displayModeBar": False})
        st.json(json.loads(st.session_state.acquired_settings_json), expanded=False)

st.markdown('<div class="footer-note">FRANCK–HERTZ / LAB NOTE 01 · Las lecturas pertenecen a la corrida guardada. La semilla repite el ruido y las aproximaciones están documentadas.</div>', unsafe_allow_html=True)

