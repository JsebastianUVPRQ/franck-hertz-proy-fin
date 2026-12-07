import unittest

import numpy as np

from physics import (FULL_SCALE_PA, NOISE_PA, Settings, acquire, expected_current,
                     read_point, zero_series)


class TestLab(unittest.TestCase):
    def test_excitation_pattern_and_cold_control(self):
        config = Settings()
        voltages = config.voltages()
        currents = expected_current(config)
        # Select each valley between successive broad maxima, ignoring turn-on.
        windows = [(6, 8), (11, 13), (16, 18), (21, 23), (26, 28)]
        minima = []
        for lo, hi in windows:
            window = (voltages >= lo) & (voltages <= hi)
            values = currents[window]
            self.assertGreater(min(values[0], values[-1]) - values.min(), 2)
            minima.append(voltages[window][np.argmin(values)])
        np.testing.assert_allclose(np.diff(minima), 4.89, atol=0.32)
        cold = expected_current(Settings(temperature=35))
        self.assertGreater(np.diff(cold).min(), -NOISE_PA)

    def test_overrange_survives_digitisation(self):
        run = acquire(Settings(end=55), 2.7, 52)
        self.assertFalse(any(s for s, v in zip(run["saturated"], run["voltage"]) if v < 30))
        self.assertTrue(run["saturated"][-1])
        self.assertEqual(run["current"][-1], FULL_SCALE_PA)
        self.assertEqual(len(run["voltage"]), len(run["saturated"]))

    def test_endpoint_and_repeatability(self):
        config = Settings(start=1.2, end=3, step=0.5)
        self.assertEqual(config.voltages().tolist(), [1.2, 1.7, 2.2, 2.7, 3.0])
        self.assertEqual(acquire(config, 2.5, 12), acquire(config, 2.5, 12))
        with self.assertRaises(ValueError):
            Settings(start=20, end=10)
        with self.assertRaises(ValueError):
            Settings(temperature=float("nan"))

    def test_zero_compensation_and_point_sample(self):
        original = np.array(zero_series(0, 12)["values"])
        corrected = np.array(zero_series(2.7, 12)["values"])
        np.testing.assert_allclose(original - corrected, 2.7)
        self.assertGreater(np.std(corrected), 0)
        config = Settings(start=12, end=15)
        reading = read_point(config, 12, 2.7, 17)
        self.assertEqual(reading["current"], acquire(config, 2.7, 17)["current"][0])
        with self.assertRaises(ValueError):
            read_point(config, 61, 0, 1)


if __name__ == "__main__":
    unittest.main()
