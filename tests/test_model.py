import unittest

from custom_components.aqara_g400_control.model import (
    parse_batch, firmware_latest, manual_value, led_mode,
)
from custom_components.aqara_g400_control.api import AqaraError


class ModelTest(unittest.TestCase):
    def test_verified_batch(self):
        self.assertEqual(parse_batch({
            "14.21.85": "5162641", "8.0.2026": "-45", "8.0.2002": "6",
        }), {"led": 5162641, "rssi": -45, "reboot_count": 6})

    def test_missing_optional(self):
        self.assertIsNone(parse_batch({"14.21.85": "2878"})["rssi"])
        with self.assertRaises(AqaraError):
            parse_batch({})

    def test_manual(self):
        self.assertEqual(manual_value(5162641, "off"), 2878)
        self.assertEqual(manual_value(5162641, "on"), 5162641)
        self.assertEqual(manual_value(2878, "custom"), 2878)
        self.assertEqual(led_mode(2878, False), "off")
        self.assertEqual(led_mode(5162641, False), "on")
        self.assertEqual(led_mode(2878, True), "auto")

    def test_firmware(self):
        self.assertEqual(firmware_latest("old", []), "old")
        self.assertEqual(firmware_latest("old", [{
            "firmwareVersion": "old",
            "upgradeFirmware": {"firmwareVersion": "new"},
        }]), "new")
        self.assertIsNone(firmware_latest("old", [{
            "firmwareVersion": "other",
            "upgradeFirmware": {"firmwareVersion": "new"},
        }]))


class ReviewTests(unittest.TestCase):
    def test_explicit_manual_mode(self):
        self.assertEqual(led_mode(2878, False, True), "custom")
        self.assertEqual(led_mode(5162641, False, True), "custom")

    def test_reboot_reasons(self):
        from custom_components.aqara_g400_control.model import reboot_reason
        for raw, expected in (("1", "power_on"), ("0x12", "camera_hang"),
                              ("16", "button_long_press"), ("255", "unrecognized"),
                              (None, None)):
            self.assertEqual(reboot_reason(raw), expected)

    def test_firmware_availability(self):
        from custom_components.aqara_g400_control.model import firmware_available
        self.assertFalse(firmware_available("4.5.20_0030", "4.5.20_0030"))
        self.assertTrue(firmware_available("4.5.20_0030", "4.5.21_0001"))
        self.assertIsNone(firmware_available("4.5.20_0030", None))
        self.assertIsNone(firmware_available(None, "4.5.21_0001"))
