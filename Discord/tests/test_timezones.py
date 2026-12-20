# Copyright (c) 2026 Quello. All rights reserved.
import unittest
from zoneinfo import ZoneInfoNotFoundError
from timezone_utils import load_timezone


class TimezoneTests(unittest.TestCase):
    def test_yekaterinburg(self):
        self.assertEqual(load_timezone("Asia/Yekaterinburg").key, "Asia/Yekaterinburg")

    def test_helsinki(self):
        self.assertEqual(load_timezone("Europe/Helsinki").key, "Europe/Helsinki")

    def test_whitespace_is_trimmed(self):
        self.assertEqual(load_timezone("  Asia/Yekaterinburg  ").key, "Asia/Yekaterinburg")

    def test_zero_width_characters_are_removed(self):
        self.assertEqual(load_timezone("Asia/Ye\u200bkaterinburg").key, "Asia/Yekaterinburg")

    def test_invalid_timezone_is_rejected(self):
        with self.assertRaises(ZoneInfoNotFoundError):
            load_timezone("Not/A_Real_Zone")


if __name__ == "__main__":
    unittest.main()
