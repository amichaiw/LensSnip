#define MyAppName "LensSnip"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "LensSnip"
#define MyAppExeName "LensSnip.exe"

[Setup]
AppId={{8F3E4A2B-1D5C-4E7F-9A0B-6C8D2E4F1A3B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=installer_output
OutputBaseFilename=LensSnip_Setup_{#MyAppVersion}
SetupIconFile=assets\lenssnip.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "startmenu";   Description: "Create a Start Menu shortcut";          GroupDescription: "Shortcuts:"
Name: "desktopicon"; Description: "Create a Desktop shortcut";             GroupDescription: "Shortcuts:"
Name: "autostart";   Description: "Start LensSnip when Windows starts";    GroupDescription: "System:"

[Files]
Source: "dist\LensSnip.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}";           Filename: "{app}\{#MyAppExeName}"; Tasks: startmenu
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}";        Tasks: startmenu
Name: "{userdesktop}\{#MyAppName}";     Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; \
    ValueType: string; ValueName: "{#MyAppName}"; \
    ValueData: """{app}\{#MyAppExeName}"""; \
    Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; \
    Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "taskkill.exe"; Parameters: "/F /IM {#MyAppExeName}"; \
    Flags: runhidden; RunOnceId: "KillLensSnip"
