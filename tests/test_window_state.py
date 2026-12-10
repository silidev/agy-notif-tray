"""Unit tests for window filtering logic."""

from __future__ import annotations

import unittest

from agy_notif_tray.window_state import is_relevant_open_window


class TestWindowState(unittest.TestCase):
    def test_normal_visible_window_counts_as_open(self) -> None:
        self.assertTrue(
            is_relevant_open_window(
                visible=True,
                minimized=False,
                ex_style=0,
                cloaked=0,
                class_name="Chrome_WidgetWin_1",
                title_length=12,
                width=1200,
                height=800,
            )
        )

    def test_minimized_hidden_tool_cloaked_and_shell_windows_ignored(self) -> None:
        cases = [
            dict(visible=False, minimized=False, ex_style=0, cloaked=0, class_name="Notepad", title_length=5, width=500, height=400),
            dict(visible=True, minimized=True, ex_style=0, cloaked=0, class_name="Notepad", title_length=5, width=500, height=400),
            dict(visible=True, minimized=False, ex_style=0x00000080, cloaked=0, class_name="TkTopLevel", title_length=5, width=300, height=400),
            dict(visible=True, minimized=False, ex_style=0, cloaked=1, class_name="ApplicationFrameWindow", title_length=8, width=800, height=600),
            dict(visible=True, minimized=False, ex_style=0, cloaked=0, class_name="Shell_TrayWnd", title_length=4, width=1920, height=48),
            dict(visible=True, minimized=False, ex_style=0, cloaked=0, class_name="Notepad", title_length=0, width=500, height=400),
            dict(visible=True, minimized=False, ex_style=0, cloaked=0, class_name="Notepad", title_length=5, width=0, height=400),
        ]
        for kwargs in cases:
            self.assertFalse(is_relevant_open_window(**kwargs))


if __name__ == "__main__":
    unittest.main()
