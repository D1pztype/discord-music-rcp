"""Windows System Tray icon for Discord Music RPC."""

from __future__ import annotations

import threading
from typing import Callable

import pystray
from PIL import Image, ImageDraw, ImageEnhance

from config import RESOURCE_DIR

ICON_PATH = RESOURCE_DIR / "assets" / "DiscordMusicRCP.ico"


def _create_tray_image(active: bool = True) -> Image.Image:
    """Load DiscordMusicRCP.ico for the System Tray, with fallback."""
    if ICON_PATH.is_file():
        try:
            img = Image.open(ICON_PATH).convert("RGBA").resize((64, 64), Image.LANCZOS)
            if not active:
                img = ImageEnhance.Color(img).enhance(0.15)
                img = ImageEnhance.Brightness(img).enhance(0.75)
            return img
        except Exception:
            pass

    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    bg_color = (114, 137, 218, 255) if active else (116, 127, 141, 255)
    draw.rounded_rectangle((4, 4, size - 4, size - 4), radius=14, fill=bg_color)

    white = (255, 255, 255, 255)
    draw.ellipse((15, 38, 29, 50), fill=white)
    draw.ellipse((35, 34, 49, 46), fill=white)
    draw.rectangle((25, 18, 29, 44), fill=white)
    draw.rectangle((45, 14, 49, 40), fill=white)
    draw.polygon([(25, 18), (49, 14), (49, 21), (25, 25)], fill=white)
    return img


class TrayController:
    def __init__(
        self,
        on_open_fn: Callable[[], None],
        is_enabled_fn: Callable[[], bool],
        toggle_fn: Callable[[], bool],
        quit_fn: Callable[[], None],
    ) -> None:
        self._on_open = on_open_fn
        self._is_enabled = is_enabled_fn
        self._toggle = toggle_fn
        self._quit = quit_fn
        self._icon: pystray.Icon | None = None
        self._thread: threading.Thread | None = None

    def start_background(self) -> None:
        """Run the System Tray icon in a background thread (so PyWebView owns the main thread)."""
        def on_open_dashboard(icon, item) -> None:
            self._on_open()

        def on_toggle(icon, item) -> None:
            enabled = self._toggle()
            icon.icon = _create_tray_image(active=enabled)
            icon.update_menu()

        def on_quit(icon, item) -> None:
            icon.stop()
            self._quit()

        menu = pystray.Menu(
            pystray.MenuItem("Buka Aplikasi", on_open_dashboard, default=True),
            pystray.MenuItem(
                lambda item: "Pause Sync" if self._is_enabled() else "Aktifkan Sync",
                on_toggle,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Keluar", on_quit),
        )

        self._icon = pystray.Icon(
            "discord_music_rpc",
            _create_tray_image(active=self._is_enabled()),
            "Music RCP",
            menu,
        )
        self._thread = threading.Thread(target=self._icon.run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._icon is not None:
            try:
                self._icon.stop()
            except Exception:
                pass
