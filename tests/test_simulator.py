import unittest

import numpy as np
import pandas as pd

from fh_simulator.acquisition import acquire_sweep
from fh_simulator.analysis import find_current_minima, spacing_statistics
from fh_simulator.models import ExperimentConfig
from fh_simulator.physics import (
    collision_optical_depth,
    mercury_saturation_pressure_pa,
    transmission_fraction,
)


class PhysicsTests(unittest.TestCase):
    def test_mercury_pressure_increases_with_temperature(self):
        self.assertLess(mercury_saturation_pressure_pa(80), mercury_saturation_pressure_pa(150))

    def test_antoine_correlation_rejects_out_of_range_temperature(self):
        with self.assertRaises(ValueError):
            mercury_saturation_pressure_pa(20)

    def test_transmission_is_a_probability(self):
        config = ExperimentConfig(temperature_c=150)
        value = transmission_fraction(18.0, config)
        self.assertGreaterEqual(value, 0.0)
        self.assertLessEqual(value, 1.0)

    def test_cold_gas_reduces_collision_optical_depth(self):
        cold = collision_optical_depth(ExperimentConfig(temperature_c=40))
        warm = collision_optical_depth(ExperimentConfig(temperature_c=160))
        self.assertLess(cold, warm)


class AcquisitionTests(unittest.TestCase):
    def test_seed_reproduces_raw_measurement(self):
        config = ExperimentConfig(temperature_c=150)
        volts = np.arange(0.0, 20.01, 0.5)
        first = acquire_sweep(volts, config, seed=19)
        second = acquire_sweep(volts, config, seed=19)
        pd.testing.assert_frame_equal(first, second)

    def test_default_acquisition_contains_measurable_periodic_minima(self):
        config = ExperimentConfig(temperature_c=170.0, saturation_na=100.0)
        volts = np.arange(0.0, 30.01, 0.25)
        data = acquire_sweep(volts, config, seed=2026)
        minima = find_current_minima(data)
        self.assertFalse(data["saturado"].any())
        self.assertGreaterEqual(len(minima), 2)
        stats = spacing_statistics(minima["V_minimo_V"].to_numpy())
        self.assertGreater(stats["mean_v"], 4.0)
        self.assertLess(stats["mean_v"], 5.5)

    def test_cold_vapor_suppresses_visible_minima(self):
        volts = np.arange(0.0, 30.01, 0.25)
        cold_config = ExperimentConfig(temperature_c=40.0, saturation_na=100.0)
        warm_config = ExperimentConfig(temperature_c=170.0, saturation_na=100.0)
        cold_data = acquire_sweep(volts, cold_config, seed=2026)
        warm_data = acquire_sweep(volts, warm_config, seed=2026)
        self.assertLess(len(find_current_minima(cold_data)), 2)
        self.assertGreaterEqual(len(find_current_minima(warm_data)), 2)

    def test_high_voltage_discharge_proxy_can_saturate_meter(self):
        config = ExperimentConfig(temperature_c=170.0, saturation_na=100.0)
        data = acquire_sweep(np.arange(38.0, 55.1, 0.25), config, seed=2026)
        self.assertTrue(data["saturado"].any())

    def test_instrument_clips_at_range(self):
        config = ExperimentConfig(
            beam_current_na=120.0,
            saturation_na=25.0,
            discharge_onset_v=25.0,
            noise_floor_na=0.0,
        )
        data = acquire_sweep(np.array([45.0, 50.0, 55.0]), config, seed=7)
        self.assertTrue(data["saturado"].any())
        self.assertLessEqual(data["I_colector_medida_nA"].abs().max(), 25.0)


class AnalysisTests(unittest.TestCase):
    def test_spacing_summary(self):
        result = spacing_statistics([5.0, 9.9, 14.8, 19.7])
        self.assertEqual(result["n"], 3)
        self.assertAlmostEqual(result["mean_v"], 4.9)
        self.assertAlmostEqual(result["std_v"], 0.0)

    def test_minimum_finder_excludes_saturated_data(self):
        volts = np.arange(0.0, 25.0, 0.25)
        current = 15.0 + 2.0 * np.cos(2.0 * np.pi * volts / 5.0)
        data = pd.DataFrame({
            "V_acelerador_set_V": volts,
            "I_colector_medida_nA": current,
            "incertidumbre_RMS_nA": np.full(volts.size, 0.1),
            "saturado": np.zeros(volts.size, dtype=bool),
        })
        data.loc[data.index[20:24], "saturado"] = True
        minima = find_current_minima(data, minimum_spacing_v=3.0, prominence_na=0.5)
        self.assertGreaterEqual(len(minima), 3)
        self.assertFalse(minima["V_minimo_V"].between(5.0, 5.75).any())


if __name__ == "__main__":
    unittest.main()

