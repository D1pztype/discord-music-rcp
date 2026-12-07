"""Local Web Dashboard for Discord Music RPC.

Serves a dark-canvas desktop UI with Music RCP header logo, Discord OAuth2
Login + Profile Preview (PFP & Display Name), customizable activity
placeholders ({title}, {artist}, {album}, {app}), and logo-equipped allowed
apps dropdown.
"""

from __future__ import annotations

import json
import mimetypes
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable
from urllib.parse import unquote, urlparse

import requests

from config import GITHUB_REPO_URL, RESOURCE_DIR, build_discord_oauth_url

ASSETS_DIR = RESOURCE_DIR / "assets"

OAUTH_CALLBACK_HTML = """<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <title>Music RCP — Menghubungkan Discord</title>
  <style>
    body {
      margin: 0; min-height: 100vh; display: grid; place-items: center;
      background: #090909; color: #ffffff;
      font-family: "Inter", "Segoe UI", system-ui, sans-serif;
    }
    .box {
      background: #141414; border: 1px solid #262626; border-radius: 20px;
      padding: 32px 28px; max-width: 420px; text-align: center;
    }
    h2 { font-size: 20px; margin-bottom: 10px; }
    p { font-size: 14px; color: #999999; line-height: 1.5; }
    .ok { color: #22c55e; }
    .err { color: #ff5577; }
  </style>
</head>
<body>
  <div class="box">
    <h2 id="title">Menghubungkan akun Discord...</h2>
    <p id="msg">Mohon tunggu sebentar.</p>
  </div>
  <script>
    (async () => {
      const hash = new URLSearchParams(window.location.hash.replace(/^#/, ''));
      const token = hash.get('access_token');
      const err = hash.get('error');
      const title = document.getElementById('title');
      const msg = document.getElementById('msg');

      if (!token) {
        title.textContent = 'Login Dibatalkan';
        title.className = 'err';
        msg.textContent = err ? ('Error: ' + err) : 'Access token tidak ditemukan.';
        return;
      }

      try {
        const res = await fetch('/api/auth/token', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ access_token: token }),
        });
        const data = await res.json();
        if (res.ok && data.ok) {
          title.textContent = 'Discord Terhubung!';
          title.className = 'ok';
          msg.textContent = `Selamat datang, ${data.user.display_name}! Kamu boleh menutup tab browser ini dan kembali ke aplikasi Music RCP.`;
        } else {
          title.textContent = 'Gagal Menghubungkan';
          title.className = 'err';
          msg.textContent = data.error || 'Terjadi kesalahan saat mengambil profil Discord.';
        }
      } catch (e) {
        title.textContent = 'Gagal Menghubungkan';
        title.className = 'err';
        msg.textContent = String(e);
      }
    })();
  </script>
</body>
</html>
"""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Music RCP</title>
  <link rel="icon" type="image/x-icon" href="/assets/DiscordMusicRCP.ico" />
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
      --discord: #7289da;
      --discord-hover: #5f73bc;
      --success: #22c55e;
      --danger: #ff5577;
      --warn: #ff7a3d;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
      background: var(--canvas);
      color: var(--ink);
      font-size: 15px;
      line-height: 1.4;
      letter-spacing: -0.15px;
      padding: 28px 24px 48px;
      -webkit-font-smoothing: antialiased;
    }
    a { color: var(--accent-blue); text-decoration: none; }
    a:hover { text-decoration: underline; }

    .container { max-width: 1080px; margin: 0 auto; }

    /* Header */
    header {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 16px; margin-bottom: 28px; padding-bottom: 20px;
      border-bottom: 1px solid var(--hairline);
    }
    .brand-logo-wrap { display: flex; align-items: center; }
    .brand-logo { height: 46px; width: auto; display: block; object-fit: contain; }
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

    /* Buttons */
    button, .btn-link {
      display: inline-flex; align-items: center; justify-content: center; gap: 8px;
      border: 1px solid transparent; border-radius: 100px;
      padding: 10px 16px; font-size: 14px; font-weight: 500; line-height: 1;
      letter-spacing: -0.14px; cursor: pointer; font-family: inherit;
      transition: transform 0.12s ease, opacity 0.15s ease, background 0.15s ease;
      text-decoration: none;
    }
    button:active, .btn-link:active { transform: scale(0.98); }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-primary:hover { opacity: 0.9; text-decoration: none; }
    .btn-secondary {
      background: var(--surface-1); color: var(--ink);
      border-color: var(--hairline);
    }
    .btn-secondary:hover { background: var(--surface-2); text-decoration: none; }
    .btn-discord {
      background: var(--discord); color: #ffffff;
      padding: 9px 16px; font-weight: 600;
    }
    .btn-discord:hover { background: var(--discord-hover); text-decoration: none; }
    .btn-discord svg { width: 17px; height: 17px; fill: currentColor; flex-shrink: 0; }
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

    /* Vibrant Gradient Showcase Panel (User Profile + Activity Preview) */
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
    .profile-card {
      background: rgba(9, 9, 9, 0.82);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border-radius: 16px; padding: 18px;
      border: 1px solid rgba(255, 255, 255, 0.1);
    }
    .profile-header {
      display: flex; align-items: center; gap: 14px;
      padding-bottom: 16px; margin-bottom: 16px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }
    .avatar-wrap { position: relative; width: 56px; height: 56px; flex-shrink: 0; }
    .avatar-img {
      width: 56px; height: 56px; border-radius: 9999px; object-fit: cover;
      background: var(--surface-2); border: 2px solid rgba(255, 255, 255, 0.15);
    }
    .avatar-status {
      position: absolute; right: 0; bottom: 0;
      width: 16px; height: 16px; border-radius: 9999px;
      background: var(--success); border: 3px solid #0e0e10;
    }
    .profile-names { min-width: 0; flex: 1; }
    .profile-display {
      font-size: 18px; font-weight: 700; letter-spacing: -0.4px;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .profile-username {
      font-size: 13px; color: var(--ink-muted);
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .profile-guest {
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
      padding-bottom: 16px; margin-bottom: 16px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
      font-size: 13px; color: var(--ink-muted);
    }

    .rpc-header {
      font-size: 12px; font-weight: 600; letter-spacing: 0.02em;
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
      font-weight: 700; font-size: 16px; letter-spacing: -0.35px;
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

    /* Form Controls */
    .field { margin-bottom: 15px; }
    .field label { display: block; font-size: 13px; font-weight: 500; margin-bottom: 6px; color: var(--ink); }
    .field .hint { font-size: 12px; color: var(--ink-muted); margin-top: 5px; }
    input[type="text"] {
      width: 100%; background: var(--canvas); color: var(--ink);
      border: 1px solid var(--hairline); border-radius: 10px;
      padding: 10px 14px; font-size: 14px; font-family: inherit;
      transition: border-color 0.15s ease;
    }
    input[type="text"]:focus { outline: none; border-color: var(--accent-blue); }

    .placeholder-bar {
      display: flex; flex-wrap: wrap; align-items: center; gap: 6px;
      margin-bottom: 14px;
    }
    .placeholder-bar span { font-size: 12px; color: var(--ink-muted); margin-right: 4px; }
    .ph-chip {
      background: var(--surface-2); color: var(--accent-blue);
      border: 1px solid var(--hairline); border-radius: 8px;
      padding: 4px 9px; font-size: 12px; font-family: "Consolas", monospace;
      cursor: pointer;
    }
    .ph-chip:hover { background: #262626; }

    .check-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 16px; }
    @media (max-width: 520px) { .check-grid { grid-template-columns: 1fr; } }
    .check-item {
      display: flex; align-items: center; gap: 10px; font-size: 13px; font-weight: 500;
      background: var(--surface-2); border: 1px solid var(--hairline-soft);
      padding: 10px 12px; border-radius: 10px; cursor: pointer;
    }
    .check-item input { accent-color: var(--accent-blue); width: 15px; height: 15px; }

    /* Custom App Dropdown with Logos */
    .app-dropdown { position: relative; }
    .dropdown-trigger {
      width: 100%; justify-content: space-between;
      background: var(--canvas); color: var(--ink);
      border: 1px solid var(--hairline); border-radius: 10px;
      padding: 10px 14px; font-size: 14px; font-weight: 500;
    }
    .dropdown-trigger:hover { border-color: #3a3a3a; }
    .dropdown-trigger.open { border-color: var(--accent-blue); }
    .dropdown-chevron { transition: transform 0.15s ease; opacity: 0.7; }
    .dropdown-trigger.open .dropdown-chevron { transform: rotate(180deg); }

    .dropdown-menu {
      position: absolute; left: 0; right: 0; top: calc(100% + 6px);
      background: var(--surface-1); border: 1px solid var(--hairline);
      border-radius: 14px; padding: 6px; z-index: 50;
      max-height: 260px; overflow-y: auto;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.75);
      display: none;
    }
    .dropdown-menu.open { display: block; }
    .dropdown-option {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 8px 10px; border-radius: 9px; cursor: pointer;
      transition: background 0.12s ease;
    }
    .dropdown-option:hover { background: var(--surface-2); }
    .dropdown-option-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
    .app-icon {
      width: 20px; height: 20px; border-radius: 5px; object-fit: contain;
      flex-shrink: 0; display: inline-flex; align-items: center; justify-content: center;
    }
    .app-icon.invert-dark { filter: invert(1); }
    .dropdown-option-name { font-size: 13.5px; font-weight: 500; color: var(--ink); }
    .dropdown-option input[type="checkbox"] {
      accent-color: var(--accent-blue); width: 15px; height: 15px; pointer-events: none;
    }

    .selected-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
    .app-chip {
      display: inline-flex; align-items: center; gap: 6px;
      background: var(--surface-2); border: 1px solid var(--hairline);
      border-radius: 100px; padding: 4px 10px 4px 6px;
      font-size: 12px; font-weight: 500; color: var(--ink);
    }
    .app-chip .app-icon { width: 15px; height: 15px; }

    .btn-row { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 8px; }

    /* Sessions */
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
      <div class="brand-logo-wrap">
        <img class="brand-logo" src="/assets/Music%20RCP.png" alt="Music RCP" />
      </div>
      <div class="header-actions">
        <div class="status-pill"><span id="rpcDot" class="dot"></span><span id="rpcStatus">Discord: Belum Terhubung</span></div>
        <button type="button" id="loginBtn" class="btn-discord" onclick="openDiscordLogin()">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M20.317 4.37a19.791 19.791 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028c.462-.63.874-1.295 1.226-1.994.021-.041.001-.09-.041-.106a13.107 13.107 0 0 1-1.872-.892.077.077 0 0 1-.008-.128 10.2 10.2 0 0 0 .372-.292.074.074 0 0 1 .077-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.01c.12.098.246.198.373.292a.077.077 0 0 1-.006.127 12.299 12.299 0 0 1-1.873.892.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.028 19.839 19.839 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.028zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.956-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z"/>
          </svg>
          <span id="loginBtnText">Login</span>
        </button>
        <button type="button" class="btn-secondary" onclick="openGithubRepo()" title="GitHub: D1pztype/discord-music-rcp">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/>
          </svg>
          <span>GitHub</span>
        </button>
        <button id="toggleBtn" class="btn-secondary" onclick="toggleSync()">Memuat...</button>
      </div>
    </header>

    <div id="errorAlert" class="alert"></div>

    <div class="grid">
      <div>
        <div class="showcase-panel">
          <div class="showcase-label">Live Discord Profile &amp; Activity Preview</div>
          <div class="profile-card">
            <div id="userProfileBox"></div>
            <div id="rpcPreview">
              <div class="empty-state">Tidak ada musik yang sedang diputar.</div>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-title">Media Terdeteksi (Windows SMTC)</div>
          <div id="sessionsList"><div class="empty-state">Belum ada sesi media aktif.</div></div>
        </div>
      </div>

      <div>
        <div class="card">
          <div class="card-title">Tampilan &amp; Filter</div>

          <form id="configForm" onsubmit="saveConfig(event)">
            <div class="check-grid">
              <label class="check-item"><input type="checkbox" id="useListening" /> Status "Listening to"</label>
              <label class="check-item"><input type="checkbox" id="showTimestamps" /> Progress Bar Lagu</label>
              <label class="check-item"><input type="checkbox" id="fetchArt" /> Auto Cover Album</label>
              <label class="check-item"><input type="checkbox" id="showButton" /> Tombol YT Music</label>
              <label class="check-item"><input type="checkbox" id="showPaused" /> Tampilkan saat Pause</label>
            </div>

            <div class="card-title" style="margin-top:6px;">Placeholder Activity</div>
            <div class="placeholder-bar">
              <span>Sisipkan:</span>
              <button type="button" class="ph-chip" onclick="insertPlaceholder('{title}')">{title}</button>
              <button type="button" class="ph-chip" onclick="insertPlaceholder('{artist}')">{artist}</button>
              <button type="button" class="ph-chip" onclick="insertPlaceholder('{album}')">{album}</button>
              <button type="button" class="ph-chip" onclick="insertPlaceholder('{app}')">{app}</button>
            </div>

            <div class="field">
              <label for="activityNameTpl">Nama Activity (tampil di "Listening to ...")</label>
              <input type="text" id="activityNameTpl" placeholder="Contoh: {title} atau {app}" onfocus="lastFocusedInput=this" />
              <div class="hint">Contoh: isi <code>{title}</code> agar tampil <b>Listening to (Nama Lagu)</b>, atau <code>{app}</code> untuk nama aplikasi.</div>
            </div>

            <div class="field">
              <label for="detailsTpl">Baris 1 (Judul / Details)</label>
              <input type="text" id="detailsTpl" placeholder="Contoh: {title}" onfocus="lastFocusedInput=this" />
            </div>

            <div class="field">
              <label for="stateTpl">Baris 2 (Artis / State)</label>
              <input type="text" id="stateTpl" placeholder="Contoh: by {artist}" onfocus="lastFocusedInput=this" />
            </div>

            <div class="field">
              <label>Aplikasi Diizinkan</label>
              <div class="app-dropdown" id="appDropdown">
                <button type="button" class="dropdown-trigger" id="dropdownTrigger" onclick="toggleAppDropdown(event)">
                  <span id="dropdownLabel">Pilih aplikasi...</span>
                  <svg class="dropdown-chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M6 9l6 6 6-6"/>
                  </svg>
                </button>
                <div class="dropdown-menu" id="dropdownMenu"></div>
              </div>
              <div class="selected-chips" id="selectedChips"></div>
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
    const APP_CATALOG = [
      { id: 'ytmusic', label: 'YouTube Music', tokens: ['youtubemusic', 'ytmusic', 'music.youtube.com'], icon: '/assets/icons/youtube_music.png' },
      { id: 'spotify', label: 'Spotify', tokens: ['spotify'], icon: '/assets/icons/spotify.png' },
      { id: 'applemusic', label: 'Apple Music / iTunes', tokens: ['applemusic', 'itunes'], icon: '/assets/icons/apple_music.png', invert: true },
      { id: 'deezer', label: 'Deezer', tokens: ['deezer'], icon: '/assets/icons/deezer.png' },
      { id: 'soundcloud', label: 'SoundCloud', tokens: ['soundcloud'], icon: '/assets/icons/soundcloud.png', invert: true },
      { id: 'foobar2000', label: 'foobar2000', tokens: ['foobar2000'], icon: '/assets/icons/foobar2000.png' },
      { id: 'tidal', label: 'TIDAL', tokens: ['tidal'], svg: '<svg viewBox="0 0 24 24" fill="#ffffff" width="18" height="18"><path d="M12 7.5L15 4.5L18 7.5L15 10.5L12 7.5ZM6 7.5L9 4.5L12 7.5L9 10.5L6 7.5ZM0 7.5L3 4.5L6 7.5L3 10.5L0 7.5ZM6 13.5L9 10.5L12 13.5L9 16.5L6 13.5Z" transform="translate(3,2)"/></svg>' },
      { id: 'vlc', label: 'VLC Media Player', tokens: ['vlc'], svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path fill="#ff8800" d="M12 2L7.5 18h9L12 2z"/><path fill="#ffffff" d="M9.6 10.5h4.8l.7 2.5H8.9l.7-2.5z"/><rect x="4" y="18" width="16" height="3" rx="1.2" fill="#ff8800"/></svg>' },
      { id: 'musicbee', label: 'MusicBee', tokens: ['musicbee'], svg: '<svg viewBox="0 0 24 24" width="18" height="18"><circle cx="12" cy="12" r="9" fill="#f5b800"/><path d="M8 10h8M7.5 13h9M9 16h6" stroke="#141414" stroke-width="2" stroke-linecap="round"/></svg>' },
      { id: 'chrome', label: 'Google Chrome', tokens: ['chrome'], svg: '<svg viewBox="0 0 24 24" width="18" height="18"><circle cx="12" cy="12" r="10" fill="#4285f4"/><path d="M12 2a10 10 0 0 1 8.66 5H12a5 5 0 0 0-4.33 2.5L3.34 7A10 10 0 0 1 12 2z" fill="#ea4335"/><path d="M3.34 7l4.33 7.5A5 5 0 0 0 12 17v5A10 10 0 0 1 3.34 7z" fill="#34a853"/><path d="M20.66 7A10 10 0 0 1 12 22v-5a5 5 0 0 0 4.33-7.5H20.66z" fill="#fbbc05"/><circle cx="12" cy="12" r="4" fill="#ffffff"/><circle cx="12" cy="12" r="3" fill="#4285f4"/></svg>' },
      { id: 'msedge', label: 'Microsoft Edge', tokens: ['msedge'], svg: '<svg viewBox="0 0 24 24" width="18" height="18"><circle cx="12" cy="12" r="9.5" fill="#0078d4"/><path d="M6 15.5c1.5 2.5 5 4 8.5 3 2.5-.7 4-2.5 4.3-4.5-1.5 1.5-4 2-6.3 1.2-2.2-.8-3.2-2.7-2.8-4.7.3-1.7 1.8-3 3.8-3 2.4 0 4.2 1.7 4.2 4 0 .5-.1 1-.2 1.4 1.3-1 2-2.6 2-4.4C19.5 5 16.2 2.5 12 2.5 7 2.5 3.5 6.5 3.5 11.5c0 1.5.4 2.9 1.1 4z" fill="#35c1f1"/></svg>' },
      { id: 'brave', label: 'Brave Browser', tokens: ['brave'], svg: '<svg viewBox="0 0 24 24" width="18" height="18"><path fill="#fb542b" d="M12 2l7 3 2 6-3 8-6 3-6-3-3-8 2-6 7-3z"/><path fill="#ffffff" d="M12 6l4 2.5-1.2 4.5L12 16l-2.8-3L8 8.5 12 6z"/></svg>' },
      { id: 'firefox', label: 'Mozilla Firefox', tokens: ['firefox'], svg: '<svg viewBox="0 0 24 24" width="18" height="18"><circle cx="12" cy="12" r="9.5" fill="#ff7139"/><circle cx="13" cy="12.5" r="5" fill="#592acb"/><path d="M16 5c2.2 1.5 3.5 4 3.5 7a7.5 7.5 0 0 1-14.5 2.5c1.2 2 3.8 3 6.5 2.5 3-.5 4.8-3 4.5-6-.2-2.5-1.5-4.3 0-6z" fill="#ffbd4f"/></svg>' },
      { id: 'opera', label: 'Opera', tokens: ['opera'], svg: '<svg viewBox="0 0 24 24" width="18" height="18"><ellipse cx="12" cy="12" rx="8.5" ry="9.5" fill="none" stroke="#ff1b2d" stroke-width="4.2"/></svg>' },
    ];

    let configLoaded = false;
    let selectedAppIds = new Set();
    let lastFocusedInput = null;
    let isLoggedIn = false;

    function insertPlaceholder(token) {
      const target = lastFocusedInput || document.getElementById('activityNameTpl');
      const start = target.selectionStart || target.value.length;
      const end = target.selectionEnd || target.value.length;
      target.value = target.value.slice(0, start) + token + target.value.slice(end);
      target.focus();
      target.setSelectionRange(start + token.length, start + token.length);
    }

    function applyTpl(tpl, track, fallback) {
      const raw = (tpl || '').trim();
      if (!raw) return fallback;
      return raw
        .replace(/\\{title\\}/g, track.title || 'Unknown Track')
        .replace(/\\{artist\\}/g, track.artist || track.app_name || 'Unknown')
        .replace(/\\{album\\}/g, track.album || track.app_name || '')
        .replace(/\\{app\\}/g, track.app_name || 'Music');
    }

    function renderIconHtml(app) {
      if (app.icon) {
        return `<img class="app-icon ${app.invert ? 'invert-dark' : ''}" src="${app.icon}" alt="${esc(app.label)}" />`;
      }
      return `<span class="app-icon">${app.svg}</span>`;
    }

    function renderAppDropdown() {
      const menu = document.getElementById('dropdownMenu');
      menu.innerHTML = APP_CATALOG.map(app => {
        const checked = selectedAppIds.has(app.id);
        return `
          <div class="dropdown-option" onclick="toggleAppSelection('${app.id}', event)">
            <div class="dropdown-option-left">
              ${renderIconHtml(app)}
              <span class="dropdown-option-name">${esc(app.label)}</span>
            </div>
            <input type="checkbox" ${checked ? 'checked' : ''} tabindex="-1" />
          </div>
        `;
      }).join('');

      const count = selectedAppIds.size;
      document.getElementById('dropdownLabel').textContent =
        count > 0 ? `${count} aplikasi dipilih` : 'Pilih aplikasi diizinkan...';

      const chips = document.getElementById('selectedChips');
      chips.innerHTML = APP_CATALOG
        .filter(app => selectedAppIds.has(app.id))
        .map(app => `<span class="app-chip">${renderIconHtml(app)}${esc(app.label)}</span>`)
        .join('');
    }

    function toggleAppDropdown(e) {
      e.stopPropagation();
      const trigger = document.getElementById('dropdownTrigger');
      const menu = document.getElementById('dropdownMenu');
      const isOpen = menu.classList.toggle('open');
      trigger.classList.toggle('open', isOpen);
    }

    function toggleAppSelection(appId, e) {
      e.stopPropagation();
      if (selectedAppIds.has(appId)) {
        selectedAppIds.delete(appId);
      } else {
        selectedAppIds.add(appId);
      }
      renderAppDropdown();
    }

    document.addEventListener('click', (e) => {
      const dd = document.getElementById('appDropdown');
      if (dd && !dd.contains(e.target)) {
        document.getElementById('dropdownMenu').classList.remove('open');
        document.getElementById('dropdownTrigger').classList.remove('open');
      }
    });

    async function openDiscordLogin() {
      if (isLoggedIn) {
        await fetch('/api/auth/logout', { method: 'POST' });
        showToast('Akun Discord dilepas.');
        fetchStatus();
        return;
      }
      await fetch('/api/open-oauth', { method: 'POST' });
    }

    async function openGithubRepo() {
      await fetch('/api/open-github', { method: 'POST' });
    }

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
      const loginBtnText = document.getElementById('loginBtnText');
      const user = data.config.discord_user;

      isLoggedIn = !!(user && user.id);

      if (isLoggedIn) {
        dot.className = 'dot ok';
        rpcStatus.textContent = 'Discord: Terhubung';
        loginBtnText.textContent = 'Logout';
      } else {
        dot.className = 'dot err';
        rpcStatus.textContent = 'Discord: Belum Terhubung';
        loginBtnText.textContent = 'Login';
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

      // Render User Profile Header (PFP & Display Name)
      const profileBox = document.getElementById('userProfileBox');
      if (isLoggedIn) {
        profileBox.innerHTML = `
          <div class="profile-header">
            <div class="avatar-wrap">
              <img class="avatar-img" src="${esc(user.avatar_url)}" alt="${esc(user.display_name)}" />
              <span class="avatar-status"></span>
            </div>
            <div class="profile-names">
              <div class="profile-display">${esc(user.display_name)}</div>
              <div class="profile-username">@${esc(user.username)}</div>
            </div>
          </div>
        `;
      } else {
        profileBox.innerHTML = `
          <div class="profile-guest">
            <span>Belum login ke akun Discord. Klik tombol <b>Login</b> di atas untuk menampilkan profil kamu.</span>
          </div>
        `;
      }

      // Render Activity Preview directly below Profile
      const preview = document.getElementById('rpcPreview');
      const track = data.active_track;
      const payload = data.last_payload;
      if (track) {
        const art = (payload && payload.large_image) || data.config.default_large_image || '';
        const pct = track.duration_seconds > 0
          ? Math.min(100, (track.position_seconds / track.duration_seconds) * 100)
          : 0;
        const btnUrl = payload && payload.buttons && payload.buttons[0] ? payload.buttons[0].url : '';
        const actName = applyTpl(data.config.activity_name_template, track, track.app_name);
        const detText = applyTpl(data.config.details_template, track, track.title);
        const rawSt = applyTpl(data.config.state_template, track, track.artist || track.app_name);
        const stText = track.status === 'paused' ? `⏸ Paused • ${rawSt}` : rawSt;

        preview.innerHTML = `
          <div class="rpc-header">${data.config.use_listening_activity_type ? 'Listening to' : 'Playing'} ${esc(actName)}</div>
          <div class="rpc-body">
            <img class="rpc-art" src="${esc(art)}" onerror="this.style.visibility='hidden'" />
            <div class="rpc-info">
              <div class="rpc-title">${esc(detText)}</div>
              <div class="rpc-state">${esc(stText)}</div>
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

      if (!configLoaded) {
        const c = data.config;
        document.getElementById('useListening').checked = !!c.use_listening_activity_type;
        document.getElementById('showTimestamps').checked = !!c.show_timestamps;
        document.getElementById('fetchArt').checked = !!c.fetch_album_art;
        document.getElementById('showButton').checked = !!c.show_listen_button;
        document.getElementById('showPaused').checked = !!c.show_when_paused;
        document.getElementById('activityNameTpl').value = c.activity_name_template || '{app}';
        document.getElementById('detailsTpl').value = c.details_template || '{title}';
        document.getElementById('stateTpl').value = c.state_template || 'by {artist}';

        const allowedSet = new Set((c.allowed_apps || []).map(x => String(x).toLowerCase()));
        selectedAppIds = new Set();
        APP_CATALOG.forEach(app => {
          if (app.tokens.some(t => allowedSet.has(t))) {
            selectedAppIds.add(app.id);
          }
        });
        renderAppDropdown();
        configLoaded = true;
      }
    }

    async function saveConfig(e) {
      e.preventDefault();
      const allowedTokens = [];
      APP_CATALOG.forEach(app => {
        if (selectedAppIds.has(app.id)) {
          allowedTokens.push(...app.tokens);
        }
      });

      const patch = {
        use_listening_activity_type: document.getElementById('useListening').checked,
        show_timestamps: document.getElementById('showTimestamps').checked,
        fetch_album_art: document.getElementById('fetchArt').checked,
        show_listen_button: document.getElementById('showButton').checked,
        show_when_paused: document.getElementById('showPaused').checked,
        activity_name_template: document.getElementById('activityNameTpl').value.trim() || '{app}',
        details_template: document.getElementById('detailsTpl').value.trim() || '{title}',
        state_template: document.getElementById('stateTpl').value.trim() || 'by {artist}',
        allowed_apps: allowedTokens,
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


def _fetch_discord_profile(access_token: str) -> dict[str, str]:
    resp = requests.get(
        "https://discord.com/api/v10/users/@me",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=8.0,
    )
    if resp.status_code != 200:
        raise ValueError(f"Discord API error ({resp.status_code})")
    u = resp.json()
    uid = str(u["id"])
    username = u.get("username") or "user"
    display_name = u.get("global_name") or username
    avatar_hash = u.get("avatar")
    if avatar_hash:
        ext = "gif" if str(avatar_hash).startswith("a_") else "png"
        avatar_url = f"https://cdn.discordapp.com/avatars/{uid}/{avatar_hash}.{ext}?size=128"
    else:
        default_idx = (int(uid) >> 22) % 6
        avatar_url = f"https://cdn.discordapp.com/embed/avatars/{default_idx}.png"
    return {
        "id": uid,
        "username": username,
        "display_name": display_name,
        "avatar_url": avatar_url,
    }


class DashboardServer:
    """Background HTTP server for the local desktop UI."""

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

            def _send_html(self, html: str, status: int = HTTPStatus.OK) -> None:
                body = html.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _serve_asset(self, rel_path: str) -> None:
                clean = unquote(rel_path).lstrip("/")
                try:
                    target = (ASSETS_DIR / clean).resolve()
                    assets_root = ASSETS_DIR.resolve()
                    if not str(target).startswith(str(assets_root)) or not target.is_file():
                        self.send_error(HTTPStatus.NOT_FOUND)
                        return
                    content_type, _ = mimetypes.guess_type(str(target))
                    data = target.read_bytes()
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", content_type or "application/octet-stream")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "public, max-age=3600")
                    self.end_headers()
                    self.wfile.write(data)
                except Exception:
                    self.send_error(HTTPStatus.INTERNAL_SERVER_ERROR)

            def do_GET(self) -> None:
                path = urlparse(self.path).path
                if path in ("/", "/index.html"):
                    self._send_html(DASHBOARD_HTML)
                elif path == "/auth/callback":
                    self._send_html(OAUTH_CALLBACK_HTML)
                elif path == "/api/status":
                    self._send_json(outer._get_status())
                elif path.startswith("/assets/"):
                    self._serve_asset(path[len("/assets/"):])
                else:
                    self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

            def do_POST(self) -> None:
                path = urlparse(self.path).path
                length = int(self.headers.get("Content-Length", "0") or 0)
                raw = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    data = {}

                if path == "/api/config":
                    updated = outer._update_config(data)
                    self._send_json({"ok": True, "config": updated})
                elif path == "/api/toggle":
                    enabled = outer._toggle()
                    self._send_json({"ok": True, "enabled": enabled})
                elif path == "/api/refresh":
                    outer._refresh()
                    self._send_json({"ok": True})
                elif path == "/api/open-oauth":
                    webbrowser.open(build_discord_oauth_url(outer.host, outer.port))
                    self._send_json({"ok": True})
                elif path == "/api/open-github":
                    webbrowser.open(GITHUB_REPO_URL)
                    self._send_json({"ok": True})
                elif path == "/api/auth/token":
                    token = str(data.get("access_token") or "").strip()
                    if not token:
                        self._send_json({"ok": False, "error": "Token kosong"}, HTTPStatus.BAD_REQUEST)
                        return
                    try:
                        user = _fetch_discord_profile(token)
                        outer._update_config({"discord_user": user})
                        self._send_json({"ok": True, "user": user})
                    except Exception as exc:
                        self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
                elif path == "/api/auth/logout":
                    outer._update_config({"discord_user": None})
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
