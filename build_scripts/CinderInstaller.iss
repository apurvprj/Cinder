#define MyAppName "Cinder"
#define MyAppVersion "0.2.0"
#define MyAppPublisher "Cinder"
#define MyAppExeName "cinder.exe"

[Setup]
AppId={{8B6F3B6A-7F24-4B7D-9B11-4F1B0B77A1D3}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Cinder
DefaultGroupName=Cinder
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
OutputDir=..\release
OutputBaseFilename=Cinder-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName}
ChangesEnvironment=yes
CloseApplications=no

[Files]
Source: "..\dist\cinder.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\examples\*.cin"; DestDir: "{app}\examples"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Cinder Examples"; Filename: "{app}\examples"
Name: "{group}\Uninstall Cinder"; Filename: "{uninstallexe}"

[Code]
const
  EnvironmentKey = 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment';

function NormalizePath(const Value: string): string;
begin
  Result := RemoveBackslashUnlessRoot(Trim(Value));
end;

procedure AddCinderToPath();
var
  ExistingPath, CinderPath: string;
begin
  CinderPath := NormalizePath(ExpandConstant('{app}'));

  if not RegQueryStringValue(HKLM, EnvironmentKey, 'Path', ExistingPath) then
    ExistingPath := '';

  if Pos(';' + Uppercase(CinderPath) + ';',
         ';' + Uppercase(ExistingPath) + ';') = 0 then
  begin
    if (ExistingPath <> '') and (ExistingPath[Length(ExistingPath)] <> ';') then
      ExistingPath := ExistingPath + ';';

    ExistingPath := ExistingPath + CinderPath;
    RegWriteExpandStringValue(HKLM, EnvironmentKey, 'Path', ExistingPath);
  end;
end;

procedure RemoveCinderFromPath();
var
  ExistingPath, CinderPath, NewPath, Part: string;
  StartPos, SeparatorPos: Integer;
begin
  CinderPath := NormalizePath(ExpandConstant('{app}'));

  if not RegQueryStringValue(HKLM, EnvironmentKey, 'Path', ExistingPath) then
    Exit;

  NewPath := '';
  StartPos := 1;

  while StartPos <= Length(ExistingPath) do
  begin
    SeparatorPos := Pos(';', Copy(ExistingPath, StartPos, MaxInt));

    if SeparatorPos = 0 then
    begin
      Part := Trim(Copy(ExistingPath, StartPos, MaxInt));
      StartPos := Length(ExistingPath) + 1;
    end
    else
    begin
      Part := Trim(Copy(ExistingPath, StartPos, SeparatorPos - 1));
      StartPos := StartPos + SeparatorPos;
    end;

    if (Part <> '') and (CompareText(NormalizePath(Part), CinderPath) <> 0) then
    begin
      if NewPath <> '' then
        NewPath := NewPath + ';';
      NewPath := NewPath + Part;
    end;
  end;

  RegWriteExpandStringValue(HKLM, EnvironmentKey, 'Path', NewPath);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    AddCinderToPath();
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RemoveCinderFromPath();
end;
