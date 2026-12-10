"""Windowless launcher for pythonw.exe."""

from __future__ import annotations

import sys

from agy_notif_tray.tray import main

if __name__ == "__main__":
    sys.exit(main())
