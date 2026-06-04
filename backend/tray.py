"""Системный трей: сворачивание приложения в трей при закрытии окна."""
from __future__ import annotations

import threading
from typing import Callable, Optional

try:
    import pystray
    from pystray import MenuItem as Item
    from PIL import Image, ImageDraw
    _HAS_TRAY = True
except Exception:  # noqa: BLE001
    _HAS_TRAY = False


def _build_icon() -> "Image.Image":
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bg = (30, 35, 48)
    blue = (78, 161, 255)
    # bg square
    d.rectangle((8, 8, 56, 56), fill=bg)
    d.rectangle((10, 10, 54, 54), fill=blue)
    d.rectangle((12, 12, 52, 52), fill=bg)
    # monitor screen
    d.rectangle((18, 16, 46, 38), fill=(16, 20, 32))
    d.rectangle((19, 17, 45, 37), fill=blue, width=1)
    # bars
    d.rectangle((22, 24, 26, 34), fill=blue)
    d.rectangle((29, 26, 33, 34), fill=(78, 161, 255, 200))
    d.rectangle((36, 22, 40, 34), fill=(78, 161, 255, 150))
    # stand
    d.rectangle((27, 38, 37, 41), fill=(120, 140, 170))
    d.rectangle((23, 41, 41, 44), fill=(100, 120, 150))
    # live dot
    d.ellipse((42, 14, 46, 18), fill=(56, 211, 159))
    d.ellipse((41, 13, 47, 19), fill=(56, 211, 159, 80), width=1)
    return img


class TrayController:
    def __init__(self, on_show: Callable[[], None], on_quit: Callable[[], None], app_name: str = "Monitoring") -> None:
        self._on_show = on_show
        self._on_quit = on_quit
        self._app_name = app_name
        self._icon: Optional["pystray.Icon"] = None
        self._thread: Optional[threading.Thread] = None
        self._available = _HAS_TRAY

    @property
    def available(self) -> bool:
        return self._available

    def _menu(self):
        return pystray.Menu(
            Item("Открыть", lambda *_: self._on_show(), default=True),
            Item("Выход", lambda *_: self._on_quit()),
        )

    def start(self) -> None:
        if not self._available or self._icon:
            return
        self._icon = pystray.Icon(self._app_name, _build_icon(), self._app_name, self._menu())
        self._thread = threading.Thread(target=self._icon.run, daemon=True, name="tray")
        self._thread.start()

    def stop(self) -> None:
        if self._icon:
            try:
                self._icon.stop()
            except Exception:  # noqa: BLE001
                pass
            self._icon = None

    def notify(self, title: str, message: str) -> None:
        if self._icon:
            try:
                self._icon.notify(message, title)
            except Exception:  # noqa: BLE001
                pass
