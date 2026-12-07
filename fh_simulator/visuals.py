"""Figuras Plotly del tubo, la adquisición y el régimen térmico."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .models import ExperimentConfig
from .physics import (
    collision_optical_depth,
    ideal_collector_current_na,
    mercury_saturation_pressure_pa,
)


def build_tube_svg(config: ExperimentConfig) -> str:
    """Esquema editorial del tubo, escalable y reactivo al régimen de gas."""
    tau = collision_optical_depth(config)
    pressure = mercury_saturation_pressure_pa(config.temperature_c)
    glow = min(0.62, 0.18 + 0.12 * np.log1p(tau))
    mesh_lines = "".join(f'<path d="M{x} 83V219"/>' for x in range(650, 689, 7))
    collision_marks = "".join(
        f'<g transform="translate({x} {y})"><circle r="10" fill="#d58a54" opacity=".12"/>'
        f'<path d="M-4 0H4M0-4V4" stroke="#c87445" stroke-width="1.5"/></g>'
        for x, y in [(355, 133), (438, 174), (518, 123), (578, 179)][: min(4, max(0, round(tau * 1.4)))]
    )
    return f'''<div style="width:100%;overflow:hidden;border:1px solid #d7dfd9;border-radius:14px;background:#fbfcf9;box-shadow:0 6px 20px #223b5209">
    <svg viewBox="0 0 1000 310" role="img" aria-label="Esquema del tubo de Franck–Hertz" style="display:block;width:100%;height:auto;font-family:Arial,sans-serif">
      <defs>
        <linearGradient id="glass" x1="0" x2="1"><stop stop-color="#e5efeb"/><stop offset=".72" stop-color="#f3f5ef"/><stop offset="1" stop-color="#f7e9e2"/></linearGradient>
        <radialGradient id="cathodeGlow"><stop stop-color="#e2a36f" stop-opacity="{glow:.2f}"/><stop offset="1" stop-color="#e2a36f" stop-opacity="0"/></radialGradient>
        <marker id="electronArrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6" fill="none" stroke="#397a73" stroke-width="1.2"/></marker>
      </defs>
      <rect x="28" y="25" width="944" height="238" rx="74" fill="url(#glass)" stroke="#9cad9f" stroke-width="2"/>
      <rect x="46" y="43" width="908" height="202" rx="57" fill="none" stroke="#fff" stroke-width="2" opacity=".9"/>
      <ellipse cx="145" cy="151" rx="96" ry="112" fill="url(#cathodeGlow)"/>
      <text x="256" y="70" fill="#75877f" font-size="12" font-weight="700" letter-spacing="2">REGIÓN ACELERADORA</text>
      <text x="744" y="70" fill="#75877f" font-size="12" font-weight="700" letter-spacing="2">BARRERA DE RETARDO</text>
      <path d="M174 111 C280 100 425 100 624 111" fill="none" stroke="#397a73" stroke-width="2" opacity=".72" marker-end="url(#electronArrow)"/>
      <path d="M174 151 C300 146 454 148 624 151" fill="none" stroke="#397a73" stroke-width="2.3" marker-end="url(#electronArrow)"/>
      <path d="M174 191 C292 199 449 197 624 191" fill="none" stroke="#397a73" stroke-width="2" opacity=".72" marker-end="url(#electronArrow)"/>
      <circle cx="246" cy="108" r="4" fill="#164b45"/><circle cx="316" cy="148" r="4" fill="#164b45"/><circle cx="386" cy="194" r="4" fill="#164b45"/>
      {collision_marks}
      <rect x="128" y="93" width="13" height="116" rx="6" fill="#bd7449"/>
      <path d="M127 93V72M142 209V230" stroke="#bd7449" stroke-width="3"/>
      <g stroke="#6d9990" stroke-width="2" opacity=".86">{mesh_lines}<path d="M648 83H691M648 219H691"/></g>
      <rect x="836" y="91" width="12" height="120" rx="3" fill="#cf8063"/>
      <path d="M142 230V279H835V211" fill="none" stroke="#82948b" stroke-width="2"/>
      <circle cx="498" cy="279" r="18" fill="#fbfcf9" stroke="#82948b" stroke-width="2"/><text x="498" y="284" text-anchor="middle" fill="#516562" font-size="13" font-weight="700">A</text>
      <text x="134" y="292" text-anchor="middle" fill="#805a43" font-size="12" font-weight="700" letter-spacing="1.2">CÁTODO</text>
      <text x="670" y="292" text-anchor="middle" fill="#4f7772" font-size="12" font-weight="700" letter-spacing="1.2">REJILLA</text>
      <text x="842" y="292" text-anchor="middle" fill="#9a6656" font-size="12" font-weight="700" letter-spacing="1.2">COLECTOR</text>
      <text x="470" y="98" fill="#42756f" font-size="12" font-weight="700">e⁻</text><text x="475" y="141" fill="#42756f" font-size="12" font-weight="700">e⁻</text><text x="470" y="190" fill="#42756f" font-size="12" font-weight="700">e⁻</text>
      <text x="55" y="52" fill="#75877f" font-size="10" font-weight="700" letter-spacing="1">VAPOR Hg</text>
      <text x="912" y="244" text-anchor="end" fill="#75877f" font-size="10">ESQUEMA NO A ESCALA</text>
    </svg><div style="display:flex;justify-content:space-between;gap:12px;padding:10px 18px 13px;border-top:1px solid #e1e7e1;color:#6b7c75;font:600 11px Arial;letter-spacing:.06em"><span>T = {config.temperature_c:.0f} °C</span><span>p ≈ {pressure:.3g} Pa</span><span>τ = nσL · {tau:.2f}</span><span>V<sub>ret</sub> = {config.retarding_voltage_v:.1f} V</span></div></div>'''


def build_tube_figure(config: ExperimentConfig) -> go.Figure:
    """Esquema vectorial dinámico del tubo y sus tres electrodos."""
    tau = collision_optical_depth(config)
    gas_opacity = min(0.42, 0.08 + 0.055 * np.log1p(tau))
    gas_color = f"rgba(32, 164, 160, {gas_opacity:.3f})"
    fig = go.Figure()
    fig.add_shape(
        type="rect", x0=0.35, y0=0.15, x1=9.65, y1=2.65,
        line={"color": "#8293a8", "width": 2}, fillcolor="rgba(14, 27, 44, 0.45)",
        layer="below",
    )
    fig.add_shape(
        type="rect", x0=1.0, y0=0.18, x1=8.95, y1=2.62,
        line={"width": 0}, fillcolor=gas_color, layer="below",
    )
    for x, color, label in [
        (1.25, "#f2b45a", "CÁTODO"),
        (6.65, "#70b6d8", "REJILLA"),
        (8.85, "#e27d67", "COLECTOR"),
    ]:
        fig.add_shape(type="line", x0=x, y0=0.38, x1=x, y1=2.42,
                      line={"color": color, "width": 5})
        fig.add_annotation(x=x, y=0.02, text=label, showarrow=False,
                           font={"size": 10, "color": color})
    for y in (0.85, 1.4, 1.95):
        fig.add_annotation(
            x=6.35, y=y, ax=1.75, ay=0,
            text="e⁻", showarrow=True, arrowhead=3, arrowsize=1,
            arrowwidth=1.5, arrowcolor="#e8edf5",
            font={"size": 13, "color": "#e8edf5"},
        )
    # Los puntos son marcadores esquemáticos de interacciones posibles,
    # no trayectorias aleatorias ni posiciones de colisión calculadas.
    marker_count = min(7, max(1, int(round(tau))))
    marker_x = np.linspace(2.0, 5.8, marker_count)
    marker_y = 1.4 + 0.19 * np.sin(np.arange(marker_count) * 1.7)
    fig.add_trace(go.Scatter(
        x=marker_x, y=marker_y, mode="markers",
        marker={"size": 9, "color": "#e7aa5c", "symbol": "x"},
        name="Interacciones posibles", hovertemplate="Posición esquemática<extra></extra>",
    ))
    fig.add_annotation(x=5.05, y=2.25, text="vapor de Hg", showarrow=False,
                       font={"size": 11, "color": "#a9c9d1"})
    fig.add_annotation(x=4.7, y=0.54, text=f"τ = nσL  ·  {tau:.2f}", showarrow=False,
                       font={"size": 11, "color": "#d8e0e9"})
    fig.update_layout(
        height=260, margin={"l": 8, "r": 8, "t": 8, "b": 8},
        showlegend=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        xaxis={"visible": False, "range": [0, 10]},
        yaxis={"visible": False, "range": [-0.18, 2.85], "scaleanchor": "x"},
    )
    return fig


def build_current_figure(
    data: pd.DataFrame,
    config: ExperimentConfig,
    *,
    show_reference: bool,
    minima: pd.DataFrame | None = None,
) -> go.Figure:
    fig = go.Figure()
    x = data["V_acelerador_set_V"].to_numpy(dtype=float)
    if show_reference and x.size:
        reference = ideal_collector_current_na(x, config)
        fig.add_trace(go.Scatter(
            x=x, y=reference, mode="lines", name="Transporte calculado (sin instrumento)",
            line={"color": "#2a8277", "width": 2, "dash": "dash"},
            hovertemplate="V = %{x:.2f} V<br>I calculada = %{y:.2f} nA<extra></extra>",
        ))
    fig.add_trace(go.Scatter(
        x=x, y=data["I_colector_medida_nA"], mode="lines+markers",
        name="Adquisición", line={"color": "#c87445", "width": 1.8},
        marker={"size": 5, "color": "#c87445"},
        error_y={"type": "data", "array": data["incertidumbre_RMS_nA"],
                 "visible": False},
        customdata=np.column_stack([data["saturado"].astype(str)]),
        hovertemplate="V set = %{x:.2f} V<br>I medida = %{y:.2f} nA<extra></extra>",
    ))
    if minima is not None and not minima.empty:
        fig.add_trace(go.Scatter(
            x=minima["V_minimo_V"], y=minima["I_minimo_nA"], mode="markers",
            name="Mínimos candidatos", marker={"size": 10, "color": "#164b45", "symbol": "diamond"},
        ))
    fig.update_layout(
        height=430, margin={"l": 20, "r": 20, "t": 20, "b": 20},
        xaxis_title="Voltaje acelerador indicado (V)",
        yaxis_title="Corriente del colector (nA)",
        hovermode="x unified", legend={"orientation": "h", "y": 1.12, "font": {"color": "#526662", "size": 11}},
        font={"family": "Arial, sans-serif", "color": "#526662", "size": 12},
        paper_bgcolor="#fbfcf9", plot_bgcolor="#fbfcf9",
        xaxis={"gridcolor": "#e7ece7", "zerolinecolor": "#cbd6cf", "linecolor": "#b8c6be"},
        yaxis={"gridcolor": "#e7ece7", "zerolinecolor": "#cbd6cf", "linecolor": "#b8c6be"},
    )
    return fig


def build_pressure_figure(temperature_c: float) -> go.Figure:
    temps = np.linspace(25.0, 220.0, 150)
    pressures = np.array([mercury_saturation_pressure_pa(t) for t in temps])
    current_pressure = mercury_saturation_pressure_pa(temperature_c)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=temps, y=pressures, mode="lines", name="Correlación NIST",
        line={"color": "#2a8277", "width": 2},
    ))
    fig.add_trace(go.Scatter(
        x=[temperature_c], y=[current_pressure], mode="markers", name="Punto de operación",
        marker={"color": "#c87445", "size": 11},
        hovertemplate="T = %{x:.1f} °C<br>p = %{y:.3g} Pa<extra></extra>",
    ))
    fig.update_layout(
        height=310, margin={"l": 20, "r": 20, "t": 15, "b": 20},
        xaxis_title="Temperatura del horno (°C)", yaxis_title="Presión de vapor (Pa)",
        yaxis_type="log", showlegend=False,
        font={"family": "Arial, sans-serif", "color": "#526662", "size": 12},
        paper_bgcolor="#fbfcf9", plot_bgcolor="#fbfcf9",
        xaxis={"gridcolor": "#e7ece7", "linecolor": "#b8c6be"},
        yaxis={"gridcolor": "#e7ece7", "linecolor": "#b8c6be"},
    )
    return fig

