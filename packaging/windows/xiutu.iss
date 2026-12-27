#ifndef AppVersion
  #define AppVersion "1.6.0"
#endif

[Setup]
AppId={{6B7F2C1E-9A43-4E1D-9C2B-58A1D0E7F311}
AppName=xiutu
AppVersion={#AppVersion}
AppPublisher=sincalanon
AppPublisherURL=https://github.com/sincalanon/xiutu
DefaultDirName={localappdata}\Programs\xiutu
DefaultGroupName=xiutu
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=xiutu-{#AppVersion}-win-x64-cpu-setup
Compression=lzma2/ultra64
SolidCompression=yes
LZMANumBlockThreads=4
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
UninstallDisplayName=xiutu

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\..\build\win\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\models"

[Icons]
Name: "{group}\xiutu"; Filename: "{app}\xiutu.bat"; WorkingDir: "{app}"
Name: "{group}\Uninstall xiutu"; Filename: "{uninstallexe}"
Name: "{autodesktop}\xiutu"; Filename: "{app}\xiutu.bat"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\xiutu.bat"; Description: "Launch xiutu"; Flags: postinstall nowait skipifsilent shellexec

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"
