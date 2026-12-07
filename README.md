<div align="center">
  <img src="assets/Music-RPC.png" alt="Music RPC" height="72" />
  <br /><br />

  **Universal Discord Rich Presence Custom for YouTube Music, Spotify, Apple Music, SoundCloud & more on Windows. Currently in Indonesian language🇮🇩**

  [![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
  [![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
  [![License](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)
  [![GitHub](https://img.shields.io/badge/Repo-D1pztype%2Fdiscord--music--rcp-181717?style=for-the-badge&logo=github)](https://github.com/D1pztype/discord-music-rcp)

  <br />
  <img src="assets/screenshot.png" alt="Music RPC Desktop UI Screenshot" width="900" />
</div>

---

## ✨ Features

| Feature | Description |
| :--- | :--- |
| **🎧 Universal Media Detection** | Automatically reads currently playing tracks via **Windows SMTC** — no browser extensions or music account logins required. |
| **🖥️ Native Desktop App + System Tray** | Built with **PyWebView** and **Windows System Tray** support. Close the window to keep syncing silently in the background. |
| **👤 Discord OAuth2 Profile Preview** | Connect your Discord account with one click to view your live **avatar, display name, and real-time Rich Presence card**. |
| **✏️ Custom Activity Placeholders** | Customize what shows in `Listening to ...`, Details, and State using `{title}`, `{artist}`, `{album}`, and `{app}`. |
| **🖼️ Auto High-Res Album Art** | Automatically fetches album artwork via public iTunes & Deezer APIs with local caching. |
| **🎛️ Visual App Filter Dropdown** | Choose exactly which music apps and browsers to track from a logo-equipped multi-select dropdown. |
| **🔒 Privacy-First & Local** | Runs 100% locally on your PC. No telemetry, no external servers, no Discord tokens stored remotely. |

---

## 🎵 Supported Players

Works out of the box with any Windows player that integrates with **Windows System Media Transport Controls (SMTC)**:

- **YouTube Music** (Chrome, Edge, Brave, Firefox, Opera, PWA, Desktop)
- **Spotify**
- **Apple Music / iTunes**
- **Deezer**
- **SoundCloud**
- **TIDAL**
- **foobar2000**, **VLC Media Player**, **MusicBee**, and more.

---

## 🚀 Quick Start

### Option 1 — Download `.exe` (Recommended, No Python Required)
1. Download **`DiscordMusicRPC.exe`** (or **`DiscordMusicRPC-Setup.exe`**) from the [Releases](https://github.com/D1pztype/discord-music-rcp/releases) page.
2. Make sure **Discord Desktop** is open on your PC.
3. Run **DiscordMusicRPC.exe**, click **Login** to connect your Discord profile, and play a song!

### Option 2 — Run from Source
```bash
git clone https://github.com/D1pztype/discord-music-rcp.git
cd discord-music-rcp
```
Double-click **`setup.bat`** to install dependencies, then run **`start.bat`** (or via terminal):
```bat
python -m venv .venv
.venv\Scripts\pip.exe install -r requirements.txt
.venv\Scripts\python.exe main.py
```

---

## ✏️ Custom Activity Placeholders

Personalize how your Rich Presence appears on Discord using dynamic placeholders:

| Placeholder | Replaced With | Example |
| :--- | :--- | :--- |
| `{title}` | Current track title | `Every Summertime` |
| `{artist}` | Artist name (auto-strips `- Topic`) | `NIKI` |
| `{album}` | Album name | `Shang-Chi Soundtrack` |
| `{app}` | Source music player / browser | `YouTube Music / Chrome` |

> **Tip:** Set **Nama Activity** to `{title}` to display **`Listening to Every Summertime`** instead of the app name!

---

## 📦 Building Standalone `.exe` & Windows Installer

1. Build the standalone executable using PyInstaller:
   ```bat
   build_exe.bat
   ```
   Output: `dist\DiscordMusicRPC.exe`
2. *(Optional)* Compile **`installer.iss`** with [Inno Setup](https://jrsoftware.org/isdl.php) to generate **`dist\DiscordMusicRPC-Setup.exe`** (includes Desktop shortcut, Start with Windows option, and Windows Uninstaller). See [INSTALLER_GUIDE.md](INSTALLER_GUIDE.md) for details.

---

## 📂 Project Structure

```text
discord-music-rcp/
├── assets/                 # App logos, player icons, DiscordMusicRCP.ico, screenshot
├── main.py                 # Desktop app entry point (PyWebView + System Tray)
├── web_dashboard.py        # Local UI server, OAuth2 callback & REST API
├── media_detector.py       # Windows SMTC (WinRT) media session reader
├── discord_rpc.py          # Discord IPC Rich Presence controller
├── artwork_fetcher.py      # Automatic album cover lookup + local cache
├── tray_app.py             # Windows System Tray icon & menu
├── config.py               # Thread-safe configuration manager
├── test_app.py             # Automated verification tests
├── build_exe.bat           # PyInstaller standalone .exe builder
├── installer.iss           # Inno Setup Windows installer script
├── INSTALLER_GUIDE.md      # Packaging & installer guide
├── TERMS_OF_SERVICE.md     # Terms of Service
├── PRIVACY_POLICY.md       # Privacy Policy
└── LICENSE                 # MIT License
```

---

## 📜 Legal & Contributing

- **Contributing:** PRs and issues are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md).
- **Legal:** [Terms of Service](TERMS_OF_SERVICE.md) · [Privacy Policy](PRIVACY_POLICY.md)
- **License:** Released under the [MIT License](LICENSE).
