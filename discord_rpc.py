"""Discord Rich Presence controller using pypresence."""

from __future__ import annotations

import time
from typing import Any, Callable, Optional

from pypresence import Presence

try:
    from pypresence import ActivityType, StatusDisplayType
except ImportError:  # pragma: no cover
    ActivityType = None  # type: ignore
    StatusDisplayType = None  # type: ignore

from artwork_fetcher import ArtworkFetcher
from config import AppConfig
from media_detector import MediaTrack


def _clamp_str(text: str, min_len: int = 2, max_len: int = 128) -> Optional[str]:
    text = (text or "").strip()
    if not text:
        return None
    if len(text) < min_len:
        text = text.ljust(min_len)
    if len(text) > max_len:
        text = text[: max_len - 1] + "…"
    return text


def render_template(template: str, track: MediaTrack, fallback: str = "") -> str:
    """Substitute {title}, {artist}, {album}, {app} placeholders safely."""
    tpl = (template or "").strip()
    if not tpl:
        return fallback
    values = {
        "title": track.title or "Unknown Track",
        "artist": track.artist or track.app_name,
        "album": track.album or track.app_name,
        "app": track.app_name or "Music",
    }
    result = tpl
    for key, val in values.items():
        result = result.replace("{" + key + "}", val)
    return result.strip() or fallback


