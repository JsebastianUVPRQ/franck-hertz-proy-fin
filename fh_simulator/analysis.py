"""Herramientas estadísticas para localizar mínimos de corriente."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.signal import find_peaks


def find_current_minima(
    data: pd.DataFrame,
    *,
    minimum_spacing_v: float = 3.0,
    prominence_na: float | None = None,
) -> pd.DataFrame:
    """Detecta mínimos interiores en datos suavizados para el análisis.

    El suavizado solo localiza candidatos; las coordenadas y corrientes
    reportadas se leen de los datos adquiridos.
    """
    valid = data.loc[~data["saturado"].astype(bool)].copy()
    valid = valid.sort_values("V_acelerador_set_V")
    x = valid["V_acelerador_set_V"].to_numpy(dtype=float)
    y = valid["I_colector_medida_nA"].to_numpy(dtype=float)
    if x.size < 5:
        return pd.DataFrame(columns=["V_minimo_V", "I_minimo_nA", "prominencia_nA"])

    step = float(np.median(np.diff(x)))
    window = min(7, x.size if x.size % 2 else x.size - 1)
    if window >= 3:
        kernel = np.ones(window) / window
        smooth = np.convolve(y, kernel, mode="same")
    else:
        smooth = y
    if prominence_na is None:
        noise = float(valid["incertidumbre_RMS_nA"].median())
        prominence_na = max(2.5 * noise, 0.015 * float(np.ptp(y)), 0.15)
    distance_points = max(2, int(round(minimum_spacing_v / max(step, 1e-9))))
    peaks, properties = find_peaks(
        -smooth,
        distance=distance_points,
        prominence=prominence_na,
    )
    rows = []
    for index, prominence in zip(peaks, properties.get("prominences", [])):
        # Recentrar en el dato crudo más bajo en una vecindad local.
        radius = max(1, min(3, distance_points // 3))
        lo, hi = max(0, index - radius), min(y.size, index + radius + 1)
        raw_index = lo + int(np.argmin(y[lo:hi]))
        rows.append(
            {
                "V_minimo_V": float(x[raw_index]),
                "I_minimo_nA": float(y[raw_index]),
                "prominencia_nA": float(prominence),
            }
        )
    if not rows:
        return pd.DataFrame(columns=["V_minimo_V", "I_minimo_nA", "prominencia_nA"])
    return pd.DataFrame(rows).sort_values("V_minimo_V").reset_index(drop=True)


def spacing_statistics(minima_v: np.ndarray | list[float]) -> dict[str, float | int]:
    """Resumen de diferencias consecutivas entre mínimos medidos."""
    values = np.sort(np.asarray(minima_v, dtype=float))
    spacings = np.diff(values)
    if spacings.size == 0:
        return {"n": 0, "mean_v": float("nan"), "std_v": float("nan"), "sem_v": float("nan")}
    std = float(np.std(spacings, ddof=1)) if spacings.size > 1 else 0.0
    return {
        "n": int(spacings.size),
        "mean_v": float(np.mean(spacings)),
        "std_v": std,
        "sem_v": float(std / np.sqrt(spacings.size)) if spacings.size > 1 else 0.0,
    }

