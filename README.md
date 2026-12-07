<<<<<<< HEAD
# ![Discord RCP Logo](content\Music-RCP.png)
=======
# ![Discord RCP Logo](content/Music-RCP.png)
>>>>>>> 4415e2bc25e3dbd7cce2402ab7c2338b18f37aac
# Discord Music RPC

[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6?logo=windows)](https://www.microsoft.com/windows)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

An open-source, lightweight Windows utility that automatically syncs your currently playing music from **YouTube Music** (Chrome, Edge, Brave, Firefox, PWA, or desktop), **Spotify**, **Apple Music**, **SoundCloud**, **TIDAL**, **Deezer**, **VLC**, **foobar2000**, and any other Windows media player to **Discord Rich Presence** (`Listening to ...`).

No browser extension, no account login, and no API keys required.

---

## Features

- **Universal Media Detection (Windows SMTC)** - Reads media metadata directly from Windows System Media Transport Controls, working out of the box with browsers and desktop players.
- **Native "Listening to" Status & Live Progress Bar** - Displays track title, artist, album, and real-time elapsed/remaining progress on your Discord profile.
- **Automatic High-Res Album Cover Art** - Resolves album artwork automatically via public iTunes & Deezer search APIs with local JSON caching.
- **"Listen on YouTube Music" Button** - Lets friends jump straight to the song you're listening to.
- **System Tray + Local Web Dashboard** - Runs quietly in the Windows taskbar tray with a Discord-themed dashboard at `http://127.0.0.1:8765` for live preview, app allowlist/ignorelist filtering, and activity logs.
- **Privacy-Friendly & Zero Hardcoded Secrets** - Personal settings (`config.json`) and artwork cache (`artwork_cache.json`) stay strictly local and are excluded from Git.

---

## Requirements

- **Windows 10 or Windows 11**
- **Python 3.10+** (when running from source)
- **Discord Desktop App** running locally (Rich Presence IPC requires the desktop client)

---

## Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/discord-music-rpc.git
cd discord-music-rpc
```

### 2. Install dependencies
Double-click **`setup.bat`**, or run in terminal:
```bat
python -m venv .venv
.venv\Scripts\pip.exe install -r requirements.txt
```

### 3. Create your Discord Application Client ID (1 minute)
1. Open the [Discord Developer Portal](https://discord.com/developers/applications).
2. Click **New Application** and name it (e.g. **`YouTube Music`** - this name appears in `Listening to YouTube Music`).
3. Copy the **Application ID** from *General Information*.

### 4. Run the app
Double-click **`start.bat`**, or run:
```bat
.venv\Scripts\python.exe main.py --open
```
1. The dashboard opens automatically at `http://127.0.0.1:8765`.
2. Paste your **Discord Client ID** and click **Save / Simpan Pengaturan**.
3. Play any song in YouTube Music (or any supported player) - your Discord profile updates automatically!

---

## CLI Mode (Without System Tray)

```bat
.venv\Scripts\python.exe main.py --no-tray --open
```

Optional flags:
- `--no-tray`: Run in terminal without a system tray icon.
- `--open`: Open the web dashboard in your default browser on launch.
- `--port <number>`: Override the local dashboard port (default: `8765`).

---

## Building a Standalone `.exe` (For GitHub Releases)

To distribute a single executable for users who don't have Python installed, run:
```bat
build_exe.bat
```
The compiled executable will be created at `dist\DiscordMusicRPC.exe`.

---

## Project Structure

```text
discord-music-rpc/
├── main.py                # Application orchestrator & CLI entry point
├── media_detector.py      # Windows SMTC (WinRT) media session reader
├── artwork_fetcher.py     # Automatic album art lookup + local cache
├── discord_rpc.py         # Discord IPC Rich Presence controller
├── web_dashboard.py       # Local HTTP web dashboard & REST API
├── tray_app.py            # Windows System Tray icon & menu
├── config.py              # Thread-safe JSON config manager
├── config.example.json    # Sample configuration schema
├── test_app.py            # Automated verification tests
├── setup.bat              # One-click Windows venv & dependency setup
├── start.bat              # One-click background launcher
├── build_exe.bat          # PyInstaller standalone .exe builder
├── requirements.txt       # Python dependencies
├── CONTRIBUTING.md        # Contribution guide
└── LICENSE                # MIT License
```

---

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting a Pull Request.

## License

This project is licensed under the [MIT License](LICENSE).
