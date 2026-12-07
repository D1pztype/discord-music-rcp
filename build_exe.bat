@echo off
cd /d "%~dp0"
echo === Build DiscordMusicRPC.exe ===
if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment belum ada. Jalankan setup.bat terlebih dahulu.
    pause
    exit /b 1
)
.venv\Scripts\pip.exe install pyinstaller
.venv\Scripts\pyinstaller.exe --noconfirm --onefile --windowed ^
  --icon "assets\DiscordMusicRCP.ico" ^
  --add-data "assets;assets" ^
  --collect-all winrt ^
  --collect-all webview ^
  --collect-all pythonnet ^
  --collect-all clr_loader ^
  --hidden-import pystray._win32 ^
  --name DiscordMusicRPC main.py
echo.
echo Build selesai! Cek file di folder dist\DiscordMusicRPC.exe
pause
