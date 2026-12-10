"""Unit tests for Registry notification helper using mocked winreg."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from agy_notif_tray import registry


class TestRegistry(unittest.TestCase):
    @patch("agy_notif_tray.registry.winreg.OpenKey")
    def test_get_notifications_enabled_reads_dword(self, mock_open: MagicMock) -> None:
        key_ctx = MagicMock()
        mock_open.return_value.__enter__.return_value = key_ctx
        with patch("agy_notif_tray.registry.winreg.QueryValueEx", return_value=(0, 4)):
            self.assertFalse(registry.get_notifications_enabled())
        with patch("agy_notif_tray.registry.winreg.QueryValueEx", return_value=(1, 4)):
            self.assertTrue(registry.get_notifications_enabled())

    @patch("agy_notif_tray.registry.winreg.OpenKey", side_effect=FileNotFoundError)
    def test_get_notifications_enabled_defaults_true_when_missing(
        self, _mock_open: MagicMock
    ) -> None:
        self.assertTrue(registry.get_notifications_enabled())

    @patch("agy_notif_tray.registry.winreg.SetValueEx")
    @patch("agy_notif_tray.registry.winreg.QueryValueEx", return_value=(0, 4))
    @patch("agy_notif_tray.registry.winreg.CreateKeyEx")
    def test_set_notifications_skips_write_when_unchanged(
        self,
        mock_create: MagicMock,
        _mock_query: MagicMock,
        mock_set: MagicMock,
    ) -> None:
        mock_create.return_value.__enter__.return_value = MagicMock()
        changed = registry.set_notifications_enabled(False)
        self.assertFalse(changed)
        mock_set.assert_not_called()

    @patch("agy_notif_tray.registry.winreg.SetValueEx")
    @patch("agy_notif_tray.registry.winreg.QueryValueEx", return_value=(0, 4))
    @patch("agy_notif_tray.registry.winreg.CreateKeyEx")
    def test_set_notifications_writes_when_changed(
        self,
        mock_create: MagicMock,
        _mock_query: MagicMock,
        mock_set: MagicMock,
    ) -> None:
        key_ctx = MagicMock()
        mock_create.return_value.__enter__.return_value = key_ctx
        changed = registry.set_notifications_enabled(True)
        self.assertTrue(changed)
        mock_set.assert_called_once()


if __name__ == "__main__":
    unittest.main()
