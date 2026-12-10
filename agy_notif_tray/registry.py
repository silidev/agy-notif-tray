"""Windows Registry helper for Antigravity toast notification settings."""

from __future__ import annotations

import winreg

ANTIGRAVITY_NOTIF_SUBKEY = (
    r"Software\Microsoft\Windows\CurrentVersion\Notifications\Settings\electron.app.Antigravity"
)


def get_notifications_enabled(subkey: str = ANTIGRAVITY_NOTIF_SUBKEY) -> bool:
    """Return True if Windows notifications for Antigravity are enabled."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, "Enabled")
            return int(value) != 0
    except FileNotFoundError:
        return True
    except OSError:
        return True


def set_notifications_enabled(
    enabled: bool,
    subkey: str = ANTIGRAVITY_NOTIF_SUBKEY,
) -> bool:
    """Set Windows notification Enabled DWORD for Antigravity; return True if changed."""
    desired = 1 if enabled else 0
    try:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER,
            subkey,
            0,
            winreg.KEY_READ | winreg.KEY_SET_VALUE,
        ) as key:
            try:
                existing, _ = winreg.QueryValueEx(key, "Enabled")
                if int(existing) == desired:
                    return False
            except FileNotFoundError:
                pass
            winreg.SetValueEx(key, "Enabled", 0, winreg.REG_DWORD, desired)
            return True
    except OSError:
        return False
