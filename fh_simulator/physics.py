"""Modelo determinista reducido de transporte electrónico.

No genera una curva ajustada ni simula electrones aleatorios. Integra una
distribución discreta de energías de emisión y probabilidades de colisión a lo
largo de una región aceleradora uniforme.
"""

from __future__ import annotations

import math

import numpy as np

from .models import ExperimentConfig

K_B_J_K = 1.380649e-23
EV_J = 1.602176634e-19
NIST_HG_ANTOINE_A = 4.85767
NIST_HG_ANTOINE_B = 3007.129
NIST_HG_ANTOINE_C_K = -10.001
NIST_HG_T_RANGE_K = (298.14, 749.99)


def mercury_saturation_pressure_pa(temperature_c: float) -> float:
    """Presión de vapor de Hg en Pa usando la correlación Antoine de NIST.

    Correlación: log10(P/bar) = A - B/(T + C), con T en kelvin.
    El intervalo documentado por NIST es 298.14–749.99 K.
    """
    temperature_k = temperature_c + 273.15
    if not NIST_HG_T_RANGE_K[0] <= temperature_k <= NIST_HG_T_RANGE_K[1]:
        raise ValueError("La correlación de NIST solo se usa entre 25.0 y 476.8 °C.")
    log10_pressure_bar = NIST_HG_ANTOINE_A - NIST_HG_ANTOINE_B / (
        temperature_k + NIST_HG_ANTOINE_C_K
    )
    return 1.0e5 * 10.0**log10_pressure_bar


def gas_number_density_m3(temperature_c: float) -> float:
    """Densidad numérica de vapor saturado, aproximando el gas como ideal."""
    temperature_k = temperature_c + 273.15
    pressure_pa = mercury_saturation_pressure_pa(temperature_c)
    return pressure_pa / (K_B_J_K * temperature_k)


def collision_optical_depth(config: ExperimentConfig) -> float:
    """τ = n σ L; da la escala de colisiones del modelo reducido."""
    return (
        gas_number_density_m3(config.temperature_c)
        * config.effective_cross_section_m2
        * config.electrode_gap_m
    )


def mean_free_path_m(config: ExperimentConfig) -> float:
    """Camino libre medio efectivo para la sección eficaz configurada."""
    return 1.0 / (
        gas_number_density_m3(config.temperature_c)
        * config.effective_cross_section_m2
    )


def _emission_energy_quadrature(config: ExperimentConfig) -> tuple[np.ndarray, np.ndarray]:
    """Cuadratura de una distribución exponencial exp(-E/kT) de emisión.

    Se trunca a 9 kT y se normalizan los pesos de punto medio. Es una
    aproximación de fuente, no un modelo completo de emisión termoiónica.
    """
    kT_ev = K_B_J_K * config.cathode_temperature_k / EV_J
    e_max = 9.0 * kT_ev
    count = max(8, int(config.energy_quadrature_points))
    width = e_max / count
    energies = (np.arange(count, dtype=float) + 0.5) * width
    weights = np.exp(-energies / kT_ev)
    weights /= weights.sum()
    return energies, weights


def transmission_fraction(acceleration_voltage_v: float, config: ExperimentConfig) -> float:
    """Fracción determinista de electrones que supera el potencial de frenado.

    En cada tramo dz, el electrón gana V dz/L eV. Si su energía alcanza el
    umbral efectivo, se bifurca su probabilidad en una rama sin excitación y
    otra que pierde ΔE. La probabilidad por tramo es 1-exp(-n σ dz).
    """
    voltage = max(0.0, acceleration_voltage_v + config.acceleration_zero_error_v)
    energies0, source_weights = _emission_energy_quadrature(config)
    max_energy = float(energies0.max())
    delta_e = config.excitation_energy_ev
    max_excitations = int(math.floor((voltage + max_energy) / delta_e)) + 2
    excitation_counts = np.arange(max_excitations, dtype=float)
    probability = np.zeros((energies0.size, max_excitations), dtype=float)
    probability[:, 0] = 1.0

    number_density = gas_number_density_m3(config.temperature_c)
    dz = config.electrode_gap_m / max(1, int(config.transport_steps))
    p_collision = -math.expm1(
        -number_density * config.effective_cross_section_m2 * dz
    )
    n_steps = max(1, int(config.transport_steps))

    for step in range(n_steps):
        energy_at_step = (
            energies0[:, None]
            + voltage * ((step + 1) / n_steps)
            - excitation_counts[None, :] * delta_e
        )
        eligible = energy_at_step >= delta_e
        event_probability = p_collision * eligible
        updated = probability * (1.0 - event_probability)
        updated[:, 1:] += probability[:, :-1] * event_probability[:, :-1]
        probability = updated

    retarding_threshold = max(
        0.0, config.retarding_voltage_v + config.retarding_zero_error_v
    )
    final_energy = (
        energies0[:, None]
        + voltage
        - excitation_counts[None, :] * delta_e
        - retarding_threshold
    )
    collected_by_energy = (probability * (final_energy >= 0.0)).sum(axis=1)
    fraction = float(np.dot(source_weights, collected_by_energy))
    return min(1.0, max(0.0, fraction))


def ideal_collector_current_na(
    acceleration_voltage_v: float | np.ndarray,
    config: ExperimentConfig,
    *,
    include_discharge_proxy: bool = False,
) -> np.ndarray:
    """Pre-instrument response of the reduced transport model, in nA."""
    voltages = np.atleast_1d(np.asarray(acceleration_voltage_v, dtype=float))
    fractions = np.fromiter(
        (transmission_fraction(float(v), config) for v in voltages),
        dtype=float,
        count=voltages.size,
    )
    current = config.beam_current_na * fractions
    if include_discharge_proxy:
        overdrive = np.maximum(
            voltages + config.acceleration_zero_error_v - config.discharge_onset_v,
            0.0,
        )
        exponent = np.minimum(overdrive / config.discharge_scale_v, 20.0)
        current = current + config.discharge_prefactor_na * np.expm1(exponent)
    return current

