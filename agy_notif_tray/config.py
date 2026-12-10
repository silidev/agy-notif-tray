"""State persistence and notification mode logic."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

Mode = Literal["auto", "on", "off"]
VALID_MODES: tuple[Mode, ...] = ("auto", "on", "off")
DEFAULT_MODE: Mode = "auto"


def get_state_path() -> Path:
    """Return the per-user local state file path outside the synced repo."""
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    return base / "agy-notif-tray" / "state.json"


def load_mode(state_path: Path | None = None) -> Mode:
    """Load the persisted notification mode, falling back to DEFAULT_MODE."""
    path = state_path or get_state_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        mode = data.get("mode")
        if mode in VALID_MODES:
            return mode
    except (OSError, ValueError, TypeError):
        pass
    return DEFAULT_MODE


def save_mode(mode: Mode, state_path: Path | None = None) -> None:
    """Persist the selected notification mode to local app data."""
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported mode: {mode}")
    path = state_path or get_state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"mode": mode}, indent=2) + "\n", encoding="utf-8")


def next_mode(current: Mode) -> Mode:
    """Cycle through modes on left-click: auto -> on -> off -> auto."""
    idx = VALID_MODES.index(current)
    return VALID_MODES[(idx + 1) % len(VALID_MODES)]


def should_enable_notifications(
    mode: Mode,
    screen_locked: bool,
    all_minimized: bool,
) -> bool:
    """Decide whether Antigravity Windows notifications should be enabled."""
    if mode == "on":
        return True
    if mode == "off":
        return False
    return screen_locked or all_minimized
