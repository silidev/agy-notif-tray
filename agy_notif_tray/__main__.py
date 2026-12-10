"""Module entry point for python -m agy_notif_tray."""

from __future__ import annotations

import sys

from .tray import main

if __name__ == "__main__":
    sys.exit(main())
