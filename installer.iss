; Inno Setup script for RecordForge.
; Build the app first:  python -m PyInstaller RecordForge.spec --noconfirm
; Then compile:         ISCC.exe /DAppVersion=2.2.0 installer.iss
; To sign it, set up a sign tool named "sign" in Inno Setup and add /DSIGN.

#ifndef AppVersion
  #define AppVersion "2.2.0"
#endif

[Setup]
; AppId stays "RecordForge" so an update replaces the version already installed.
AppId=RecordForge
AppName=RecordForge
AppVersion={#AppVersion}
AppPublisher=Michael Nocito
AppPublisherURL=https://github.com/michaelnocito/recordforge
AppSupportURL=https://github.com/michaelnocito/recordforge/issues
; Installs for the person running it, so Windows never asks for an
; administrator or shows its "Unknown publisher" permission prompt.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline
DefaultDirName={autopf}\RecordForge
DefaultGroupName=RecordForge
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=RecordForgeSetup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\RecordForge.exe
VersionInfoVersion={#AppVersion}
VersionInfoCompany=Michael Nocito
VersionInfoProductName=RecordForge
VersionInfoDescription=RecordForge Setup
#ifdef SIGN
SignTool=sign
SignedUninstaller=yes
#endif

[Files]
Source: "dist\RecordForge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\RecordForge"; Filename: "{app}\RecordForge.exe"
Name: "{autodesktop}\RecordForge"; Filename: "{app}\RecordForge.exe"

[Run]
Filename: "{app}\RecordForge.exe"; Description: "Launch RecordForge"; Flags: nowait postinstall skipifsilent
