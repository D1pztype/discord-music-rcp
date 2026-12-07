@echo off
cd /d "%~dp0"
echo === Setup Discord Music RPC ===
if not exist ".venv\Scripts\python.exe" (
    echo Membuat virtual environment...
    python -m venv .venv
)
echo Menginstall dependencies...
.venv\Scripts\pip.exe install -r requirements.txt
echo.
echo Setup selesai! Jalankan start.bat untuk memulai aplikasi.
pause
