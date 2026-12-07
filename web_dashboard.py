"""Local Web Dashboard for Discord Music RPC.

Serves a dark-canvas web UI on http://127.0.0.1:8765 styled with pure black
surfaces, tight display typography, white pill CTAs, #0099ff accents, and
vibrant gradient showcase panels.
"""

from __future__ import annotations

import json
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Discord Music RPC — Dashboard</title>
  <style>
    :root {
      --canvas: #090909;
      --surface-1: #141414;
      --surface-2: #1c1c1c;
      --hairline: #262626;
      --hairline-soft: #1a1a1a;
      --ink: #ffffff;
      --ink-muted: #999999;
      --primary: #ffffff;
      --on-primary: #000000;
      --accent-blue: #0099ff;
      --success: #22c55e;
      --danger: #ff5577;
      --warn: #ff7a3d;
      --grad-magenta: #d44df0;
      --grad-violet: #6a4cf5;
      --grad-orange: #ff7a3d;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
      background: var(--canvas);
      color: var(--ink);
      font-size: 15px;
      line-height: 1.4;
      letter-spacing: -0.15px;
      padding: 32px 24px 56px;
      -webkit-font-smoothing: antialiased;
    }
    a { color: var(--accent-blue); text-decoration: none; }
    a:hover { text-decoration: underline; }

    .container { max-width: 1080px; margin: 0 auto; }

    /* Header */
    header {
      display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between;
      gap: 20px; margin-bottom: 32px; padding-bottom: 24px;
      border-bottom: 1px solid var(--hairline);
    }
    .brand-eyebrow {
      font-size: 12px; font-weight: 500; letter-spacing: 0.04em;
      text-transform: uppercase; color: var(--ink-muted); margin-bottom: 8px;
    }
    .brand h1 {
      font-size: 38px; font-weight: 500; line-height: 1.0;
      letter-spacing: -1.6px; color: var(--ink);
    }
    .brand p {
      font-size: 15px; color: var(--ink-muted); margin-top: 8px;
      letter-spacing: -0.15px;
    }
    .header-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }

    .status-pill {
      display: inline-flex; align-items: center; gap: 8px;
      padding: 9px 14px; border-radius: 100px; font-size: 13px; font-weight: 500;
      background: var(--surface-1); border: 1px solid var(--hairline);
      color: var(--ink);
    }
    .dot { width: 8px; height: 8px; border-radius: 9999px; background: var(--ink-muted); }
    .dot.ok { background: var(--success); box-shadow: 0 0 10px var(--success); }
    .dot.err { background: var(--danger); }

    /* Pills & Buttons */
    button, .btn-link {
      display: inline-flex; align-items: center; justify-content: center; gap: 8px;
      border: 1px solid transparent; border-radius: 100px;
      padding: 10px 16px; font-size: 14px; font-weight: 500; line-height: 1;
      letter-spacing: -0.14px; cursor: pointer; font-family: inherit;
      transition: transform 0.12s ease, opacity 0.15s ease, background 0.15s ease;
      text-decoration: none;
    }
    button:active, .btn-link:active { transform: scale(0.98); }
    .btn-primary {
      background: var(--primary); color: var(--on-primary);
    }
    .btn-primary:hover { opacity: 0.9; text-decoration: none; }
    .btn-secondary {
      background: var(--surface-1); color: var(--ink);
      border-color: var(--hairline);
    }
    .btn-secondary:hover { background: var(--surface-2); text-decoration: none; }
    .btn-translucent {
      background: var(--surface-2); color: var(--ink);
      border-radius: 30px; padding: 8px 14px;
    }
    .btn-translucent:hover { background: #262626; }
    .btn-danger {
      background: rgba(255, 85, 119, 0.15); color: #ff8099;
      border-color: rgba(255, 85, 119, 0.35);
    }

    /* Layout Grid */
    .grid { display: grid; grid-template-columns: 1fr 1.12fr; gap: 24px; align-items: start; }
    @media (max-width: 860px) { .grid { grid-template-columns: 1fr; } }

    .card {
      background: var(--surface-1); border: 1px solid var(--hairline);
      border-radius: 20px; padding: 24px; margin-bottom: 20px;
    }
    .card-title {
      font-size: 13px; font-weight: 500; text-transform: uppercase;
      letter-spacing: 0.04em; color: var(--ink-muted); margin-bottom: 16px;
    }

    /* Vibrant Gradient Showcase Panel for Live Presence */
    .showcase-panel {
      position: relative; overflow: hidden;
      border-radius: 20px; padding: 24px; margin-bottom: 20px;
      border: 1px solid rgba(255, 255, 255, 0.12);
      background:
        radial-gradient(circle at 12% 18%, rgba(212, 77, 240, 0.55), transparent 52%),
        radial-gradient(circle at 88% 20%, rgba(106, 76, 245, 0.6), transparent 50%),
        radial-gradient(circle at 75% 92%, rgba(255, 122, 61, 0.45), transparent 55%),
        #141414;
    }
    .showcase-label {
      font-size: 12px; font-weight: 500; text-transform: uppercase;
      letter-spacing: 0.06em; color: rgba(255, 255, 255, 0.78);
      margin-bottom: 14px;
    }
    .rpc-card {
      background: rgba(9, 9, 9, 0.78);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border-radius: 15px; padding: 18px;
      border: 1px solid rgba(255, 255, 255, 0.1);
    }
    .rpc-header {
      font-size: 12px; font-weight: 500; letter-spacing: 0.02em;
      color: var(--ink-muted); margin-bottom: 12px;
    }
    .rpc-body { display: flex; gap: 14px; align-items: center; }
    .rpc-art {
      width: 74px; height: 74px; border-radius: 10px; object-fit: cover;
      background: var(--surface-2); flex-shrink: 0;
      border: 1px solid var(--hairline);
    }
    .rpc-info { min-width: 0; flex: 1; }
    .rpc-title {
      font-weight: 700; font-size: 17px; letter-spacing: -0.4px;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .rpc-state {
      font-size: 14px; color: var(--ink-muted); margin-top: 2px;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .rpc-album {
      font-size: 12px; color: #777777; margin-top: 2px;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .rpc-bar-wrap { margin-top: 14px; }
    .rpc-bar-bg { height: 4px; background: rgba(255, 255, 255, 0.14); border-radius: 9999px; overflow: hidden; }
    .rpc-bar-fill { height: 100%; width: 0%; background: var(--primary); border-radius: 9999px; transition: width 0.5s linear; }
    .rpc-times { display: flex; justify-content: space-between; font-size: 12px; color: var(--ink-muted); margin-top: 6px; }
    .rpc-btn {
      display: flex; align-items: center; justify-content: center;
      width: 100%; margin-top: 14px;
      background: rgba(255, 255, 255, 0.1); color: var(--ink);
      border: 1px solid rgba(255, 255, 255, 0.12);
      font-size: 13px; font-weight: 500; padding: 9px 14px; border-radius: 100px;
    }
    .rpc-btn:hover { background: rgba(255, 255, 255, 0.18); text-decoration: none; }
    .empty-state { color: var(--ink-muted); font-size: 14px; padding: 14px 0; text-align: center; }

    /* Segmented Tabs (Official App vs Custom Client ID) */
    .tab-group {
      display: inline-flex; gap: 4px; padding: 4px;
      background: var(--canvas); border: 1px solid var(--hairline);
      border-radius: 100px; margin-bottom: 16px;
    }
    .tab-btn {
      background: transparent; color: var(--ink-muted);
      padding: 8px 14px; font-size: 13px; border: none; border-radius: 100px;
    }
    .tab-btn.active {
      background: var(--surface-2); color: var(--ink);
    }

    .oauth-box {
      background: var(--surface-2); border: 1px solid var(--hairline);
      border-radius: 15px; padding: 16px; margin-bottom: 18px;
    }
    .oauth-box p { font-size: 13px; color: var(--ink-muted); margin-bottom: 12px; }
    .oauth-actions { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }

    /* Form Controls */
    .field { margin-bottom: 16px; }
    .field label { display: block; font-size: 13px; font-weight: 500; margin-bottom: 6px; color: var(--ink); }
    .field .hint { font-size: 12px; color: var(--ink-muted); margin-top: 6px; }
    input[type="text"], select, textarea {
      width: 100%; background: var(--canvas); color: var(--ink);
      border: 1px solid var(--hairline); border-radius: 10px;
      padding: 10px 14px; font-size: 14px; font-family: inherit;
      transition: border-color 0.15s ease;
    }
    input[type="text"]:focus, select:focus, textarea:focus {
      outline: none; border-color: var(--accent-blue);
    }
    input[readonly] { color: var(--ink-muted); cursor: default; }

    .check-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 16px; }
    @media (max-width: 520px) { .check-grid { grid-template-columns: 1fr; } }
    .check-item {
      display: flex; align-items: center; gap: 10px; font-size: 13px; font-weight: 500;
      background: var(--surface-2); border: 1px solid var(--hairline-soft);
      padding: 10px 12px; border-radius: 10px; cursor: pointer;
    }
    .check-item input { accent-color: var(--accent-blue); width: 15px; height: 15px; }

    .btn-row { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 4px; }

    /* Sessions & Logs */
    .session-item {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      padding: 12px 14px; border-radius: 12px;
      background: var(--surface-2); border: 1px solid var(--hairline-soft);
      margin-bottom: 8px; font-size: 14px;
    }
    .session-meta { min-width: 0; }
    .session-title { font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .session-sub { font-size: 12px; color: var(--ink-muted); margin-top: 2px; }
    .pill {
      font-size: 11px; font-weight: 600; padding: 4px 10px; border-radius: 100px;
      text-transform: uppercase; flex-shrink: 0; letter-spacing: 0.03em;
    }
    .pill.playing { background: rgba(34, 197, 94, 0.16); color: var(--success); }
    .pill.paused { background: rgba(255, 122, 61, 0.16); color: var(--warn); }
    .pill.stopped { background: rgba(153, 153, 153, 0.15); color: var(--ink-muted); }

    .logs {
      background: var(--canvas); border: 1px solid var(--hairline);
      border-radius: 10px; padding: 12px 14px;
      font-family: "Consolas", monospace; font-size: 12px; color: var(--ink-muted);
      max-height: 190px; overflow-y: auto; white-space: pre-wrap;
    }
    .alert {
      background: rgba(255, 85, 119, 0.12); border: 1px solid rgba(255, 85, 119, 0.35);
      color: #ff99ad; padding: 12px 16px; border-radius: 12px; font-size: 13px;
      margin-bottom: 20px; display: none;
    }
    .toast {
      position: fixed; bottom: 24px; right: 24px;
      background: var(--primary); color: var(--on-primary);
      padding: 10px 18px; border-radius: 100px; font-size: 13px; font-weight: 600;
      opacity: 0; pointer-events: none; transition: opacity 0.2s ease;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
    }
    .toast.show { opacity: 1; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="brand">
        <div class="brand-eyebrow">Windows SMTC × Discord Rich Presence</div>
        <h1>Discord Music RPC</h1>
        <p>Sinkronkan YouTube Music, Spotify, Apple Music &amp; pemutar lainnya ke profil Discord kamu.</p>
      </div>
      <div class="header-actions">
        <div class="status-pill"><span id="rpcDot" class="dot"></span><span id="rpcStatus">Discord: ...</span></div>
        <button id="toggleBtn" class="btn-secondary" onclick="toggleSync()">Memuat...</button>
      </div>
    </header>

    <div id="errorAlert" class="alert"></div>

    <div class="grid">
      <div>
        <div class="showcase-panel">
          <div class="showcase-label">Live Discord Presence Preview</div>
          <div id="rpcPreview" class="rpc-card">
            <div class="empty-state">Tidak ada musik yang sedang diputar.</div>
          </div>
        </div>

        <div class="card">
          <div class="card-title">Media Terdeteksi (Windows SMTC)</div>
          <div id="sessionsList"><div class="empty-state">Belum ada sesi media aktif.</div></div>
        </div>

        <div class="card">
          <div class="card-title">Log Aktivitas</div>
          <div id="logsBox" class="logs">Menunggu data...</div>
        </div>
      </div>

      <div>
        <div class="card">
          <div class="card-title">Integrasi Akun Discord</div>

          <div class="oauth-box">
            <p>Hubungkan akun Discord kamu dengan aplikasi <b>Discord Music RPC</b>, dan pastikan Discord Desktop sedang terbuka di PC.</p>
            <div class="oauth-actions">
              <a class="btn-link btn-primary" href="https://discord.com/oauth2/authorize?client_id=1579503985319215228" target="_blank" rel="noopener">
                Integrasikan Akun Discord
              </a>
            </div>
          </div>

          <form id="configForm" onsubmit="saveConfig(event)">

            <div class="card-title" style="margin-top:8px;">Tampilan &amp; Filter</div>

            <div class="check-grid">
              <label class="check-item"><input type="checkbox" id="useListening" /> Status "Listening to"</label>
              <label class="check-item"><input type="checkbox" id="showTimestamps" /> Progress Bar Lagu</label>
              <label class="check-item"><input type="checkbox" id="fetchArt" /> Auto Cover Album</label>
              <label class="check-item"><input type="checkbox" id="showButton" /> Tombol YT Music</label>
              <label class="check-item"><input type="checkbox" id="showPaused" /> Tampilkan saat Pause</label>
            </div>

            <div class="field">
              <label for="filterMode">Mode Filter Aplikasi</label>
              <select id="filterMode">
                <option value="all">Semua aplikasi media (kecuali yang diabaikan)</option>
                <option value="allowlist">Hanya aplikasi di daftar izin (Allowlist)</option>
              </select>
            </div>

            <div class="field">
              <label for="allowedApps">Aplikasi Diizinkan (pisah dengan koma)</label>
              <textarea id="allowedApps" rows="2"></textarea>
            </div>

            <div class="field">
              <label for="ignoredApps">Aplikasi Diabaikan (pisah dengan koma)</label>
              <textarea id="ignoredApps" rows="2"></textarea>
            </div>

            <div class="btn-row">
              <button type="submit" class="btn-primary">Simpan Pengaturan</button>
              <button type="button" class="btn-secondary" onclick="forceRefresh()">Refresh Sekarang</button>
            </div>
          </form>
        </div>
      </div>
    </div>
  </div>

  <div id="toast" class="toast">Tersimpan!</div>

  <script>
    let configLoaded = false;

    function fmtTime(sec) {
      sec = Math.max(0, Math.floor(sec || 0));
      const m = Math.floor(sec / 60);
      const s = sec % 60;
      return `${m}:${String(s).padStart(2, '0')}`;
    }

    function showToast(msg) {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.add('show');
      setTimeout(() => el.classList.remove('show'), 2200);
    }

    function esc(s) {
      return String(s || '').replace(/[&<>"']/g, c => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
      }[c]));
    }

    async function fetchStatus() {
      try {
        const res = await fetch('/api/status');
        const data = await res.json();
        renderStatus(data);
      } catch (e) {}
    }

    function renderStatus(data) {
      const dot = document.getElementById('rpcDot');
      const rpcStatus = document.getElementById('rpcStatus');
      const toggleBtn = document.getElementById('toggleBtn');
      const errBox = document.getElementById('errorAlert');

      if (data.rpc_connected) {
        dot.className = 'dot ok';
        rpcStatus.textContent = 'Discord: Terhubung';
      } else {
        dot.className = 'dot err';
        rpcStatus.textContent = 'Discord: Belum Terhubung';
      }

      if (data.config.enabled) {
        toggleBtn.textContent = 'Sync: Aktif';
        toggleBtn.className = 'btn-secondary';
      } else {
        toggleBtn.textContent = 'Sync: Dijeda';
        toggleBtn.className = 'btn-danger';
      }

      if (data.last_error) {
        errBox.textContent = data.last_error;
        errBox.style.display = 'block';
      } else {
        errBox.style.display = 'none';
      }

      const preview = document.getElementById('rpcPreview');
      const track = data.active_track;
      const payload = data.last_payload;
      if (track) {
        const art = (payload && payload.large_image) || data.config.default_large_image || '';
        const pct = track.duration_seconds > 0
          ? Math.min(100, (track.position_seconds / track.duration_seconds) * 100)
          : 0;
        const btnUrl = payload && payload.buttons && payload.buttons[0] ? payload.buttons[0].url : '';
        preview.innerHTML = `
          <div class="rpc-header">${data.config.use_listening_activity_type ? 'Listening to' : 'Playing'} ${esc(track.app_name)}</div>
          <div class="rpc-body">
            <img class="rpc-art" src="${esc(art)}" onerror="this.style.visibility='hidden'" />
            <div class="rpc-info">
              <div class="rpc-title">${esc(track.title)}</div>
              <div class="rpc-state">${esc(track.status === 'paused' ? '⏸ Paused • ' : 'by ')}${esc(track.artist || track.app_name)}</div>
              ${track.album ? `<div class="rpc-album">${esc(track.album)}</div>` : ''}
            </div>
          </div>
          ${track.duration_seconds > 0 ? `
            <div class="rpc-bar-wrap">
              <div class="rpc-bar-bg"><div class="rpc-bar-fill" style="width:${pct.toFixed(1)}%"></div></div>
              <div class="rpc-times"><span>${fmtTime(track.position_seconds)}</span><span>${fmtTime(track.duration_seconds)}</span></div>
            </div>` : ''}
          ${btnUrl ? `<a class="rpc-btn" href="${esc(btnUrl)}" target="_blank" rel="noopener">Listen on YouTube Music</a>` : ''}
        `;
      } else {
        preview.innerHTML = `<div class="empty-state">Tidak ada musik yang sedang diputar.<br/>Buka YouTube Music / Spotify / player lain lalu putar lagu.</div>`;
      }

      const sList = document.getElementById('sessionsList');
      if (data.sessions && data.sessions.length > 0) {
        sList.innerHTML = data.sessions.map(s => `
          <div class="session-item">
            <div class="session-meta">
              <div class="session-title">${esc(s.title)}</div>
              <div class="session-sub">${esc(s.artist || '-')} • <code>${esc(s.app_id)}</code></div>
            </div>
            <span class="pill ${esc(s.status)}">${esc(s.status)}</span>
          </div>
        `).join('');
      } else {
        sList.innerHTML = '<div class="empty-state">Tidak ada sesi media Windows terdeteksi.</div>';
      }

      const logsBox = document.getElementById('logsBox');
      logsBox.textContent = (data.logs || []).join('\\n') || 'Belum ada log.';

      if (!configLoaded) {
        const c = data.config;
        document.getElementById('useListening').checked = !!c.use_listening_activity_type;
        document.getElementById('showTimestamps').checked = !!c.show_timestamps;
        document.getElementById('fetchArt').checked = !!c.fetch_album_art;
        document.getElementById('showButton').checked = !!c.show_listen_button;
        document.getElementById('showPaused').checked = !!c.show_when_paused;
        document.getElementById('filterMode').value = c.filter_mode || 'all';
        document.getElementById('allowedApps').value = (c.allowed_apps || []).join(', ');
        document.getElementById('ignoredApps').value = (c.ignored_apps || []).join(', ');
        configLoaded = true;
      }
    }

    async function saveConfig(e) {
      e.preventDefault();
      const splitList = id => document.getElementById(id).value
        .split(',').map(x => x.trim()).filter(Boolean);

      const patch = {
        use_listening_activity_type: document.getElementById('useListening').checked,
        show_timestamps: document.getElementById('showTimestamps').checked,
        fetch_album_art: document.getElementById('fetchArt').checked,
        show_listen_button: document.getElementById('showButton').checked,
        show_when_paused: document.getElementById('showPaused').checked,
        filter_mode: document.getElementById('filterMode').value,
        allowed_apps: splitList('allowedApps'),
        ignored_apps: splitList('ignoredApps'),
      };

      await fetch('/api/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(patch),
      });
      showToast('Pengaturan tersimpan!');
      fetchStatus();
    }

    async function toggleSync() {
      await fetch('/api/toggle', { method: 'POST' });
      fetchStatus();
    }

    async function forceRefresh() {
      await fetch('/api/refresh', { method: 'POST' });
      showToast('Presence diperbarui!');
      fetchStatus();
    }

    fetchStatus();
    setInterval(fetchStatus, 2000);
  </script>
</body>
</html>
"""


class DashboardServer:
    """Background HTTP server for the local web dashboard."""

    def __init__(
        self,
        host: str,
        port: int,
        get_status_fn: Callable[[], dict[str, Any]],
        update_config_fn: Callable[[dict[str, Any]], dict[str, Any]],
        toggle_fn: Callable[[], bool],
        refresh_fn: Callable[[], None],
    ) -> None:
        self.host = host
        self.port = port
        self._get_status = get_status_fn
        self._update_config = update_config_fn
        self._toggle = toggle_fn
        self._refresh = refresh_fn
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self) -> None:
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:
                if self.path in ("/", "/index.html"):
                    body = DASHBOARD_HTML.encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif self.path == "/api/status":
                    self._send_json(outer._get_status())
                else:
                    self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0") or 0)
                raw = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    data = {}

                if self.path == "/api/config":
                    updated = outer._update_config(data)
                    self._send_json({"ok": True, "config": updated})
                elif self.path == "/api/toggle":
                    enabled = outer._toggle()
                    self._send_json({"ok": True, "enabled": enabled})
                elif self.path == "/api/refresh":
                    outer._refresh()
                    self._send_json({"ok": True})
                else:
                    self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

        self._server = ThreadingHTTPServer((self.host, self.port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
