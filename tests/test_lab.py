import unittest
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks
from streamlit.testing.v1 import AppTest

from physics import Settings, acquire, expected_signal, fit_minima, noise_pa, pressure_pa, zero_reading


class ModelTests(unittest.TestCase):
    def test_cold_and_nominal_regimes(self):
        v, cold, _ = expected_signal(Settings(temperature_c=45, step_v=.1))
        _, warm, _ = expected_signal(Settings(step_v=.1))
        self.assertLess(pressure_pa(45), pressure_pa(165) / 100)
        self.assertEqual(len(find_peaks(-cold, prominence=5)[0]), 0)
        indices = find_peaks(-warm, prominence=5)[0]
        self.assertGreaterEqual(len(indices), 4)
        self.assertAlmostEqual(np.diff(v[indices]).mean(), 4.89, delta=.22)

    def test_convergence_and_retarding_field(self):
        cfg = Settings(step_v=.1)
        v, base, _ = expected_signal(cfg)
        _, fine, _ = expected_signal(cfg, power=13)
        _, stronger, _ = expected_signal(Settings(step_v=.1, retard_v=2.5))
        self.assertTrue(np.all(stronger <= base))
        self.assertLess(np.sqrt(np.mean((fine-base)**2)), noise_pa(cfg.integration_ms))
        self.assertTrue(np.all(np.diff(v) > 0))

    def test_discharge_and_measurement_chain(self):
        sweep = acquire(Settings(end_v=60), 2.5, 2.3, True, 67)
        self.assertTrue(np.any(sweep.discharge))
        self.assertTrue(np.all(sweep.clipped[sweep.discharge]))
        self.assertTrue(np.all(sweep.raw_pa[sweep.clipped] == 200))
        np.testing.assert_allclose(sweep.current_pa, sweep.raw_pa - 2.3)
        clone = acquire(sweep.settings, 2.5, 2.3, True, 67)
        repeat = acquire(sweep.settings, 2.5, 2.3, True, 68)
        np.testing.assert_array_equal(clone.raw_pa, sweep.raw_pa)
        self.assertFalse(np.array_equal(repeat.raw_pa, sweep.raw_pa))
        self.assertAlmostEqual(noise_pa(20)/noise_pa(80), 2)
        zero, uncertainty = zero_reading(2.5, 20, 12)
        self.assertLess(abs(zero-2.5), .5)
        self.assertGreater(uncertainty, 0)

    def test_weighted_fit_recovers_spacing_with_missing_order(self):
        marks = [dict(order=n, volts=1.25+n*4.89, uncertainty=.12) for n in (1, 2, 4, 5)]
        b, slope, u, residuals, chi2 = fit_minima(marks)
        self.assertAlmostEqual(b, 1.25)
        self.assertAlmostEqual(slope, 4.89)
        self.assertGreater(u, 0)
        np.testing.assert_allclose(residuals, 0, atol=1e-12)
        self.assertLess(chi2, 1e-20)


class LabSessionTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30)
        self.app.run()

    def press(self, label):
        next(b for b in self.app.button if b.label == label).click().run()
        self.assertFalse(self.app.exception)

    def test_acquire_measure_and_revisit(self):
        at = self.app
        self.press("Medir cero")
        at.slider[0].set_value(45).run()
        self.press("Adquirir barrido")
        first = at.session_state["runs"][1]
        self.assertTrue(first.calibrated)
        snapshot = first.raw_pa.copy()
        at.slider[0].set_value(165).run()
        self.press("Adquirir barrido")
        self.assertEqual(at.session_state["compare_id"], 1)
        for value in (6.8, 11.8, 16.8):
            at.number_input(key="cursor_a").set_value(value).run()
            self.press("Registrar posición de A")
        self.assertEqual(len(at.session_state["marks"][2]), 3)
        self.assertIn("Pendiente ΔV", [m.label for m in at.metric])
        self.press("Registrar posición de A")
        self.assertIn("ya está registrado", at.session_state["mark_feedback"])
        self.press("Retirar marca")
        self.assertEqual(len(at.session_state["marks"][2]), 2)
        at.selectbox(key="run_selector").select(1).run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["run_selector"], 1)
        np.testing.assert_array_equal(at.session_state["runs"][1].raw_pa, snapshot)

    def test_saturated_mark_is_rejected(self):
        at = self.app
        at.slider[2].set_value(60).run()
        self.press("Adquirir barrido")
        at.number_input(key="cursor_a").set_value(58.).run()
        self.press("Registrar posición de A")
        self.assertFalse(at.session_state["marks"][1])
        self.assertIn("descarga", at.session_state["mark_feedback"])
