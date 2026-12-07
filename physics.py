"""Modelo efectivo de transporte axial e instrumentación del tubo de mercurio."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.constants import Boltzmann
from scipy.stats import qmc


EXCITATION_EV = 4.89
CONTACT_V = 1.25
GAP_M = 0.010
SIGMA_M2 = 4.0e-20
CATHODE_KT_EV = 0.16
FULL_SCALE_PA = 200.0


@dataclass(frozen=True)
class Settings:
    temperature_c: int = 165
    retard_v: float = 1.5
    end_v: int = 30
    step_v: float = 0.2
    integration_ms: int = 20


@dataclass(frozen=True)
class Sweep:
    settings: Settings
    volts: np.ndarray
    raw_pa: np.ndarray
    current_pa: np.ndarray
    clipped: np.ndarray
    discharge: np.ndarray
    seed: int
    zero_pa: float
    calibrated: bool


def pressure_pa(temperature_c):
    kelvin = temperature_c + 273.15
    return 1e5 * 10 ** (4.85767 - 3007.129 / (kelvin - 10.001))


def gas_density(temperature_c):
    return pressure_pa(temperature_c) / (Boltzmann * (temperature_c + 273.15))


def noise_pa(integration_ms):
    bandwidth_hz = 1 / (2 * integration_ms * 1e-3)
    return np.sqrt(4 * Boltzmann * 295 * bandwidth_hz / 1e6) * 1e12


def zero_reading(offset_pa, integration_ms, seed):
    rng = np.random.default_rng(seed)
    readings = np.round(offset_pa + rng.normal(0, noise_pa(integration_ms), 32), 1)
    return float(np.mean(readings)), float(np.std(readings, ddof=1) / np.sqrt(len(readings)))


@lru_cache(maxsize=4)
def flight_samples(power=10):
    # Each column supplies an independent uniform variate along one flight.
    uniform = qmc.Sobol(18, scramble=True, seed=7429).random_base2(power)
    return -np.log1p(-uniform)


def transmission(volts, temperature_c, retard_v, power=10):
    """Propagate to the next inelastic event, or to the grid if it comes first.

    Position is measured in gap lengths. Kinetic energies are expressed in eV.
    Common quasi-random paths suppress artificial point-to-point sampling noise.
    """
    samples = flight_samples(power)
    effective_v = np.asarray(volts, dtype=float).reshape(-1, 1) - CONTACT_V
    initial = CATHODE_KT_EV * samples[:, 0]
    grid_energy = initial + effective_v
    optical_depth = gas_density(temperature_c) * SIGMA_M2 * GAP_M
    position = np.zeros_like(grid_energy)
    energy = np.broadcast_to(initial, grid_energy.shape).copy()
    # No path in the supported 0–60 V range can excite more than 13 times.
    for paths in samples[:, 1:].T:
        with np.errstate(divide="ignore", invalid="ignore"):
            to_threshold = np.where(effective_v > 0, np.maximum(0, EXCITATION_EV - energy) / effective_v, np.inf)
        flight = to_threshold + paths / optical_depth
        position = position + flight
        collides = position < 1
        if not collides.any():
            break
        grid_energy -= EXCITATION_EV * collides
        energy = np.where(collides, energy + np.maximum(effective_v, 0) * np.where(collides, flight, 0) - EXCITATION_EV, 0)
    return (grid_energy > retard_v).mean(axis=1)


def discharge_voltage(temperature_c):
    # Engineering envelope for this virtual tube, not a Paschen-law prediction.
    return 43.0 + 6500.0 / pressure_pa(temperature_c)


@lru_cache(maxsize=32)
def expected_signal(settings, power=10):
    volts = np.arange(round(settings.end_v / settings.step_v) + 1) * settings.step_v
    volts = np.round(volts, 4)
    collection = transmission(volts, settings.temperature_c, settings.retard_v, power)
    injected_pa = 135 * (-np.expm1(-volts / 22.0))
    physical_pa = injected_pa * collection
    overdrive = volts - discharge_voltage(settings.temperature_c)
    discharge = overdrive >= 0
    physical_pa += np.where(discharge, FULL_SCALE_PA * 1.15 + 12 * np.maximum(overdrive, 0), 0)
    return volts, physical_pa, discharge


def acquire(settings, offset_pa, zero_pa, calibrated, seed):
    volts, physical_pa, discharge = expected_signal(settings)
    fluctuations = np.random.default_rng(seed).normal(0, noise_pa(settings.integration_ms), len(volts))
    analog = physical_pa + offset_pa + fluctuations
    clipped = np.abs(analog) >= FULL_SCALE_PA
    raw = np.round(np.clip(analog, -FULL_SCALE_PA, FULL_SCALE_PA), 1)
    return Sweep(settings, volts, raw, raw - zero_pa, clipped, discharge, seed, zero_pa, calibrated)


def fit_minima(marks):
    """Weighted line fit with supplied independent standard voltage uncertainties."""
    orders, volts, errors = np.array([(m["order"], m["volts"], m["uncertainty"]) for m in marks]).T
    design = np.column_stack((np.ones_like(orders), orders))
    scaled = design / errors[:, None]
    cov = np.linalg.inv(scaled.T @ scaled)
    intercept, spacing = cov @ scaled.T @ (volts / errors)
    residuals = volts - (intercept + spacing * orders)
    return intercept, spacing, np.sqrt(cov[1, 1]), residuals, np.sum((residuals / errors) ** 2)
