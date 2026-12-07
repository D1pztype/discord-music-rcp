"""Main entry point for Discord Music RPC (Desktop Window via PyWebView + System Tray)."""

from __future__ import annotations

import argparse
import asyncio
import collections
import datetime
import signal
import sys
import threading
import time
from typing import Any, Optional

import webview

from artwork_fetcher import ArtworkFetcher
from config import ConfigManager
from discord_rpc import DiscordRPCController
from media_detector import MediaTrack, get_active_track
from tray_app import TrayController
from web_dashboard import DashboardServer


class MusicRPCApp:
    def __init__(self, port_override: Optional[int] = None) -> None:
        self.config_manager = ConfigManager()
        self.artwork_fetcher = ArtworkFetcher()
        self._logs: collections.deque[str] = collections.deque(maxlen=80)
        self._state_lock = threading.RLock()
        self._stop_event = threading.Event()
        self._force_refresh = threading.Event()
        self._quitting = False

        self._active_track: Optional[MediaTrack] = None
        self._all_sessions: list[MediaTrack] = []
        self._window: Optional[webview.Window] = None
        self._tray: Optional[TrayController] = None

        self.rpc = DiscordRPCController(
            artwork_fetcher=self.artwork_fetcher,
            log_fn=self.log,
        )

        cfg = self.config_manager.get()
        port = port_override or cfg.dashboard_port
        self.dashboard = DashboardServer(
            host=cfg.dashboard_host,
            port=port,
            get_status_fn=self.get_status,
            update_config_fn=self.update_config,
            toggle_fn=self.toggle_enabled,
            refresh_fn=self.request_refresh,
        )
        self._worker_thread: Optional[threading.Thread] = None

    def log(self, message: str) -> None:
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {message}"
        with self._state_lock:
            self._logs.append(line)
        print(line, flush=True)

    def get_status(self) -> dict[str, Any]:
        cfg = self.config_manager.get()
        with self._state_lock:
            return {
                "rpc_connected": self.rpc.is_connected,
                "last_error": self.rpc.last_error,
                "active_track": self._active_track.to_dict() if self._active_track else None,
                "sessions": [s.to_dict() for s in self._all_sessions],
                "last_payload": self.rpc.last_payload,
                "logs": list(self._logs),
                "config": cfg.to_dict(),
            }

    def update_config(self, patch: dict[str, Any]) -> dict[str, Any]:
        cfg = self.config_manager.update(patch)
        self.log("Konfigurasi diperbarui.")
        self._force_refresh.set()
        return cfg.to_dict()

    def toggle_enabled(self) -> bool:
        cfg = self.config_manager.get()
        new_val = not cfg.enabled
        self.config_manager.update({"enabled": new_val})
        self.log(f"Sync {'diaktifkan' if new_val else 'dijeda'}.")
        self._force_refresh.set()
        return new_val

    def request_refresh(self) -> None:
        self._force_refresh.set()

    def _poll_loop(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self.log("Monitoring Windows Media Session (SMTC) dimulai...")

        try:
            while not self._stop_event.is_set():
                cfg = self.config_manager.get()
                force = self._force_refresh.is_set()
                if force:
                    self._force_refresh.clear()

                try:
                    track, sessions = loop.run_until_complete(get_active_track(cfg))
                    with self._state_lock:
                        self._active_track = track
                        self._all_sessions = sessions

                    self.rpc.update_for_track(track, cfg, force=force)
                except Exception as exc:
                    self.log(f"Error saat membaca media: {exc}")

                deadline = time.time() + max(0.5, cfg.poll_interval_seconds)
                while time.time() < deadline:
                    if self._stop_event.is_set() or self._force_refresh.is_set():
                        break
                    time.sleep(0.2)
        finally:
            self.rpc.disconnect()
            loop.close()

    def show_window(self) -> None:
        if self._window is not None:
            try:
                self._window.show()
                self._window.restore()
            except Exception:
                pass

    def start(self, use_tray: bool = True, cli_only: bool = False) -> None:
        self.dashboard.start()
        self.log(f"Backend lokal berjalan di {self.dashboard.url}")

        self._worker_thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._worker_thread.start()

        if cli_only:
            self.log("Mode CLI aktif. Tekan Ctrl+C untuk berhenti.")
            try:
                while not self._stop_event.is_set():
                    time.sleep(0.5)
            except KeyboardInterrupt:
                self.stop()
            return

        if use_tray:
            self._tray = TrayController(
                on_open_fn=self.show_window,
                is_enabled_fn=lambda: self.config_manager.get().enabled,
                toggle_fn=self.toggle_enabled,
                quit_fn=self.stop,
            )
            self._tray.start_background()

        self._window = webview.create_window(
            title="Discord Music RPC",
            url=self.dashboard.url,
            width=1120,
            height=780,
            min_size=(820, 600),
            background_color="#090909",
        )

        def on_closing() -> bool:
            # Hide to System Tray instead of quitting when user clicks X
            if use_tray and not self._quitting and self._window is not None:
                self._window.hide()
                return False
            return True

        self._window.events.closing += on_closing
        webview.start()
        self.stop()

    def stop(self) -> None:
        if self._stop_event.is_set():
            return
        self._quitting = True
        self.log("Menghentikan Discord Music RPC...")
        self._stop_event.set()
        if self._tray is not None:
            self._tray.stop()
        if self._window is not None:
            try:
                self._window.destroy()
            except Exception:
                pass
        self.dashboard.stop()
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=3.0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Discord Music Rich Presence (Desktop App)")
    parser.add_argument("--no-tray", action="store_true", help="Jalankan tanpa ikon System Tray")
    parser.add_argument("--cli", action="store_true", help="Jalankan tanpa jendela desktop (CLI saja)")
    parser.add_argument("--port", type=int, default=None, help="Port lokal internal (default: 8765)")
    args = parser.parse_args()

    app = MusicRPCApp(port_override=args.port)

    def handle_sig(signum, frame) -> None:
        app.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_sig)
    app.start(use_tray=not args.no_tray, cli_only=args.cli)


if __name__ == "__main__":
    main()
