"""Parámetros explícitos del tubo y del instrumento virtual."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ExperimentConfig:
    temperature_c: float = 170.0
    retarding_voltage_v: float = 1.5
    beam_current_na: float = 80.0
    excitation_energy_ev: float = 4.9
    effective_cross_section_m2: float = 1.0e-21
    electrode_gap_m: float = 0.010
    cathode_temperature_k: float = 2000.0
    acceleration_zero_error_v: float = 0.0
    retarding_zero_error_v: float = 0.0
    noise_floor_na: float = 0.35
    bandwidth_hz: float = 10.0
    saturation_na: float = 65.0
    readout_resolution_na: float = 0.05
    discharge_onset_v: float = 38.0
    discharge_scale_v: float = 3.5
    discharge_prefactor_na: float = 0.20
    transport_steps: int = 120
    energy_quadrature_points: int = 64

