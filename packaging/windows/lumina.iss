#ifndef AppVersion
  #define AppVersion "1.6.0"
#endif

[Setup]
AppId={{6B7F2C1E-9A43-4E1D-9C2B-58A1D0E7F311}
AppName=Lumina
AppVersion={#AppVersion}
AppPublisher=sincalanon
AppPublisherURL=https://github.com/sincalanon/Lumina
DefaultDirName={localappdata}\Programs\Lumina
DefaultGroupName=Lumina
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=Lumina-{#AppVersion}-win-x64-cpu-setup
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes
LZMADictionarySize=65536
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=lumina.ico
UninstallDisplayIcon={app}\lumina.ico
UninstallDisplayName=Lumina

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\..\build\win\*"; DestDir: "{app}"; Excludes: "__pycache__,*.pyc"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\models"

[Icons]
Name: "{group}\Lumina"; Filename: "{app}\lumina.bat"; WorkingDir: "{app}"; IconFilename: "{app}\lumina.ico"
Name: "{group}\Uninstall Lumina"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Lumina"; Filename: "{app}\lumina.bat"; WorkingDir: "{app}"; IconFilename: "{app}\lumina.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\lumina.bat"; Description: "Launch Lumina"; Flags: postinstall nowait skipifsilent shellexec

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"
