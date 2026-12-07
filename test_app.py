"""Verification tests for Discord Music RPC."""

from __future__ import annotations

import argparse
import asyncio
import requests

from artwork_fetcher import ArtworkFetcher
from config import AppConfig
from discord_rpc import DiscordRPCController
from main import MusicRPCApp
from media_detector import (
    MediaTrack,
    _clean_artist,
    _clean_title,
    _friendly_app_name,
    _is_app_allowed,
    get_active_track,
)
from tray_app import _create_tray_image


class DummyRPC:
    def __init__(self) -> None:
        self.last_kwargs: dict | None = None
        self.cleared = False

    def update(self, **kwargs) -> None:
        self.last_kwargs = kwargs

    def clear(self) -> None:
        self.cleared = True

    def close(self) -> None:
        pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--live-smtc",
        action="store_true",
        help="Also query live Windows SMTC sessions (requires interactive desktop session)",
    )
    args = parser.parse_args()

    # 1. Text cleanup & app filtering helpers
    assert _clean_artist("NIKI - Topic") == "NIKI"
    assert _clean_title("Every Summertime - YouTube Music") == "Every Summertime"
    assert _friendly_app_name("chrome.exe") == "YouTube Music / Chrome"
    assert _friendly_app_name("Spotify.exe") == "Spotify"

    cfg_allow = AppConfig(allowed_apps=["spotify", "chrome"])
    assert _is_app_allowed("chrome.exe", cfg_allow) is True
    assert _is_app_allowed("notepad.exe", cfg_allow) is False
    print("[OK] Helper pembersih teks & filter aplikasi valid")

    # 2. Tray icon generation
    img = _create_tray_image(True)
    assert img.size == (64, 64)
    print("[OK] Pembuatan ikon System Tray valid")

    # 3. Optional live Windows SMTC query (guarded with timeout)
    if args.live_smtc:
        try:
            track, sessions = asyncio.run(
                asyncio.wait_for(get_active_track(AppConfig()), timeout=5.0)
            )
            print(f"[OK] Windows SMTC query berhasil (total sesi: {len(sessions)})")
            if track:
                print(f"     Lagu aktif: {track.title} — {track.artist} ({track.app_name})")
        except asyncio.TimeoutError:
            print("[SKIP] Windows SMTC query timeout (jalankan di desktop session biasa)")

    # 4. Local Web Dashboard HTTP & REST API
    app = MusicRPCApp(port_override=18765)
    app.dashboard.start()
    try:
        r_html = requests.get("http://127.0.0.1:18765/", timeout=3)
        assert r_html.status_code == 200 and "Music RCP" in r_html.text

        r_logo = requests.get("http://127.0.0.1:18765/assets/Music%20RCP.png", timeout=3)
        assert r_logo.status_code == 200 and len(r_logo.content) > 1000

        r_ico = requests.get("http://127.0.0.1:18765/assets/DiscordMusicRCP.ico", timeout=3)
        assert r_ico.status_code == 200 and len(r_ico.content) > 1000

        r_cb = requests.get("http://127.0.0.1:18765/auth/callback", timeout=3)
        assert r_cb.status_code == 200 and "access_token" in r_cb.text

        r_api = requests.get("http://127.0.0.1:18765/api/status", timeout=3)
        assert r_api.status_code == 200
        data = r_api.json()
        assert "config" in data and "sessions" in data
        print("[OK] Web Dashboard & API endpoints berfungsi normal")
    finally:
        app.dashboard.stop()

    # 5. Discord RPC payload builder
    dummy = DummyRPC()
    ctrl = DiscordRPCController(ArtworkFetcher())
    ctrl._rpc = dummy  # type: ignore[assignment]
    ctrl._connected_client_id = "1234567890"

    cfg = AppConfig(
        discord_client_id="1234567890",
        fetch_album_art=False,
        activity_name_template="{title}",
        details_template="{title} ({album})",
        state_template="by {artist}",
    )
    sample = MediaTrack(
        title="Every Summertime",
        artist="NIKI",
        album="Shang-Chi",
        app_id="chrome.exe",
        app_name="YouTube Music / Chrome",
        status="playing",
        position_seconds=45.0,
        duration_seconds=215.0,
    )
    snap = ctrl.update_for_track(sample, cfg, force=True)
    assert snap is not None
    assert snap["name"] == "Every Summertime"
    assert snap["status_display_type"] == "DETAILS"
    assert snap["details"] == "Every Summertime (Shang-Chi)"
    assert snap["state"] == "by NIKI"
    assert snap["activity_type"] == "LISTENING"
    assert "start" in snap and "end" in snap
    assert len(snap["buttons"]) == 1
    assert "music.youtube.com/search" in snap["buttons"][0]["url"]
    print("[OK] Discord RPC payload & Listening ActivityType valid")

    print("\nSemua pengujian lulus!")


if __name__ == "__main__":
    main()
