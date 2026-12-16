; VaultBridge Windows Quick Setup. Only the bootstrap creates the installation.
[Setup]
AppName=VaultBridge
AppVersion=VB-163F
AppVerName=VaultBridge Quick Setup
SetupArchitecture=x64
ArchitecturesAllowed=x64os
PrivilegesRequired=lowest
; uv creates and resolves its own 3.12 junction inside runtime (Windows error 448
; with inherited RedirectionGuard). Require the same ordinary token as setup.ps1.
RedirectionGuard=no
CreateAppDir=no
Uninstallable=no
CloseApplications=no
AllowCancelDuringInstall=no
DisableWelcomePage=no
DisableReadyPage=yes
WizardStyle=modern
SetupIconFile=VaultBridge.ico
WizardImageFile=welcome.png
WizardSmallImageFile=logo.png
OutputBaseFilename=VaultBridge-Setup-x64

[Messages]
WelcomeLabel1=VaultBridge Quick Setup
WelcomeLabel2=Connect one local Markdown or Obsidian vault to ChatGPT Desktop or Codex with read-only access.%n%nSetup downloads a private Python runtime to check the folder. You will review its storage identity before approving access and installing dependencies.%n%nInternet required. Run as a normal user. Client registration is optional.
FinishedHeadingLabel=VaultBridge installation verified
FinishedLabelNoIcons=Both local MCP checks passed. AI client registration has not been requested.%n%nChoose Connect ChatGPT & Codex to review an optional change to your Windows user settings. Close supported clients before approving it.%n%nChoose Finish to skip. For manual setup, open client.toml and the instructions below.
ExitSetupMessage=Exit VaultBridge Setup?%n%nAny partial downloads will remain in place. Check QuickSetup.txt before cleanup.

[Files]
Source: "payload\*"; DestDir: "{tmp}\payload"; Flags: recursesubdirs dontcopy notimestamp

[Run]
Filename: "{sys}\notepad.exe"; Parameters: """{code:Home}\client.toml"""; Description: "Open client.toml in Notepad"; Flags: postinstall nowait unchecked
Filename: "{sys}\notepad.exe"; Parameters: """{code:Home}\WINDOWS.md"""; Description: "Open connection and removal instructions"; Flags: postinstall nowait unchecked

[Code]
var
  Vault: TInputDirWizardPage;
  Desktop, Semantic: TNewCheckBox;
  Progress: TOutputMarqueeProgressWizardPage;
  Failure: String;
  ConnectButton: TNewButton;

function Home(Param: String): String;
begin
  Result := AddBackslash(GetEnv('LOCALAPPDATA')) + 'VaultBridge';
end;

function InitializeSetup: Boolean;
begin
  Result := not WizardSilent;
  if Result and IsAdmin then begin
    MsgBox('Start VaultBridge Setup normally, without Run as administrator.', mbError, MB_OK);
    Result := False;
  end;
end;

function LaunchHint: String;
begin
  Result := 'Before starting your client, open VaultBridge Desktop in %LOCALAPPDATA%\VaultBridge.';
  if Semantic.Checked then
    Result := Result + ' Model download and indexing start on first launch. Check the tray for semantic readiness.';
end;

procedure ConnectClick(Sender: TObject);
var
  Code: Integer;
  Status: String;
begin
  ConnectButton.Enabled := False;
  WizardForm.NextButton.Enabled := False;
  try
    Status := 'Client registration failed. Use client.toml and the manual instructions below.';
    if Exec(Home('') + '\runtime\cpython-3.12.13-windows-x86_64-none\python.exe',
        '-I -S -B -X utf8 "' + Home('') + '\quick_setup.py" --connect', Home(''),
        SW_HIDE, ewWaitUntilTerminated, Code) then begin
      case Code of
        0: Status := 'AI client registration successful. Restart your client and verify ten tools with /mcp.';
        2: Status := 'Registration cancelled. Choose Connect to retry or Finish to skip.';
        3: Status := 'Already connected. Restart your client and verify ten tools with /mcp.';
      end;
    end;
    if Desktop.Checked then Status := LaunchHint + #13#10#13#10 + Status;
    WizardForm.FinishedLabel.Caption := 'Both local MCP checks passed.' + #13#10#13#10 + Status;
  finally
    WizardForm.NextButton.Enabled := True;
    ConnectButton.Enabled := True;
  end;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  ConnectButton.Visible := CurPageID = wpFinished;
  if ConnectButton.Visible and Desktop.Checked then
    WizardForm.FinishedLabel.Caption :=
      'Both local MCP checks passed. AI client registration has not been requested.' + #13#10#13#10 +
      LaunchHint + #13#10#13#10 +
      'Close clients before choosing Connect to review registration, or choose Finish to skip.';
