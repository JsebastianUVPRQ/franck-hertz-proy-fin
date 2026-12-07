"""Representación del montaje y gráfica de las observaciones adquiridas."""

from base64 import b64encode

import numpy as np
import plotly.graph_objects as go

from physics import CATHODE_KT_EV, CONTACT_V, EXCITATION_EV, GAP_M, SIGMA_M2, discharge_voltage, gas_density


def decimal(value, places=1):
    return f"{value:.{places}f}".replace(".", ",")


def tube_diagram(settings):
    hot = settings.temperature_c
    volts = settings.end_v
    depth = gas_density(hot) * GAP_M * SIGMA_M2
    density_marks = min(140, round(17 * np.log1p(depth)))
    gas_rng = np.random.default_rng(94)
    dots = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="#c0d8c9" opacity=".46"/>'
        for x, y, r in gas_rng.uniform([114, 57, .6], [567, 133, 1.5], (density_marks, 3))
    )
    # One illustrative trajectory sampled with the same threshold and free path.
    rng = np.random.default_rng(91)
    initial_energy = rng.exponential(CATHODE_KT_EV)
    energy = initial_energy
    pos, field = 0.0, volts - CONTACT_V
    collisions = []
    if field > 0:
        while pos < 1:
            flight = max(EXCITATION_EV - energy, 0) / field + rng.exponential() / depth
            pos += flight
            if pos >= 1:
                break
            energy += field * flight - EXCITATION_EV
            collisions.append(pos)
    events = "".join(f'<path d="M{x-3:.1f} 98 l3 -4 3 4 -3 4 Z" fill="#f3c584"/>'
                     for x in (147 + p * 335 for p in collisions))
    discharge = volts >= discharge_voltage(hot)
    if discharge:
        events = '<rect x="150" y="71" width="332" height="51" rx="17" fill="#efae64" opacity=".25"/>'
    grid_energy = initial_energy + field - len(collisions) * EXCITATION_EV
    if grid_energy <= 0:
        beam_path = ""
    elif grid_energy > settings.retard_v:
        beam_path = '<path d="M490 98h88" stroke="#a2ddd1" stroke-dasharray="4 4" fill="none"/>'
    else:
        turn = 490 + 87 * grid_energy / settings.retard_v
        beam_path = f'<path d="M490 98 Q{2*turn-490:.1f} 98 490 110" stroke="#e3ba88" stroke-dasharray="4 4" fill="none"/>'
    grid_lines = "".join(f'<path d="M477 {y} l10 -5" />' for y in range(73, 130, 7))
    filaments = " ".join(f'{x},{y}' for x,y in [(102,98),(109,98),(113,78),(118,118),(123,78),(128,118),(133,98),(141,98)])
    state_label = "Descarga" if discharge else "Potenciales aplicados"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 690 182">
        <style>@media(max-width:460px){{.electrodes{{font-size:22px}} .potentials{{font-size:19px}}}}</style>
        <defs>
          <linearGradient id="fh-glass" x1="0" y1="0" x2="0" y2="1" gradientUnits="objectBoundingBox">
            <stop stop-color="#64877a" stop-opacity=".65"/><stop offset=".23" stop-color="#2e514a"/><stop offset=".63" stop-color="#1b3835"/><stop offset="1" stop-color="#486b60"/>
          </linearGradient>
          <pattern id="fh-grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#759589" stroke-opacity=".13" stroke-width=".7"/></pattern>
        </defs>
        <rect x="0" y="0" width="690" height="182" fill="url(#fh-grid)"/>
        <g class="electrodes" fill="#d5dfd5" font-family="sans-serif" font-size="15">
          <text x="143" y="26" text-anchor="middle">Cátodo</text><text x="483" y="26" text-anchor="middle">Rejilla</text><text x="585" y="26" text-anchor="middle">Colector</text>
        </g>
        <g stroke="#88a89c" fill="none"><path d="M143 32v18M483 32v18M585 32v18"/></g>
        <path d="M87 65 Q98 48 127 48 H554 Q581 48 598 65 L621 78 V116 L598 129 Q580 145 554 145 H127 Q100 145 87 129 L69 115 V79Z" fill="url(#fh-glass)" stroke="#90b1a3" stroke-width="2"/>
        <path d="M94 65 Q106 55 128 55 H550 Q574 55 589 67M108 136 Q120 140 139 140 H551" stroke="#aec8ba" fill="none" opacity=".52"/>
        <g stroke="#abbbb0" stroke-width="3" fill="none"><path d="M28 87H99L113 81M28 109h70l17 7M584 97h79M484 124v37h43"/></g>
        <g fill="#39564e" stroke="#97a99c"><rect x="59" y="76" width="13" height="43" rx="3"/><rect x="615" y="76" width="13" height="43" rx="3"/></g>
        {dots}
        <polyline points="{filaments}" fill="none" stroke="#ed9763" stroke-width="3.5"/>
        <path d="M144 74v48" stroke="#dcab82" stroke-width="5"/>
        <path d="M149 98H481" stroke="#a2ddd1" stroke-width="1.7" stroke-dasharray="4 4"/>
        <path d="M269 93l8 5-8 5" fill="none" stroke="#b3e8dc" stroke-width="2"/>{beam_path}
        <g stroke="#d5e1d5" fill="none"><path d="M478 67v60m8-60v60"/>{grid_lines}</g>
        <path d="M581 72v51m4-48v45" stroke="#c8d6cc" stroke-width="4"/>
        {events}
        <g class="potentials" font-family="monospace" font-size="13" fill="#d1e0d4" text-anchor="middle">
          <text x="144" y="173">0 V</text><text x="466" y="173">{volts} V</text>
          <text x="585" y="173">{decimal(volts-settings.retard_v)} V</text>
        </g>
      </svg>"""
    encoded = b64encode(svg.encode("utf-8")).decode("ascii")
    return f"""
    <section class="fh-tube" aria-label="Esquema del tubo de mercurio">
      <div class="fh-tube-head"><strong>Tubo de mercurio</strong><span>Horno · {hot} °C</span></div>
      <img src="data:image/svg+xml;base64,{encoded}" alt="Cátodo, rejilla y colector. Los rombos señalan excitaciones en una trayectoria simulada."/>
      <div class="fh-tube-foot"><span>Vista del modelo · ◆ excitación</span><span>{state_label}</span></div>
    </section>"""


def sweep_chart(sweep, label, comparison=None, cursors=(), marks=()):
    figure = go.Figure()

    def add(run, name, color, secondary=False):
        figure.add_scatter(x=run.volts, y=run.current_pa, name=name, mode="lines+markers",
                           line=dict(color=color, width=1.7, dash="dot" if secondary else "solid"),
                           marker=dict(size=4, symbol="diamond" if secondary else "circle"),
                           hovertemplate="%{x:.2f} V · %{y:.2f} pA<extra>%{fullData.name}</extra>")

    add(sweep, label, "#09756a")
    if comparison:
        add(comparison[1], comparison[0], "#9a652d", True)
    if sweep.clipped.any():
        figure.add_scatter(x=sweep.volts[sweep.clipped], y=sweep.current_pa[sweep.clipped],
                           mode="markers", marker=dict(color="#a53636", symbol="x", size=7),
                           name="Fuera de escala")
    if marks:
        indices = [m["index"] for m in marks]
        figure.add_scatter(x=sweep.volts[indices], y=sweep.current_pa[indices], mode="markers",
                           marker=dict(color="#70488b", symbol="diamond-open", size=11, line=dict(width=2)), name="Mínimos marcados")
    for name, value in cursors:
        figure.add_vline(x=value, line_color="#61746e", line_width=1, line_dash="dot",
                         annotation_text=name, annotation_position="top right")
    figure.update_layout(
        template="plotly_white", height=279, margin=dict(l=8, r=15, t=12, b=4),
        paper_bgcolor="#fffefa", plot_bgcolor="#fffefa", font=dict(family="Arial, sans-serif", size=12, color="#374c46"),
        xaxis=dict(title="Tensión de aceleración (V)", gridcolor="#e1e6de", zeroline=False),
        yaxis=dict(title="Corriente colectora (pA)", gridcolor="#dce2d9", zeroline=False, rangemode="tozero"),
        hovermode="closest", clickmode="event+select", dragmode="zoom",
        showlegend=bool(comparison or sweep.clipped.any() or marks),
        legend=dict(orientation="h", yanchor="bottom", y=1.03, x=0),
        uirevision=f"{label}|{comparison[0] if comparison else ''}", separators=",.",
    )
    figure.update_traces(unselected_marker_opacity=1, selected_marker_size=7)
    return figure
