"""Small Windows window-frame tweaks (no-ops elsewhere).

AirDops windows are always opaque. Rounded corners come from Windows 11's own
window manager (DWM), not from a see-through window with a painted shape.
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QWidget

DWMWA_USE_IMMERSIVE_DARK_MODE = 20  # 19 on early Windows 10 builds
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWCP_ROUND = 2
DWMWCP_ROUNDSMALL = 3


def _set_attr(widget: QWidget, attr: int, value: int) -> bool:
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        v = ctypes.c_int(value)
        hwnd = ctypes.c_void_p(int(widget.winId()))
        return ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v)) == 0
    except Exception:  # noqa: BLE001
        return False


def dark_title_bar(widget: QWidget, dark: bool) -> None:
    for attr in (DWMWA_USE_IMMERSIVE_DARK_MODE, 19):
        if _set_attr(widget, attr, 1 if dark else 0):
            return


def round_corners(widget: QWidget, small: bool = False) -> bool:
    """Ask Windows 11 to round a frameless window's corners (solid, anti-aliased)."""
    return _set_attr(widget, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUNDSMALL if small else DWMWCP_ROUND)
