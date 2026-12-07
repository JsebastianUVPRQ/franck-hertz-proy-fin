"""Adquisición reproducible y respuesta del amperímetro virtual."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .models import ExperimentConfig
from .physics import ideal_collector_current_na

ELEMENTARY_CHARGE_C = 1.602176634e-19


def acquire_sweep(
    voltages_v: np.ndarray,
    config: ExperimentConfig,
    seed: int,
) -> pd.DataFrame:
    """Mide una barrida con ruido equivalente, resolución y saturación.

    El modelo de ruido combina un piso gaussiano configurable y ruido de
    disparo sqrt(2 q I B). La descarga a alto voltaje es una proxy explícita,
    no una simulación de plasma.
    """
    voltages = np.asarray(voltages_v, dtype=float)
    expected_na = ideal_collector_current_na(
        voltages, config, include_discharge_proxy=True
    )
    expected_a = np.maximum(expected_na, 0.0) * 1.0e-9
    shot_noise_a = np.sqrt(
        2.0 * ELEMENTARY_CHARGE_C * expected_a * config.bandwidth_hz
    )
    shot_noise_na = shot_noise_a * 1.0e9
    sigma_na = np.sqrt(config.noise_floor_na**2 + shot_noise_na**2)

    rng = np.random.default_rng(int(seed))
    noisy_na = expected_na + rng.normal(0.0, sigma_na, size=voltages.size)
    resolution = max(config.readout_resolution_na, 1e-9)
    digitized_na = np.round(noisy_na / resolution) * resolution
    measured_na = np.clip(digitized_na, -config.saturation_na, config.saturation_na)
    saturated = np.abs(digitized_na) >= config.saturation_na

    data = pd.DataFrame(
        {
            "indice": np.arange(voltages.size, dtype=int),
            "V_acelerador_set_V": voltages,
            "I_colector_medida_nA": measured_na,
            "incertidumbre_RMS_nA": sigma_na,
            "saturado": saturated,
        }
    )
    # Metadatos de repetibilidad; la corriente teórica oculta no se exporta.
    data["semilla"] = int(seed)
    data["V_inicio_barrido_V"] = float(voltages.min()) if voltages.size else float("nan")
    data["V_fin_barrido_V"] = float(voltages.max()) if voltages.size else float("nan")
    data["paso_barrido_V"] = float(np.median(np.diff(voltages))) if voltages.size > 1 else float("nan")
    data["T_horno_C"] = config.temperature_c
    data["V_frenado_V"] = config.retarding_voltage_v
    data["error_cero_Vaccel_V"] = config.acceleration_zero_error_v
    data["error_cero_Vfrenado_V"] = config.retarding_zero_error_v
    data["I_emision_nominal_nA"] = config.beam_current_na
    data["seccion_eficaz_efectiva_m2"] = config.effective_cross_section_m2
    data["modelo_transporte"] = "transporte_reducido_v1"
    data["longitud_electrodos_m"] = config.electrode_gap_m
    data["temperatura_catodo_modelo_K"] = config.cathode_temperature_k
    data["piso_ruido_nA"] = config.noise_floor_na
    data["rango_amperimetro_nA"] = config.saturation_na
    data["resolucion_lectura_nA"] = config.readout_resolution_na
    data["banda_amperimetro_Hz"] = config.bandwidth_hz
    data["inicio_proxy_descarga_V"] = config.discharge_onset_v
    data["escala_proxy_descarga_V"] = config.discharge_scale_v
    data["prefactor_proxy_descarga_nA"] = config.discharge_prefactor_na
    return data

