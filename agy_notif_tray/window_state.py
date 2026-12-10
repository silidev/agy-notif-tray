"""Win32 helpers to detect screen lock and whether all normal windows are minimized."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

_GWL_EXSTYLE = -20
_WS_EX_TOOLWINDOW = 0x00000080
_DWMWA_CLOAKED = 14
_DESKTOP_READOBJECTS = 0x0001
_UOI_NAME = 2

_IGNORED_CLASSES = frozenset(
    {
        "Progman",
        "WorkerW",
        "Shell_TrayWnd",
        "Shell_SecondaryTrayWnd",
        "NotifyIconOverflowWindow",
        "TopLevelWindowForOverflowXamlIsland",
        "Shell_InputSwitchTopLevelWindow",
    }
)

_user32 = ctypes.windll.user32
_dwmapi = ctypes.windll.dwmapi

_WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

_user32.EnumWindows.argtypes = [_WNDENUMPROC, wintypes.LPARAM]
_user32.EnumWindows.restype = wintypes.BOOL
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.IsWindowVisible.restype = wintypes.BOOL
_user32.IsIconic.argtypes = [wintypes.HWND]
_user32.IsIconic.restype = wintypes.BOOL
_user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.GetWindowLongW.restype = ctypes.c_long
_user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_user32.GetWindowTextLengthW.restype = ctypes.c_int
_user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetClassNameW.restype = ctypes.c_int
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_user32.GetWindowRect.restype = wintypes.BOOL
_user32.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_user32.OpenInputDesktop.restype = wintypes.HANDLE
_user32.CloseDesktop.argtypes = [wintypes.HANDLE]
_user32.CloseDesktop.restype = wintypes.BOOL
_user32.GetUserObjectInformationW.argtypes = [
    wintypes.HANDLE,
    ctypes.c_int,
    wintypes.LPVOID,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
_user32.GetUserObjectInformationW.restype = wintypes.BOOL
_dwmapi.DwmGetWindowAttribute.argtypes = [
    wintypes.HWND,
    wintypes.DWORD,
    wintypes.LPVOID,
    wintypes.DWORD,
]
_dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long


def is_relevant_open_window(
    visible: bool,
    minimized: bool,
    ex_style: int,
    cloaked: int,
    class_name: str,
    title_length: int,
    width: int,
    height: int,
) -> bool:
    """Return True if a window represents an active, non-minimized user window."""
    if not visible or minimized:
        return False
    if ex_style & _WS_EX_TOOLWINDOW:
        return False
    if cloaked != 0:
        return False
    if class_name in _IGNORED_CLASSES:
        return False
    if title_length <= 0 or width <= 0 or height <= 0:
        return False
    return True


def is_input_desktop_locked() -> bool:
    """Return True when the active input desktop is not the unlocked Default desktop."""
    hdesk = _user32.OpenInputDesktop(0, False, _DESKTOP_READOBJECTS)
    if not hdesk:
        return True
    try:
        buf = ctypes.create_unicode_buffer(128)
        needed = wintypes.DWORD(0)
        ok = _user32.GetUserObjectInformationW(
            hdesk,
            _UOI_NAME,
            buf,
            ctypes.sizeof(buf),
            ctypes.byref(needed),
        )
        if not ok:
            return False
        return buf.value.lower() != "default"
    finally:
        _user32.CloseDesktop(hdesk)


def are_all_windows_minimized() -> bool:
    """Return True if no visible, non-minimized normal application window exists."""
    found_open = False
    class_buf = ctypes.create_unicode_buffer(256)
    rect = wintypes.RECT()
    cloaked = wintypes.DWORD(0)

    def _callback(hwnd: int, _lparam: int) -> bool:
        nonlocal found_open
        visible = bool(_user32.IsWindowVisible(hwnd))
        if not visible:
            return True
        minimized = bool(_user32.IsIconic(hwnd))
        if minimized:
            return True
        ex_style = _user32.GetWindowLongW(hwnd, _GWL_EXSTYLE)
        title_len = _user32.GetWindowTextLengthW(hwnd)
        _user32.GetClassNameW(hwnd, class_buf, 256)
        _user32.GetWindowRect(hwnd, ctypes.byref(rect))
        cloaked.value = 0
        _dwmapi.DwmGetWindowAttribute(
            hwnd, _DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked)
        )
        if is_relevant_open_window(
            visible=visible,
            minimized=minimized,
            ex_style=ex_style,
            cloaked=cloaked.value,
            class_name=class_buf.value,
            title_length=title_len,
            width=rect.right - rect.left,
            height=rect.bottom - rect.top,
        ):
            found_open = True
            return False
        return True

    _user32.EnumWindows(_WNDENUMPROC(_callback), 0)
    return not found_open