end;

procedure DesktopClick(Sender: TObject);
begin
  Semantic.Enabled := Desktop.Checked;
  if not Desktop.Checked then Semantic.Checked := False;
end;

procedure InitializeWizard;
begin
  ConnectButton := TNewButton.Create(WizardForm);
  ConnectButton.Parent := WizardForm.NextButton.Parent;
  ConnectButton.Visible := False;
  ConnectButton.Caption := 'Connect ChatGPT && Codex';
  ConnectButton.SetBounds(WizardForm.NextButton.Left - ScaleX(192), WizardForm.NextButton.Top,
    ScaleX(180), WizardForm.NextButton.Height);
  ConnectButton.Anchors := [akRight, akBottom];
  ConnectButton.OnClick := @ConnectClick;
  Vault := CreateInputDirPage(wpWelcome, 'Choose your vault and profile', 'Choose Next to download private Python and review access.',
    'Keep your vault separate from %LOCALAPPDATA%\VaultBridge. Network shares, links and drive roots are unsupported.' + #13#10#13#10 +
    'Lightweight starts with each client. For a shared runtime, choose Desktop and launch it manually before connecting.',
    False, '');
  Vault.Add('Markdown or Obsidian folder');
  Desktop := TNewCheckBox.Create(Vault);
  Desktop.Parent := Vault.Surface;
  Desktop.SetBounds(0, Vault.Edits[0].Top + Vault.Edits[0].Height + ScaleY(16), Vault.SurfaceWidth, ScaleY(20));
  Desktop.Caption := 'Install VaultBridge Desktop with a system tray icon';
  Desktop.Checked := False;
  Semantic := TNewCheckBox.Create(Vault);
  Semantic.Parent := Vault.Surface;
  Semantic.SetBounds(ScaleX(16), Desktop.Top + Desktop.Height + ScaleY(4), Vault.SurfaceWidth - ScaleX(16), ScaleY(20));
  Semantic.Caption := 'Enable semantic search (local model, initial download)';
  Semantic.Checked := False;
  Semantic.Enabled := False;
  Desktop.OnClick := @DesktopClick;
  Progress := CreateOutputMarqueeProgressPage('Setting up VaultBridge', 'Keep this window open until the checks finish.');
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Path: String;
begin
  Result := True;
  if CurPageID = Vault.ID then begin
    Path := RemoveBackslashUnlessRoot(Vault.Values[0]);
    { Only a literal drive path can cross the quoted -File argument boundary. }
    Result := (Length(Path) > 3) and (Copy(Path, 2, 2) = ':\') and
      (Pos('"', Path) = 0) and (Copy(Path, Length(Path), 1) <> '\') and DirExists(Path);
    if not Result then
      MsgBox('Select an existing local vault folder.', mbError, MB_OK)
    else
      Vault.Values[0] := Path;
  end;
end;

function DriveType(Root: String): UINT;
  external 'GetDriveTypeW@kernel32.dll';
function Attributes(Path: String): DWORD;
  external 'GetFileAttributesW@kernel32.dll';
function OpenDirectory(Path: String; Access, Share: DWORD; Security: UINT_PTR;
  Disposition, Flags: DWORD; Template: THandle): THandle;
  external 'CreateFileW@kernel32.dll';
function FinalPath(Dir: THandle; Buffer: String; Size, Flags: DWORD): DWORD;
  external 'GetFinalPathNameByHandleW@kernel32.dll';
function CloseHandle(Dir: THandle): BOOL;
  external 'CloseHandle@kernel32.dll';

{ The bootstrap cannot run until after extraction. Require ordinary fixed-drive
  directories here and compare normalized volume paths, including 8.3 aliases. }
function DirectoryBoundary(Path: String): String;
var
  Parent, Buffer: String;
  Dir: THandle;
  Count: DWORD;
begin
  Result := '';
  Path := RemoveBackslashUnlessRoot(ExpandFileName(Path));
  if (Length(Path) <= 3) or (Copy(Path, 2, 2) <> ':\') or
     (DriveType(Copy(Path, 1, 3)) <> 3) then Exit;
  Parent := Path;
  while Length(Parent) > 3 do begin
    { Require DIRECTORY without REPARSE_POINT. Invalid attributes also fail. }
    if (Attributes(Parent) and $410) <> $10 then Exit;
    Parent := ExtractFileDir(Parent);
  end;
  { Metadata only, share read/write/delete, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS. }
  Dir := OpenDirectory(Path, 0, 7, 0, 3, $02000000, 0);
  if Dir = THandle(-1) then Exit;
  try
    SetLength(Buffer, 32768);
    Count := FinalPath(Dir, Buffer, Length(Buffer), 1); { VOLUME_NAME_GUID }
    if (Count > 0) and (Count < Length(Buffer)) then
      Result := AddBackslash(Copy(Buffer, 1, Count));
  finally
    CloseHandle(Dir);
  end;
end;

{ Only display recognized setup stages. Never relay arbitrary child output to the wizard or log. }
procedure SetupOutput(const Line: String; const Error, FirstLine: Boolean);
begin
  if Error then Exit;
  if Pos('VB failure: ', Line) = 1 then begin
    if Failure = '' then Failure := Copy(Line, 13, Length(Line));
  end else if Line = 'VB python' then
    Progress.SetText('Installing private Python from GitHub...', '')
  else if Line = 'VB storage' then begin
    Progress.SetText('Check the folder in the read-only access window.', '');
    Failure := 'Could not verify the selected storage or open the approval window.';
  end else if Line = 'VB cancelled' then
    Failure := 'Access declined. No vault access was configured.'
  else if Line = 'VB packages' then begin
    Progress.SetText('Installing application dependencies from PyPI...', '');
    Failure := 'Dependency installation or storage verification failed. Check internet access and free space.';
  end else if Line = 'VB check' then begin
    Progress.SetText('Checking read-only MCP tools and the selected workspace...', '');
    Failure := 'Connection verification failed. Check storage and the x64 Visual C++ runtime.';
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
  Payload, Params, TempRoot, VaultRoot: String;
begin
  Result := 'PowerShell could not complete Quick Setup. Check Windows PowerShell 5.1 and script policy.';
  Failure := '';
  Progress.SetText('Downloading and verifying uv from PyPI...', '');
  Progress.Show;
  try
    Progress.Animate;
    TempRoot := DirectoryBoundary(ExpandConstant('{tmp}'));
    VaultRoot := DirectoryBoundary(Vault.Values[0]);
    if (TempRoot = '') or (VaultRoot = '') or PathStartsWith(TempRoot, VaultRoot, True) or
       PathStartsWith(VaultRoot, TempRoot, True) then begin
      Result := 'Windows temporary storage must be outside the selected vault. ' +
        'Use separate local folders without links or junctions, then restart Setup.';
      Exit;
    end;
    ExtractTemporaryFiles('{tmp}\payload\*');
    Payload := ExpandConstant('{tmp}\payload');
    Params := '-NoProfile -NonInteractive -File "' + Payload + '\scripts\windows\setup.ps1" -Wizard -VaultPath "' +
      Vault.Values[0] + '"';
    if Desktop.Checked then begin
      Params := Params + ' -Desktop';
      if Semantic.Checked then Params := Params + ' -Semantic';
    end;
    if ExecAndLogOutput(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'), Params, Payload,
        SW_SHOWNORMAL, ewWaitUntilTerminated, Code, @SetupOutput) then begin
      if (Code = 0) and FileExists(Home('') + '\client.toml') and
         (not Desktop.Checked or FileExists(Home('') + '\VaultBridge Desktop.lnk')) then
        Result := ''
      else if Failure <> '' then
        Result := Failure;
    end;
  finally
    Progress.Hide;
  end;
  if Result <> '' then
    Result := Result + #13#10#13#10 + 'If Setup created %LOCALAPPDATA%\VaultBridge, see WINDOWS.md there before retrying. Preserve any unrelated files.';
end;
