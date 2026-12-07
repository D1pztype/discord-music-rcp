# Panduan Build `.exe` & Installer Windows (Inno Setup)

Panduan ini menjelaskan cara mem-package **Discord Music RPC** menjadi file `.exe` mandiri dan installer `DiscordMusicRPC-Setup.exe` agar bisa langsung dipakai di PC orang lain tanpa perlu menginstall Python.

---

## Langkah 1 — Build `DiscordMusicRPC.exe` (PyInstaller)

1. Pastikan semua dependencies sudah terinstall (jalankan `setup.bat` jika belum).
2. Jalankan **`build_exe.bat`** (klik dua kali atau lewat terminal).
3. Tunggu hingga selesai. File executable mandiri akan muncul di:
   ```text
   dist\DiscordMusicRPC.exe
   ```
   > **Catatan:** File `dist\DiscordMusicRPC.exe` sudah bisa langsung dibagikan sebagai versi *portable* (tanpa installer).

---

## Langkah 2 — Buat Installer `DiscordMusicRPC-Setup.exe` (Inno Setup)

1. Download dan install **Inno Setup** dari: https://jrsoftware.org/isdl.php
2. Buka aplikasi **Inno Setup Compiler**.
3. Klik **File → Open**, lalu pilih file **`installer.iss`** di folder project ini.
4. Klik **Build → Compile** (atau tekan `Ctrl + F9`).
5. Installer siap pakai akan dibuat di:
   ```text
   dist\DiscordMusicRPC-Setup.exe
   ```

### Fitur Installer
- Tidak memerlukan hak Administrator (`PrivilegesRequired=lowest`).
- Opsi membuat **Desktop Shortcut**.
- Opsi **Start with Windows** (otomatis jalan di System Tray saat PC dinyalakan).
- Dilengkapi **Uninstaller** resmi di Windows *Add or Remove Programs*.
