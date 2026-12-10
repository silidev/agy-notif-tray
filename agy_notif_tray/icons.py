"""In-memory Win32 HICON generator for tray icon states."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

_SIZE = 16
_BI_RGB = 0
_DIB_RGB_COLORS = 0

_GLYPH_A = (
    "  ###  ",
    " #   # ",
    "#     #",
    "#######",
    "#     #",
    "#     #",
    "#     #",
)


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class _ICONINFO(ctypes.Structure):
    _fields_ = [
        ("fIcon", wintypes.BOOL),
        ("xHotspot", wintypes.DWORD),
        ("yHotspot", wintypes.DWORD),
        ("hbmMask", wintypes.HBITMAP),
        ("hbmColor", wintypes.HBITMAP),
    ]


_gdi32 = ctypes.windll.gdi32
_user32 = ctypes.windll.user32

_gdi32.CreateDIBSection.argtypes = [
    wintypes.HDC,
    ctypes.POINTER(_BITMAPINFOHEADER),
    wintypes.UINT,
    ctypes.POINTER(ctypes.c_void_p),
    wintypes.HANDLE,
    wintypes.DWORD,
]
_gdi32.CreateDIBSection.restype = wintypes.HBITMAP
_gdi32.CreateBitmap.argtypes = [
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
    wintypes.UINT,
    ctypes.c_void_p,
]
_gdi32.CreateBitmap.restype = wintypes.HBITMAP
_gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
_user32.CreateIconIndirect.argtypes = [ctypes.POINTER(_ICONINFO)]
_user32.CreateIconIndirect.restype = wintypes.HICON
_user32.DestroyIcon.argtypes = [wintypes.HICON]


def _render_pixels(kind: str) -> bytes:
    """Return 16x16 BGRA premultiplied-alpha pixels for the requested icon state."""
    bg_colors = {
        "on": (46, 160, 67),       # green
        "off": (110, 118, 129),    # muted gray
        "auto_active": (31, 136, 229),   # bright blue
        "auto_muted": (45, 79, 128),     # slate blue
    }
    r, g, b = bg_colors[kind]
    buf = bytearray(_SIZE * _SIZE * 4)

    for y in range(_SIZE):
        for x in range(_SIZE):
            dx = x - 7.5
            dy = y - 7.5
            dist2 = dx * dx + dy * dy
            if dist2 > 58.0:
                continue
            pr, pg, pb, pa = r, g, b, 255
            if kind == "on" and dist2 <= 9.0:
                pr, pg, pb = 255, 255, 255
            elif kind == "off" and abs((x + y) - 15) <= 1 and dist2 <= 44.0:
                pr, pg, pb = 235, 64, 52
            elif kind.startswith("auto"):
                gx, gy = x - 4, y - 5
                if 0 <= gy < len(_GLYPH_A) and 0 <= gx < len(_GLYPH_A[0]):
                    if _GLYPH_A[gy][gx] == "#":
                        pr, pg, pb = 255, 255, 255
                if kind == "auto_active" and (x - 12.5) ** 2 + (y - 3.5) ** 2 <= 4.5:
                    pr, pg, pb = 80, 230, 110

            idx = (y * _SIZE + x) * 4
            buf[idx] = pb
            buf[idx + 1] = pg
            buf[idx + 2] = pr
            buf[idx + 3] = pa
    return bytes(buf)


def create_state_icon(kind: str) -> wintypes.HICON:
    """Create a 16x16 Win32 HICON for one of: on, off, auto_active, auto_muted."""
    bmi = _BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
    bmi.biWidth = _SIZE
    bmi.biHeight = -_SIZE  # top-down DIB
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    bmi.biCompression = _BI_RGB

    bits_ptr = ctypes.c_void_p()
    hbm_color = _gdi32.CreateDIBSection(
        None, ctypes.byref(bmi), _DIB_RGB_COLORS, ctypes.byref(bits_ptr), None, 0
    )
    pixels = _render_pixels(kind)
    ctypes.memmove(bits_ptr, pixels, len(pixels))
    hbm_mask = _gdi32.CreateBitmap(_SIZE, _SIZE, 1, 1, None)

    info = _ICONINFO()
    info.fIcon = True
    info.hbmMask = hbm_mask
    info.hbmColor = hbm_color
    hicon = _user32.CreateIconIndirect(ctypes.byref(info))

    _gdi32.DeleteObject(hbm_color)
    _gdi32.DeleteObject(hbm_mask)
    return hicon


def destroy_icon(hicon: wintypes.HICON) -> None:
    """Release a Win32 HICON handle."""
    if hicon:
        _user32.DestroyIcon(hicon)
