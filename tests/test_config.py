"""Unit tests for mode persistence and auto-mode decision logic."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agy_notif_tray.config import (
    DEFAULT_MODE,
    load_mode,
    next_mode,
    save_mode,
    should_enable_notifications,
)


class TestConfig(unittest.TestCase):
    def test_load_missing_returns_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_mode(Path(tmp) / "missing.json"), DEFAULT_MODE)

    def test_save_and_load_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "state.json"
            save_mode("off", path)
            self.assertEqual(load_mode(path), "off")

    def test_invalid_mode_falls_back_to_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            path.write_text('{"mode": "bogus"}', encoding="utf-8")
            self.assertEqual(load_mode(path), DEFAULT_MODE)

    def test_next_mode_cycles(self) -> None:
        self.assertEqual(next_mode("auto"), "on")
        self.assertEqual(next_mode("on"), "off")
        self.assertEqual(next_mode("off"), "auto")

    def test_should_enable_notifications(self) -> None:
        self.assertTrue(should_enable_notifications("on", False, False))
        self.assertFalse(should_enable_notifications("off", True, True))
        self.assertFalse(should_enable_notifications("auto", False, False))
        self.assertTrue(should_enable_notifications("auto", True, False))
        self.assertTrue(should_enable_notifications("auto", False, True))
        self.assertTrue(should_enable_notifications("auto", True, True))


if __name__ == "__main__":
    unittest.main()
