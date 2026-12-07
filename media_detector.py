"""Windows System Media Transport Controls (SMTC) detector.

Reads currently playing media from any Windows app that integrates with SMTC:
YouTube Music (browser / PWA / desktop), Spotify, Apple Music, SoundCloud,
VLC, Foobar2000, MusicBee, etc.
"""

from __future__ import annotations

import asyncio
import datetime
import re
from dataclasses import dataclass
from typing import Optional

from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)

from config import AppConfig

# Map common Windows AUMID substrings to friendly display names
FRIENDLY_APP_NAMES: list[tuple[str, str]] = [
    ("youtubemusic", "YouTube Music"),
    ("ytmusic", "YouTube Music"),
    ("music.youtube.com", "YouTube Music"),
    ("spotify", "Spotify"),
    ("applemusic", "Apple Music"),
    ("itunes", "iTunes"),
    ("tidal", "TIDAL"),
    ("deezer", "Deezer"),
    ("soundcloud", "SoundCloud"),
    ("foobar2000", "foobar2000"),
    ("musicbee", "MusicBee"),
    ("vlc", "VLC Media Player"),
    ("winamp", "Winamp"),
    ("chrome", "YouTube Music / Chrome"),
    ("msedge", "YouTube Music / Edge"),
    ("brave", "YouTube Music / Brave"),
    ("firefox", "YouTube Music / Firefox"),
    ("opera", "YouTube Music / Opera"),
]


@dataclass
class MediaTrack:
    title: str
    artist: str
    album: str
    app_id: str
    app_name: str
    status: str  # "playing" | "paused" | "stopped" | "unknown"
    position_seconds: float = 0.0
    duration_seconds: float = 0.0

    @property
    def is_playing(self) -> bool:
        return self.status == "playing"

    @property
    def track_key(self) -> str:
        return f"{self.title.lower().strip()}||{self.artist.lower().strip()}||{self.app_id.lower()}"

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "artist": self.artist,
            "album": self.album,
            "app_id": self.app_id,
            "app_name": self.app_name,
            "status": self.status,
            "position_seconds": round(self.position_seconds, 1),
            "duration_seconds": round(self.duration_seconds, 1),
        }


def _clean_artist(artist: str) -> str:
    artist = (artist or "").strip()
    # YouTube Music often appends " - Topic" to auto-generated artist channels
    artist = re.sub(r"\s*-\s*Topic$", "", artist, flags=re.IGNORECASE)
    return artist.strip()


def _clean_title(title: str) -> str:
    title = (title or "").strip()
    # Remove trailing browser tab suffixes if present
    title = re.sub(r"\s*-\s*YouTube Music$", "", title, flags=re.IGNORECASE)
    return title.strip()


def _friendly_app_name(app_id: str) -> str:
    lower = (app_id or "").lower()
    for needle, label in FRIENDLY_APP_NAMES:
        if needle in lower:
            return label
    # Fallback: take last segment and strip .exe
    short = app_id.split("!")[-1].split("\\")[-1]
    short = re.sub(r"\.exe$", "", short, flags=re.IGNORECASE)
    return short or "Music Player"


def _map_status(status_val: int) -> str:
    if status_val == PlaybackStatus.PLAYING:
        return "playing"
    if status_val == PlaybackStatus.PAUSED:
        return "paused"
    if status_val in (PlaybackStatus.STOPPED, PlaybackStatus.CLOSED):
        return "stopped"
    return "unknown"


def _is_app_allowed(app_id: str, cfg: AppConfig) -> bool:
    lower = (app_id or "").lower()
    for ignored in cfg.ignored_apps:
        token = ignored.strip().lower()
        if token and token in lower:
            return False

    if cfg.filter_mode == "allowlist":
        for allowed in cfg.allowed_apps:
            token = allowed.strip().lower()
            if token and token in lower:
                return True
        return False

    return True


async def _read_session(session) -> Optional[MediaTrack]:
    try:
        app_id = session.source_app_user_model_id or ""
        info = session.get_playback_info()
        status = _map_status(info.playback_status) if info else "unknown"

        props = await session.try_get_media_properties_async()
        if not props:
            return None

        title = _clean_title(props.title or "")
        artist = _clean_artist(props.artist or "")
        album = (props.album_title or "").strip()

        if not title:
            return None

        position_sec = 0.0
        duration_sec = 0.0
        try:
            timeline = session.get_timeline_properties()
            if timeline:
                pos_td = timeline.position
                end_td = timeline.end_time
                start_td = timeline.start_time

                if end_td and end_td > start_td:
                    duration_sec = (end_td - start_td).total_seconds()
                if pos_td:
                    position_sec = max(0.0, (pos_td - start_td).total_seconds())

                # Extrapolate live position when actively playing
                if status == "playing" and timeline.last_updated_time:
                    last_upd = timeline.last_updated_time
                    now_utc = datetime.datetime.now(datetime.timezone.utc)
                    if last_upd.tzinfo is None:
                        last_upd = last_upd.replace(tzinfo=datetime.timezone.utc)
                    elapsed = (now_utc - last_upd).total_seconds()
                    # Only extrapolate reasonable drift (< 1 hour)
                    if 0 <= elapsed < 3600:
                        position_sec += elapsed

                if duration_sec > 0:
                    position_sec = min(position_sec, duration_sec)
        except Exception:
            pass

        return MediaTrack(
            title=title,
            artist=artist,
            album=album,
            app_id=app_id,
            app_name=_friendly_app_name(app_id),
            status=status,
            position_seconds=position_sec,
            duration_seconds=duration_sec,
        )
    except Exception:
        return None


async def get_all_sessions() -> list[MediaTrack]:
    """Return all currently active Windows SMTC media sessions."""
    manager = await MediaManager.request_async()
    if not manager:
        return []

    sessions = manager.get_sessions()
    if not sessions:
        return []

    tracks: list[MediaTrack] = []
    for session in sessions:
        track = await _read_session(session)
        if track is not None:
            tracks.append(track)
    return tracks


async def get_active_track(cfg: AppConfig) -> tuple[Optional[MediaTrack], list[MediaTrack]]:
    """Select the best matching active media track according to config.

    Returns (selected_track, all_detected_tracks).
    Priority:
    1. Allowed sessions that are currently PLAYING
    2. Allowed sessions that are PAUSED (if cfg.show_when_paused is True)
    """
    all_tracks = await get_all_sessions()
    allowed = [t for t in all_tracks if _is_app_allowed(t.app_id, cfg)]

    playing = [t for t in allowed if t.status == "playing"]
    if playing:
        return playing[0], all_tracks

    if cfg.show_when_paused:
        paused = [t for t in allowed if t.status == "paused"]
        if paused:
            return paused[0], all_tracks

    return None, all_tracks


def detect_media_sync(cfg: AppConfig) -> tuple[Optional[MediaTrack], list[MediaTrack]]:
    """Synchronous helper to query Windows SMTC."""
    return asyncio.run(get_active_track(cfg))
