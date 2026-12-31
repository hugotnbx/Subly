; Compiled by tools/installers.py, which gives Version, Source and Output.
; Installs for the current user: no administrator rights are requested.

[Setup]
AppId={{6B0F4B53-6A0B-4E0B-9C1B-2D6B6C5B8E11}
AppName=Subly
AppVersion={#Version}
AppVerName=Subly {#Version}
AppPublisher=Subly
VersionInfoVersion={#Version}
DefaultDirName={autopf}\Subly
DisableProgramGroupPage=yes
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
; Held by the application while it runs, so that its files are never in use.
AppMutex=Subly.Desktop
SetupIconFile={#Root}\assets\Subly_icon.ico
UninstallDisplayIcon={app}\Subly.exe
UninstallDisplayName=Subly
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes
OutputDir={#Output}
OutputBaseFilename=Subly-windows-x64-setup
; "/PORTABLE=1" only unpacks the files: no shortcut, registry key or uninstaller.
Uninstallable=not IsPortable
CreateUninstallRegKey=not IsPortable
UsePreviousAppDir=not IsPortable
UsePreviousTasks=not IsPortable
UsePreviousLanguage=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Check: not IsPortable

[InstallDelete]
; Files of the previous version. Only in a folder that already contains Subly.
Type: filesandordirs; Name: "{app}\_internal"; Check: HasSubly

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#Root}\packaging\THIRD-PARTY.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Subly"; Filename: "{app}\Subly.exe"; AppUserModelID: "Subly.Desktop"; Check: not IsPortable
Name: "{autodesktop}\Subly"; Filename: "{app}\Subly.exe"; AppUserModelID: "Subly.Desktop"; Tasks: desktopicon

[Run]
Filename: "{app}\Subly.exe"; Description: "{cm:LaunchProgram,Subly}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{userappdata}\Subly\settings.json"
Type: files; Name: "{userappdata}\Subly\subly.log"
Type: dirifempty; Name: "{userappdata}\Subly"

[Code]
function IsPortable: Boolean;
begin
  Result := ExpandConstant('{param:PORTABLE|0}') = '1';
end;

function HasSubly: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\Subly.exe'));
end;
