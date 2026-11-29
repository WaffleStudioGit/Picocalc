"""Care / config / burn-in tests."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "firmware" / "frozen"))


class FakeKB:
    def __init__(self, level=40):
        self.level = level

    def backlight(self):
        return self.level

    def setBacklight(self, v):
        self.level = int(v)

    def battery(self):
        return 3700


class CareTests(unittest.TestCase):
    def setUp(self):
        import importlib
        import care

        self.care = importlib.reload(care)
        self.care._DIM_MS = 1000
        self.care._OFF_MS = 2000
        self.care._DIM = 4
        self.care._CHROME_AFTER = 5000
        self.care._CHROME_PERIOD = 1000
        self.care._CHROME_HIDE = 800
        self.care._SHIFT_MS = 1000
        self.care._AUTOSAVE_MS = 300000
        self.kb = FakeKB()
        self.care.care.bind(self.kb)
        self.care.care.session_start = 0
        self.care.care.last_input = 0
        self.care.care.blanked = self.care.care.dimmed = False
        self.care.care._bkl = 40
        self.care.care.enabled = True

    def test_aggressive_chrome_mostly_hidden(self):
        with mock.patch.object(self.care, "_ticks", return_value=5500):
            # phase 500 → hidden (hide first 800 of 1000)
            self.assertFalse(self.care.care.chrome_visible())
        with mock.patch.object(self.care, "_ticks", return_value=5900):
            self.assertTrue(self.care.care.chrome_visible())

    def test_idle_off_and_wake(self):
        with mock.patch.object(self.care, "_ticks", return_value=2500):
            self.care.care.tick()
            self.assertEqual(self.kb.level, 0)
        with mock.patch.object(self.care, "_ticks", return_value=2600):
            self.care.care.note()
            self.assertEqual(self.kb.level, 40)

    def test_load_config(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "uf2_care.json"
            path.write_text(
                json.dumps(
                    {
                        "dim_ms": 1111,
                        "off_ms": 2222,
                        "autosave_ms": 300000,
                        "chrome_hide_ms": 900,
                    }
                )
            )
            used = self.care.load_config(str(path))
            self.assertEqual(used, str(path))
            self.assertEqual(self.care._DIM_MS, 1111)
            self.assertEqual(self.care._OFF_MS, 2222)
            self.assertEqual(self.care._AUTOSAVE_MS, 300000)

    def test_autosave_due(self):
        self.care._AUTOSAVE_MS = 1000
        with mock.patch.object(self.care, "_ticks", return_value=2000):
            self.assertTrue(self.care.care.autosave_due(500))
            self.assertFalse(self.care.care.autosave_due(1500))

    def test_battery_low_earlier_dim(self):
        self.care._DIM_MS = 30000
        self.care._OFF_MS = 60000
        self.care._BATT_LOW_MV = 3500
        self.care._BATT_LOW_DIM_MS = 10000
        self.care._BATT_LOW_OFF_MS = 25000
        self.kb.battery_mv = 3400

        def batt():
            return self.kb.battery_mv

        self.kb.battery = batt
        dim, off = self.care.effective_idle_ms()
        self.assertEqual(dim, 10000)
        self.assertEqual(off, 25000)
        with mock.patch.object(self.care, "_ticks", return_value=12000):
            self.care.care.last_input = 0
            self.care.care.tick()
            self.assertTrue(self.care.care.dimmed)
            self.assertEqual(self.kb.level, 4)

    def test_battery_ok_keeps_normal_dim(self):
        self.care._DIM_MS = 30000
        self.care._OFF_MS = 60000
        self.care._BATT_LOW_MV = 3500
        self.care._BATT_LOW_DIM_MS = 10000
        self.kb.battery_mv = 3700
        self.kb.battery = lambda: self.kb.battery_mv
        dim, off = self.care.effective_idle_ms()
        self.assertEqual(dim, 30000)
        self.assertEqual(off, 60000)

    def test_load_config_batt_low(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "uf2_care.json"
            path.write_text(
                json.dumps(
                    {
                        "batt_low_mv": 3300,
                        "batt_low_dim_ms": 5000,
                        "batt_low_off_ms": 15000,
                    }
                )
            )
            self.care.load_config(str(path))
            self.assertEqual(self.care._BATT_LOW_MV, 3300)
            self.assertEqual(self.care._BATT_LOW_DIM_MS, 5000)
            self.assertEqual(self.care._BATT_LOW_OFF_MS, 15000)

    def test_parse_care_header_and_overrides(self):
        ov = self.care.parse_care_header("# uf2:care dim_ms=120000 off_ms=180000\nprint(1)\n")
        self.assertEqual(ov["dim_ms"], 120000)
        self.care.apply_overrides(ov)
        dim, off = self.care.effective_idle_ms()
        self.assertEqual(dim, 120000)
        self.assertEqual(off, 180000)
        self.care.clear_overrides()

    def test_shift_invert_phases(self):
        self.care._SHIFT_MS = 1000
        self.care._SHIFT_INVERT = True
        self.care.care.session_start = 0
        with mock.patch.object(self.care, "_ticks", return_value=500):
            self.assertEqual(self.care.care.pixel_shift(), 0)
        with mock.patch.object(self.care, "_ticks", return_value=1500):
            self.assertEqual(self.care.care.pixel_shift(), 1)
        with mock.patch.object(self.care, "_ticks", return_value=2500):
            # step=2 → base 0, invert on → 1
            self.assertEqual(self.care.care.pixel_shift(), 1)
        with mock.patch.object(self.care, "_ticks", return_value=3500):
            # step=3 → base 1, invert on → 0
            self.assertEqual(self.care.care.pixel_shift(), 0)

    def test_styles_fg_only(self):
        import default_style

        for k, v in default_style.syntax_style.items():
            self.assertNotIn(";4", v, msg=k)


class ErrJumpTests(unittest.TestCase):
    def test_parse_and_record(self):
        import importlib
        import errjump

        ej = importlib.reload(errjump)
        ej.clear()

        class E(Exception):
            pass

        # fabricate via record on a real raise
        try:
            raise ValueError("boom")
        except ValueError as e:
            ej.record(e, default_file="apps/x.py")
        # may or may not get line from traceback depending on host format
        self.assertTrue(ej.LAST["msg"])


if __name__ == "__main__":
    unittest.main()
