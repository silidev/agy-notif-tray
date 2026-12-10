# AGENTS.md — agy-notif-tray

## Architecture

Dependency-free Python 3.11+ Windows system tray application (`ctypes` + `winreg`):

- `agy_notif_tray/config.py`: Persists the selected mode (`auto`, `on`, `off`) in `%LOCALAPPDATA%\agy-notif-tray\state.json` (kept out of the synced repo) and provides pure mode-cycling and decision helpers (`should_enable_notifications`).
- `agy_notif_tray/registry.py`: Reads and writes `HKCU\Software\Microsoft\Windows\CurrentVersion\Notifications\Settings\electron.app.Antigravity\Enabled` (`REG_DWORD`) only when the value actually changes.
- `agy_notif_tray/window_state.py`: Detects screen lock (`OpenInputDesktop` + `GetUserObjectInformationW`) and whether all visible, non-tool, non-cloaked, non-shell top-level windows are minimized (`EnumWindows` + `DwmGetWindowAttribute` + `IsIconic`).
- `agy_notif_tray/icons.py`: Generates 16x16 ARGB Win32 `HICON`s in memory (`CreateDIBSection` + `CreateIconIndirect`) for `on`, `off`, `auto_active`, and `auto_muted`.
- `agy_notif_tray/tray.py`: Runs the hidden Win32 message window (`Shell_NotifyIconW` with fixed `guidItem` + `NIF_GUID`, `WTSRegisterSessionNotification`, `TaskbarCreated` recovery, `SetTimer` polling every 1500 ms, single-instance mutex, and best-effort `NotifyIconSettings\IsPromoted` registry promotion).

## Testing

Run unit tests without modifying the live Registry or creating GUI windows:

```powershell
python -m unittest discover -s tests -v
```
