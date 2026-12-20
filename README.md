# agy-notif-tray

A lightweight Windows system tray toggle for Antigravity desktop toast notifications.

## Motivation

When working actively at the PC, Antigravity task-completion toast notifications can be distracting, while away from the keyboard or with all windows minimized they are genuinely helpful. `agy-notif-tray` puts a single icon in the Windows taskbar so you can switch between `Auto`, `On`, and `Off` with one click.

## Usage

Run `run.pyw` with `pythonw.exe` (no console window):

```powershell
pythonw.exe run.pyw
```

- **Left-click** the tray icon to cycle modes: `Auto` -> `On` -> `Off` -> `Auto`.
- **Right-click** the tray icon to pick a mode directly or **Exit**:
  - **Auto (Locked or All Minimized):** Enables Antigravity Windows notifications when the screen is locked or all normal application windows are minimized; mutes them while you are actively working in open windows.
  - **On (Always Enabled):** Always keeps Antigravity Windows notifications enabled.
  - **Off (Always Disabled):** Always keeps Antigravity Windows notifications disabled.

Your selected mode is stored locally in `%LOCALAPPDATA%\agy-notif-tray\state.json`.

## Pinning on Windows 11

If Windows 11 places the icon in the taskbar overflow menu (`^`) on first launch, open **Settings > Personalization > Taskbar > Other system tray icons** and toggle **agy-notif-tray** (or `pythonw.exe`) to **On**.

## Tested Environment

Tested on Windows 10 Pro (build 19045) with Python 3.11.9.

## More Antigravity Tools

This project is part of [agyTools](https://github.com/silidev/agyTools) — a collection of tools and plugins for Google Antigravity. Check out the full list there for more utilities.
- Searchable web catalog: [silidev.github.io](https://silidev.github.io/#antigravity)
