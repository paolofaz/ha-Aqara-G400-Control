import unittest

from custom_components.aqara_g400_control.api import Period


class TestPeriod(unittest.TestCase):
    def test_confirmed_original(self):
        self.assertEqual(Period.decode(5162641), Period(1260, 840, False))

    def test_confirmed_suppression(self):
        self.assertEqual(Period(0, 1439, True).encode(), 2878)

    def test_roundtrip(self):
        for start in range(1440):
            for end in (0, 1, 720, 1439):
                for enabled in (True, False):
                    period = Period(start, end, enabled)
                    self.assertEqual(Period.decode(period.encode()), period)

    def test_bad_values(self):
        for value in (-1, 1440 << 12, 1440 << 1):
            with self.assertRaises(ValueError):
                Period.decode(value)
