; LUKA — Inno Setup kurulum dosyası (Faz 5.7)
#define MyAppName "Luka"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Luka"
#define MyAppExeName "Luka.exe"

[Setup]
AppId={{8E1F2C4A-3B7D-4F1E-9A6C-LUKA10000000}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=..\dist
OutputBaseFilename=LukaKurulum
Compression=lzma
SolidCompression=yes

[Files]
Source: "..\dist\Luka\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Luka'yı başlat"; Flags: nowait postinstall skipifsilent
