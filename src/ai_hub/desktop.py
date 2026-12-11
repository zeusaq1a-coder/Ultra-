from __future__ import annotations

from .config import settings


def _pyautogui():
    if not settings.enable_desktop:
        raise PermissionError("Desktop control is disabled. Set AI_HUB_ENABLE_DESKTOP=true locally to enable it.")
    try:
        import pyautogui
    except ImportError as exc:
        raise RuntimeError("Desktop extra is missing. Install with: pip install -e '.[desktop]'") from exc
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.15
    return pyautogui


def click(x: int, y: int) -> dict:
    gui = _pyautogui()
    width, height = gui.size()
    if x < 0 or y < 0 or x >= width or y >= height:
        raise ValueError(f"Coordinates must be inside the current screen ({width}x{height}).")
    gui.click(x, y)
    return {"clicked": [x, y], "screen": [width, height]}


def type_text(text: str) -> dict:
    if len(text) > 2000:
        raise ValueError("Desktop text input is limited to 2,000 characters per call.")
    _pyautogui().write(text, interval=0.02)
    return {"typed_characters": len(text)}


def hotkey(keys: list[str]) -> dict:
    if not keys or len(keys) > 4:
        raise ValueError("Provide between 1 and 4 hotkey keys.")
    _pyautogui().hotkey(*keys)
    return {"hotkey": keys}


def screenshot(filename: str = "desktop.png") -> dict:
    from pathlib import Path

    gui = _pyautogui()
    settings.results_dir.mkdir(parents=True, exist_ok=True)
    target = settings.results_dir / Path(filename).name
    gui.screenshot().save(target)
    return {"screenshot": str(target)}
