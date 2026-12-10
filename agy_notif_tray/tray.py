"""Win32 tray icon controller and event loop for agy-notif-tray."""

from __future__ import annotations

import ctypes
import uuid
import winreg
from ctypes import wintypes

from .config import Mode, load_mode, next_mode, save_mode, should_enable_notifications
from .icons import create_state_icon, destroy_icon
from .registry import set_notifications_enabled
from .window_state import are_all_windows_minimized, is_input_desktop_locked

_WM_DESTROY = 0x0002
_WM_COMMAND = 0x0111
_WM_TIMER = 0x0113
_WM_WTSSESSION_CHANGE = 0x02B1
_WM_APP = 0x8000
_WM_TRAYICON = _WM_APP + 1
_WM_LBUTTONUP = 0x0202
_WM_RBUTTONUP = 0x0205
_WM_CONTEXTMENU = 0x007B

_WTS_SESSION_LOCK = 0x7
_WTS_SESSION_UNLOCK = 0x8
_NOTIFY_FOR_THIS_SESSION = 0

_NIM_ADD = 0x00000000
_NIM_MODIFY = 0x00000001
_NIM_DELETE = 0x00000002
_NIF_MESSAGE = 0x00000001
_NIF_ICON = 0x00000002
_NIF_TIP = 0x00000004
_NIF_GUID = 0x00000020

_MF_STRING = 0x00000000
_MF_CHECKED = 0x00000008
_MF_SEPARATOR = 0x00000800
_TPM_RIGHTBUTTON = 0x0002
_TPM_RETURNCMD = 0x0100

_TIMER_ID = 1
_POLL_MS = 1500
_CMD_AUTO = 1001
_CMD_ON = 1002
_CMD_OFF = 1003
_CMD_EXIT = 1004
_ERROR_ALREADY_EXISTS = 183
_TRAY_GUID = uuid.UUID("{7A6C4B5E-9F21-4D88-B2C1-0F3E4A9D81C2}")

_WNDPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)


class _WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", _WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


class _NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", ctypes.c_byte * 16),
        ("hBalloonIcon", wintypes.HICON),
    ]


_user32 = ctypes.windll.user32
_shell32 = ctypes.windll.shell32
_kernel32 = ctypes.windll.kernel32
_wtsapi32 = ctypes.windll.wtsapi32

_user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_user32.DefWindowProcW.restype = ctypes.c_ssize_t
_user32.RegisterClassExW.argtypes = [ctypes.POINTER(_WNDCLASSEXW)]
_user32.RegisterClassExW.restype = wintypes.ATOM
_user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
]
_user32.CreateWindowExW.restype = wintypes.HWND
_user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
_user32.RegisterWindowMessageW.restype = wintypes.UINT
_user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
_user32.KillTimer.argtypes = [wintypes.HWND, ctypes.c_size_t]
_user32.CreatePopupMenu.restype = wintypes.HMENU
_user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
_user32.TrackPopupMenu.argtypes = [
    wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, wintypes.HWND, ctypes.c_void_p,
]
_user32.DestroyMenu.argtypes = [wintypes.HMENU]
_user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_user32.DestroyWindow.argtypes = [wintypes.HWND]
_user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
_user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
_user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
_user32.PostQuitMessage.argtypes = [ctypes.c_int]
_shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(_NOTIFYICONDATAW)]
_shell32.Shell_NotifyIconW.restype = wintypes.BOOL
_wtsapi32.WTSRegisterSessionNotification.argtypes = [wintypes.HWND, wintypes.DWORD]
_wtsapi32.WTSUnRegisterSessionNotification.argtypes = [wintypes.HWND]
_kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
_kernel32.CreateMutexW.restype = wintypes.HANDLE


