"""Reduced one-dimensional transport and picoammeter response for the Hg tube."""
from dataclasses import asdict, dataclass
from functools import lru_cache
import math

import numpy as np


BOLTZMANN = 1.380649e-23
EXCITATION_EV = 4.89
FULL_SCALE_PA = 200.0
RESOLUTION_PA = 0.1
ZERO_BIAS_PA = 2.7
# Input-referred thermal noise of the readout at 300 K, 5 kHz and 100 MΩ.
NOISE_PA = math.sqrt(4 * BOLTZMANN * 300 * 5000 / 1e8) * 1e12


@dataclass(frozen=True)
class Settings:
    temperature: float = 175
    brake: float = 1.6
    start: float = 0
    end: float = 30
    step: float = 0.2

    def __post_init__(self):
        limits = ((self.temperature, 25, 210), (self.brake, 0, 4),
                  (self.start, 0, 59), (self.end, 1, 60), (self.step, 0.1, 1))
        if any(not low <= value <= high for value, low, high in limits):
            raise ValueError("Revisa los valores de los mandos.")
        if self.start >= self.end:
            raise ValueError("El voltaje final debe superar al inicial.")

    def voltages(self):
        values = self.start + self.step * np.arange(
            math.ceil((self.end - self.start) / self.step))
        return np.round(np.append(values[values < self.end - 1e-8], self.end), 6)


def vapor_density(temperature):
    kelvin = temperature + 273.15
    pressure_pa = 1e5 * 10 ** (4.85767 - 3007.129 / (kelvin - 10.001))
    return pressure_pa / (BOLTZMANN * kelvin)


def transport(voltage, temperature, brake):
    """Propagate probabilities of k inelastic collisions in a uniform field."""
    field_drop = np.maximum(voltage - 1.15, 0)
    # Eight equally weighted midpoint quantiles of the emission energy distribution.
    emission = -0.23 * np.log1p(-(np.arange(8) + 0.5) / 8)
    counts = np.arange(int((field_drop.max() + emission.max()) / EXCITATION_EV) + 2)
    initial_energy = emission[None, :, None] - counts[None, None, :] * EXCITATION_EV
    weights = np.zeros((voltage.size, emission.size, counts.size))
    weights[:, :, 0] = 1.0
    segments = 144
    optical_depth = vapor_density(temperature) * 1.4e-20 * 0.01
    p_collision = -np.expm1(-optical_depth / segments)
    for position in range(1, segments + 1):
        energy = initial_energy + field_drop[:, None, None] * (position / segments)
        outgoing = weights * (energy >= EXCITATION_EV) * p_collision
        weights -= outgoing
        weights[:, :, 1:] += outgoing[:, :, :-1]
    final_energy = initial_energy + field_drop[:, None, None]
    transmission = np.clip((final_energy - brake) / 0.4 + 0.5, 0, 1)
    collected = (transmission * weights).sum(axis=2).mean(axis=1)
    signal = 165 * (-np.expm1(-field_drop / 14)) * collected
    # A phenomenological overrange current, scaled with vapour density.
    relative_density = min(1.0, vapor_density(temperature) / vapor_density(175))
    discharge = 12 * relative_density * np.expm1(np.maximum(voltage - 38, 0) / 3)
    return signal + discharge


@lru_cache(maxsize=48)
def expected_current(settings):
    return transport(settings.voltages(), settings.temperature, settings.brake)


def read_point(settings, voltage, correction, seed):
    if not 0 <= voltage <= 60:
        raise ValueError("La aceleración debe estar entre 0 y 60 V.")
    signal = transport(np.array([voltage]), settings.temperature, settings.brake)
    current, saturated = instrument(signal, correction, np.random.default_rng(seed))
    return dict(voltage=voltage, current=float(current[0]), saturated=bool(saturated[0]),
                temperature=settings.temperature, brake=settings.brake, correction=correction)


def instrument(signal, correction, rng):
    if not math.isfinite(correction) or abs(correction) > 10:
        raise ValueError("El ajuste de cero debe estar entre −10 y 10 pA.")
    noisy = signal + ZERO_BIAS_PA - correction + rng.normal(0, NOISE_PA, np.shape(signal))
    rounded = np.round(noisy / RESOLUTION_PA) * RESOLUTION_PA
    return np.round(np.clip(rounded, -FULL_SCALE_PA, FULL_SCALE_PA), 1), abs(rounded) >= FULL_SCALE_PA


def acquire(settings, correction, seed):
    current, saturated = instrument(expected_current(settings), correction,
                                    np.random.default_rng(seed))
    return dict(settings=asdict(settings), correction=correction, seed=seed,
                scale=FULL_SCALE_PA, resolution=RESOLUTION_PA,
                voltage=settings.voltages().tolist(), current=current.tolist(),
                saturated=saturated.tolist())


def zero_series(correction, seed):
    values, _ = instrument(np.zeros(12), correction, np.random.default_rng(seed))
    return dict(values=values.tolist(), correction=correction, seed=seed)
