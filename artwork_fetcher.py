"""Album artwork lookup with local JSON caching.

Uses public iTunes Search API and Deezer API (no API key required) to resolve
a high-resolution HTTPS cover art URL that Discord Rich Presence can render
as `large_image`.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Optional
from urllib.parse import quote_plus

import requests

from config import APP_DIR

CACHE_FILE = APP_DIR / "artwork_cache.json"
REQUEST_TIMEOUT = 4.0


class ArtworkFetcher:
    def __init__(self, cache_path: Path = CACHE_FILE) -> None:
        self.cache_path = cache_path
        self._lock = threading.RLock()
        self._cache: dict[str, Optional[str]] = self._load_cache()

    def _load_cache(self) -> dict[str, Optional[str]]:
        if self.cache_path.exists():
            try:
                data = json.loads(self.cache_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {}

    def _save_cache(self) -> None:
        try:
            # Cap cache size to 500 entries
            if len(self._cache) > 500:
                keys = list(self._cache.keys())[-500:]
                self._cache = {k: self._cache[k] for k in keys}
            self.cache_path.write_text(
                json.dumps(self._cache, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            pass

    def get_artwork_url(
        self, title: str, artist: str = "", album: str = ""
    ) -> Optional[str]:
        """Return an HTTPS album cover URL for the given track, or None."""
        key = f"{title.lower().strip()}||{artist.lower().strip()}"
        if not title.strip():
            return None

        with self._lock:
            if key in self._cache:
                return self._cache[key]

        url = self._query_itunes(title, artist) or self._query_deezer(title, artist)

        with self._lock:
            self._cache[key] = url
            self._save_cache()

        return url

    def _query_itunes(self, title: str, artist: str) -> Optional[str]:
        query = f"{artist} {title}".strip() if artist else title.strip()
        try:
            resp = requests.get(
                "https://itunes.apple.com/search",
                params={"term": query, "media": "music", "limit": 3},
                timeout=REQUEST_TIMEOUT,
            )
            if resp.status_code != 200:
                return None
            results = resp.json().get("results", [])
            if not results:
                return None
            art = results[0].get("artworkUrl100") or results[0].get("artworkUrl60")
            if art:
                # Request sharper 512x512 cover art
                return art.replace("100x100bb", "512x512bb").replace("60x60bb", "512x512bb")
        except Exception:
            return None
        return None

    def _query_deezer(self, title: str, artist: str) -> Optional[str]:
        query = f"{artist} {title}".strip() if artist else title.strip()
        try:
            resp = requests.get(
                f"https://api.deezer.com/search?q={quote_plus(query)}&limit=3",
                timeout=REQUEST_TIMEOUT,
            )
            if resp.status_code != 200:
                return None
            items = resp.json().get("data", [])
            if not items:
                return None
            album = items[0].get("album") or {}
            return album.get("cover_big") or album.get("cover_medium") or album.get("cover")
        except Exception:
            return None

    def build_yt_music_search_url(self, title: str, artist: str = "") -> str:
        query = f"{artist} {title}".strip() if artist else title.strip()
        return f"https://music.youtube.com/search?q={quote_plus(query)}"
