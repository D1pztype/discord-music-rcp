; Inno Setup Script for Discord Music RPC
; Compile this file with Inno Setup Compiler (https://jrsoftware.org/isinfo.php)
; after running build_exe.bat to generate dist\DiscordMusicRPC.exe

#define MyAppName "Discord Music RPC"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Discord Music RPC Contributors"
#define MyAppURL "https://github.com/D1pztype/discord-music-rcp"
#define MyAppExeName "DiscordMusicRPC.exe"

[Setup]
AppId={{8E3D9A1B-6C4E-4B9A-9D2F-5A1F7C8B9E01}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=LICENSE
SetupIconFile=assets\DiscordMusicRCP.ico
OutputDir=dist
OutputBaseFilename=DiscordMusicRPC-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "startupicon"; Description: "Jalankan otomatis saat Windows menyala (Start with Windows)"; GroupDescription: "Opsi Tambahan:"; Flags: unchecked

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