def _promote_tray_icon() -> None:
    """Best-effort attempt to promote this icon out of the Windows 11 overflow menu."""
    base = r"Control Panel\NotifyIconSettings"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base, 0, winreg.KEY_READ) as root:
            idx = 0
            while True:
                try:
                    sub = winreg.EnumKey(root, idx)
                    idx += 1
                except OSError:
                    break
                with winreg.OpenKey(
                    root, sub, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE
                ) as entry:
                    try:
                        guid_val, _ = winreg.QueryValueEx(entry, "IconGuid")
                        if str(_TRAY_GUID).lower() in str(guid_val).lower():
                            winreg.SetValueEx(entry, "IsPromoted", 0, winreg.REG_DWORD, 1)
                            return
                    except FileNotFoundError:
                        pass
    except OSError:
        pass


class TrayController:
    """Manages the hidden message window, tray icon, and notification mode loop."""

    def __init__(self) -> None:
        self._mode: Mode = load_mode()
        self._session_locked = False
        self._effective_enabled: bool | None = None
        self._last_icon_kind: str | None = None
        self._hwnd: wintypes.HWND | None = None
        self._use_guid = True
        self._taskbar_created_msg = _user32.RegisterWindowMessageW("TaskbarCreated")
        self._icons = {
            "on": create_state_icon("on"),
            "off": create_state_icon("off"),
            "auto_active": create_state_icon("auto_active"),
            "auto_muted": create_state_icon("auto_muted"),
        }
        self._wndproc_ref = _WNDPROC(self._wndproc)

    def _icon_kind_and_tip(self, enabled: bool) -> tuple[str, str]:
        if self._mode == "on":
            return "on", "Antigravity Notifications: On"
        if self._mode == "off":
            return "off", "Antigravity Notifications: Off"
        if enabled:
            return "auto_active", "Antigravity Notifications: Auto (Active)"
        return "auto_muted", "Antigravity Notifications: Auto (Muted)"

    def _build_nid(self, icon_kind: str, tip: str) -> _NOTIFYICONDATAW:
        nid = _NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(_NOTIFYICONDATAW)
        nid.hWnd = self._hwnd
        nid.uID = 0 if self._use_guid else 1
        nid.uFlags = _NIF_MESSAGE | _NIF_ICON | _NIF_TIP | (_NIF_GUID if self._use_guid else 0)
        nid.uCallbackMessage = _WM_TRAYICON
        nid.hIcon = self._icons[icon_kind]
        nid.szTip = tip[:127]
        if self._use_guid:
            nid.guidItem = (ctypes.c_byte * 16).from_buffer_copy(_TRAY_GUID.bytes_le)
        return nid

    def _add_tray_icon(self) -> None:
        enabled = self._compute_enabled()
        kind, tip = self._icon_kind_and_tip(enabled)
        nid = self._build_nid(kind, tip)
        if not _shell32.Shell_NotifyIconW(_NIM_ADD, ctypes.byref(nid)):
            self._use_guid = False
            nid = self._build_nid(kind, tip)
            _shell32.Shell_NotifyIconW(_NIM_ADD, ctypes.byref(nid))
        self._last_icon_kind = kind
        _promote_tray_icon()

    def _compute_enabled(self) -> bool:
        if self._mode != "auto":
            return should_enable_notifications(self._mode, False, False)
        locked = self._session_locked or is_input_desktop_locked()
        minimized = True if locked else are_all_windows_minimized()
        return should_enable_notifications(self._mode, locked, minimized)

    def _sync_state(self, force_icon: bool = False) -> None:
        enabled = self._compute_enabled()
        if self._effective_enabled != enabled:
            set_notifications_enabled(enabled)
            self._effective_enabled = enabled
        kind, tip = self._icon_kind_and_tip(enabled)
        if force_icon or kind != self._last_icon_kind:
            nid = self._build_nid(kind, tip)
            _shell32.Shell_NotifyIconW(_NIM_MODIFY, ctypes.byref(nid))
            self._last_icon_kind = kind

    def _set_mode(self, mode: Mode) -> None:
        if self._mode != mode:
            self._mode = mode
            save_mode(mode)
        self._sync_state(force_icon=True)

    def _show_menu(self) -> None:
        menu = _user32.CreatePopupMenu()
        items = (
            (_CMD_AUTO, "Auto (Locked or All Minimized)", self._mode == "auto"),
            (_CMD_ON, "On (Always Enabled)", self._mode == "on"),
            (_CMD_OFF, "Off (Always Disabled)", self._mode == "off"),
        )
        for cmd_id, label, checked in items:
            flags = _MF_STRING | (_MF_CHECKED if checked else 0)
            _user32.AppendMenuW(menu, flags, cmd_id, label)
        _user32.AppendMenuW(menu, _MF_SEPARATOR, 0, None)
        _user32.AppendMenuW(menu, _MF_STRING, _CMD_EXIT, "Exit")

        pt = wintypes.POINT()
        _user32.GetCursorPos(ctypes.byref(pt))
        _user32.SetForegroundWindow(self._hwnd)
        cmd = _user32.TrackPopupMenu(
            menu, _TPM_RIGHTBUTTON | _TPM_RETURNCMD, pt.x, pt.y, 0, self._hwnd, None
        )
        _user32.DestroyMenu(menu)
        if cmd == _CMD_AUTO:
            self._set_mode("auto")
        elif cmd == _CMD_ON:
            self._set_mode("on")
        elif cmd == _CMD_OFF:
            self._set_mode("off")
        elif cmd == _CMD_EXIT:
            _user32.DestroyWindow(self._hwnd)

    def _wndproc(
        self, hwnd: wintypes.HWND, msg: int, wparam: int, lparam: int
    ) -> int:
        if msg == self._taskbar_created_msg:
            self._add_tray_icon()
            self._sync_state(force_icon=True)
            return 0
        if msg == _WM_TIMER and wparam == _TIMER_ID:
            self._sync_state()
            return 0
        if msg == _WM_WTSSESSION_CHANGE:
            if wparam == _WTS_SESSION_LOCK:
                self._session_locked = True
            elif wparam == _WTS_SESSION_UNLOCK:
                self._session_locked = False
            self._sync_state()
            return 0
        if msg == _WM_TRAYICON:
            if lparam == _WM_LBUTTONUP:
                self._set_mode(next_mode(self._mode))
            elif lparam in (_WM_RBUTTONUP, _WM_CONTEXTMENU):
                self._show_menu()
            return 0
        if msg == _WM_COMMAND:
            cmd = wparam & 0xFFFF
            if cmd == _CMD_EXIT:
                _user32.DestroyWindow(hwnd)
            return 0
        if msg == _WM_DESTROY:
            _user32.KillTimer(hwnd, _TIMER_ID)
            _wtsapi32.WTSUnRegisterSessionNotification(hwnd)
            nid = self._build_nid(self._last_icon_kind or "auto_muted", "")
            _shell32.Shell_NotifyIconW(_NIM_DELETE, ctypes.byref(nid))
            for hicon in self._icons.values():
                destroy_icon(hicon)
            _user32.PostQuitMessage(0)
            return 0
        return _user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def run(self) -> int:
        """Start the Win32 message loop; returns 0 when exited cleanly."""
        hinst = _kernel32.GetModuleHandleW(None)
        class_name = "AgyNotifTrayWindow"
        wc = _WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(_WNDCLASSEXW)
        wc.lpfnWndProc = self._wndproc_ref
        wc.hInstance = hinst
        wc.lpszClassName = class_name
        _user32.RegisterClassExW(ctypes.byref(wc))

        self._hwnd = _user32.CreateWindowExW(
            0, class_name, "agy-notif-tray", 0, 0, 0, 0, 0, None, None, hinst, None
        )
        _wtsapi32.WTSRegisterSessionNotification(self._hwnd, _NOTIFY_FOR_THIS_SESSION)
        self._add_tray_icon()
        self._sync_state(force_icon=True)
        _user32.SetTimer(self._hwnd, _TIMER_ID, _POLL_MS, None)

        msg = wintypes.MSG()
        while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            _user32.TranslateMessage(ctypes.byref(msg))
            _user32.DispatchMessageW(ctypes.byref(msg))
        return 0


def main() -> int:
    """Acquire single-instance mutex and run the tray controller."""
    mutex = _kernel32.CreateMutexW(None, False, "Local\\agy-notif-tray-singleton")
    if _kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
        return 0
    try:
        return TrayController().run()
    finally:
        if mutex:
            _kernel32.CloseHandle(mutex)