class DiscordRPCController:
    """Manages IPC connection and Rich Presence updates to the local Discord client."""

    def __init__(
        self,
        artwork_fetcher: ArtworkFetcher,
        log_fn: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.artwork_fetcher = artwork_fetcher
        self._log = log_fn or (lambda msg: None)

        self._rpc: Optional[Presence] = None
        self._connected_client_id: Optional[str] = None
        self._last_connect_attempt: float = 0.0
        self._last_update_time: float = 0.0
        self._last_track_key: Optional[str] = None
        self._last_status: Optional[str] = None
        self._last_start_ts: Optional[int] = None
        self._has_active_presence: bool = False
        self._last_payload: Optional[dict[str, Any]] = None
        self._last_error: str = ""

    @property
    def is_connected(self) -> bool:
        return self._rpc is not None

    @property
    def last_error(self) -> str:
        return self._last_error

    @property
    def last_payload(self) -> Optional[dict[str, Any]]:
        return self._last_payload

    def ensure_connected(self, client_id: str) -> bool:
        client_id = (client_id or "").strip()
        if not client_id:
            if self._rpc is not None:
                self.disconnect()
            self._last_error = "Discord Client ID belum diisi."
            return False

        if self._rpc is not None and self._connected_client_id != client_id:
            self._log("Discord Client ID berubah, menyambungkan ulang...")
            self.disconnect()

        if self._rpc is not None:
            return True

        now = time.time()
        if now - self._last_connect_attempt < 5.0:
            return False
        self._last_connect_attempt = now

        try:
            rpc = Presence(client_id)
            rpc.connect()
            self._rpc = rpc
            self._connected_client_id = client_id
            self._last_error = ""
            self._log(f"Terhubung ke Discord RPC (Client ID: {client_id}).")
            return True
        except Exception as exc:
            self._rpc = None
            self._connected_client_id = None
            self._last_error = f"Gagal konek ke Discord desktop: {exc}"
            return False

    def disconnect(self) -> None:
        if self._rpc is not None:
            try:
                self._rpc.clear()
            except Exception:
                pass
            try:
                self._rpc.close()
            except Exception:
                pass
        self._rpc = None
        self._connected_client_id = None
        self._has_active_presence = False
        self._last_track_key = None
        self._last_status = None
        self._last_start_ts = None
        self._last_payload = None

    def clear_presence(self) -> None:
        if not self._has_active_presence:
            return
        if self._rpc is not None:
            try:
                self._rpc.clear()
                self._log("Presence dibersihkan (tidak ada musik aktif).")
            except Exception as exc:
                self._log(f"Gagal clear presence: {exc}")
                self.disconnect()
        self._has_active_presence = False
        self._last_track_key = None
        self._last_status = None
        self._last_start_ts = None
        self._last_payload = None

    def update_for_track(
        self,
        track: Optional[MediaTrack],
        cfg: AppConfig,
        force: bool = False,
    ) -> Optional[dict[str, Any]]:
        """Sync the given MediaTrack to Discord Rich Presence."""
        if not cfg.enabled:
            self.clear_presence()
            return None

        if not self.ensure_connected(cfg.discord_client_id):
            return None

        if track is None:
            self.clear_presence()
            return None

        now = time.time()
        start_ts: Optional[int] = None
        end_ts: Optional[int] = None

        if cfg.show_timestamps and track.is_playing and track.duration_seconds > 0:
            start_ts = int(now - track.position_seconds)
            end_ts = int(start_ts + track.duration_seconds)

        track_changed = track.track_key != self._last_track_key
        status_changed = track.status != self._last_status
        seek_detected = (
            start_ts is not None
            and self._last_start_ts is not None
            and abs(start_ts - self._last_start_ts) >= 4
        )
        enough_time_passed = (now - self._last_update_time) >= 1.5

        if not (force or track_changed or status_changed or (seek_detected and enough_time_passed)):
            return self._last_payload

        # Render customizable placeholders
        activity_name = _clamp_str(
            render_template(cfg.activity_name_template, track, fallback=track.app_name)
        )
        details = _clamp_str(
            render_template(cfg.details_template, track, fallback=track.title)
        ) or "Unknown Track"

        raw_state = render_template(
            cfg.state_template,
            track,
            fallback=(f"by {track.artist}" if track.artist else f"on {track.app_name}"),
        )
        if track.status == "paused":
            raw_state = f"⏸ Paused • {raw_state}"
        state = _clamp_str(raw_state)

        large_image = cfg.default_large_image.strip() or None
        if cfg.fetch_album_art:
            art_url = self.artwork_fetcher.get_artwork_url(
                track.title, track.artist, track.album
            )
            if art_url:
                large_image = art_url

        large_text = _clamp_str(
            render_template(cfg.large_text_template, track, fallback=track.album or track.app_name)
        )

        kwargs: dict[str, Any] = {
            "details": details,
            "state": state,
        }

        if activity_name:
            kwargs["name"] = activity_name

        if ActivityType is not None and cfg.use_listening_activity_type:
            kwargs["activity_type"] = ActivityType.LISTENING

        if StatusDisplayType is not None:
            tpl_norm = (cfg.activity_name_template or "").strip()
            if tpl_norm == "{title}":
                kwargs["status_display_type"] = StatusDisplayType.DETAILS
            elif tpl_norm == "{artist}":
                kwargs["status_display_type"] = StatusDisplayType.STATE
            else:
                kwargs["status_display_type"] = StatusDisplayType.NAME

        if large_image:
            kwargs["large_image"] = large_image
        if large_text:
            kwargs["large_text"] = large_text

        if start_ts is not None and end_ts is not None:
            kwargs["start"] = start_ts
            kwargs["end"] = end_ts

        if cfg.show_listen_button:
            url = self.artwork_fetcher.build_yt_music_search_url(
                track.title, track.artist
            )
            kwargs["buttons"] = [
                {"label": "Listen on YouTube Music", "url": url}
            ]

        try:
            assert self._rpc is not None
            self._rpc.update(**kwargs)
            self._has_active_presence = True
            self._last_track_key = track.track_key
            self._last_status = track.status
            self._last_start_ts = start_ts
            self._last_update_time = now
            self._last_error = ""

            snapshot = dict(kwargs)
            if "activity_type" in snapshot:
                snapshot["activity_type"] = "LISTENING"
            if "status_display_type" in snapshot:
                snapshot["status_display_type"] = str(snapshot["status_display_type"].name)
            self._last_payload = snapshot

            if track_changed or status_changed:
                self._log(
                    f"Presence diperbarui: {track.title} — {track.artist or track.app_name} [{track.status}]"
                )
            return snapshot
        except Exception as exc:
            self._last_error = f"Gagal update presence: {exc}"
            self._log(self._last_error)
            self.disconnect()
            return None
