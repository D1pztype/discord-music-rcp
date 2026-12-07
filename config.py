"""Configuration management for Discord Music RPC."""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
CONFIG_FILE = APP_DIR / "config.json"

DEFAULT_DISCORD_CLIENT_ID = "1579503985319215228"
DISCORD_OAUTH_URL = f"https://discord.com/oauth2/authorize?client_id=1579503985319215228&response_type=code&redirect_uri=https%3A%2F%2Fdiscord.com%2Foauth2%2Fauthorize%3Fclient_id%3D1579503985319215228&scope=identify+rpc.activities.write+rpc"


@dataclass
class AppConfig:
    # Discord Application Client ID (defaults to the official shared app; users can also set a custom ID)
    discord_client_id: str = DEFAULT_DISCORD_CLIENT_ID

    # Sync state
    enabled: bool = True
    poll_interval_seconds: float = 2.0

    # Presence display options
    show_when_paused: bool = False
    show_timestamps: bool = True
    show_listen_button: bool = True
    use_listening_activity_type: bool = True
    fetch_album_art: bool = True
    default_large_image: str = "https://music.youtube.com/img/favicon_144.png"

    # App filtering:
    # - filter_mode: "all" (track all media except ignored_apps)
    #                or "allowlist" (track only apps matching allowed_apps)
    filter_mode: str = "all"
    allowed_apps: list[str] = field(
        default_factory=lambda: [
            "chrome",
            "msedge",
            "brave",
            "firefox",
            "opera",
            "youtubemusic",
            "ytmusic",
            "music.youtube.com",
            "spotify",
            "applemusic",
            "itunes",
            "vlc",
            "foobar2000",
            "musicbee",
            "tidal",
            "deezer",
            "soundcloud",
        ]
    )
    ignored_apps: list[str] = field(
        default_factory=lambda: [
            "discord",
            "zoom",
            "teams",
            "obs",
        ]
    )

    # Local web dashboard
    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8765
    open_dashboard_on_start: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppConfig":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)


class ConfigManager:
    """Thread-safe configuration loader and saver."""

    def __init__(self, path: Path = CONFIG_FILE) -> None:
        self.path = path
        self._lock = threading.RLock()
        self._config = self._load()

    def _load(self) -> AppConfig:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                return AppConfig.from_dict(raw)
            except Exception:
                pass
        cfg = AppConfig()
        self._save_unlocked(cfg)
        return cfg

    def _save_unlocked(self, cfg: AppConfig) -> None:
        self.path.write_text(
            json.dumps(cfg.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def get(self) -> AppConfig:
        with self._lock:
            cfg = AppConfig.from_dict(self._config.to_dict())
            cfg.discord_client_id = DEFAULT_DISCORD_CLIENT_ID
            return cfg

    def update(self, patch: dict[str, Any]) -> AppConfig:
        with self._lock:
            data = self._config.to_dict()
            for key, value in patch.items():
                if key in data and key != "discord_client_id":
                    data[key] = value
            data["discord_client_id"] = DEFAULT_DISCORD_CLIENT_ID
            self._config = AppConfig.from_dict(data)
            self._save_unlocked(self._config)
            return AppConfig.from_dict(self._config.to_dict())
