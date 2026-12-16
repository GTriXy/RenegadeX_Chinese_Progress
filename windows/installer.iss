#define Name "Renegade X 1.2.1109 简体中文汉化"
#define Version "1.2.1109.20261216.1"
[Setup]
AppId=GTriXy.RenegadeX.SimplifiedChinese
AppName={#Name}
AppVersion={#Version}
AppPublisher=GTriXy
AppPublisherURL=https://github.com/GTriXy/RenegadeX_Chinese_Progress
DefaultDirName={autopf}\Renegade X
UsePreviousAppDir=no
AppendDefaultDirName=no
Uninstallable=no
CreateAppDir=yes
LicenseFile=LICENSE
InfoAfterFile=README.txt
DisableDirPage=no
DisableProgramGroupPage=yes
DisableWelcomePage=no
DirExistsWarning=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputDir=output
OutputBaseFilename=RenegadeX-Chinese-1.2.1109-Setup-x64
Compression=lzma2/normal
SolidCompression=no
WizardStyle=modern
SetupLogging=yes

[Languages]
Name: "zh"; MessagesFile: "ChineseSimplified.isl"

[Files]
Source: "install.py"; DestDir: "{tmp}"; Flags: dontcopy
Source: "runner.py"; DestDir: "{tmp}"; Flags: dontcopy
Source: "runtime\*"; DestDir: "{tmp}\runtime"; Flags: dontcopy
Source: "bundle.zip"; DestDir: "{tmp}"; Flags: dontcopy

[Code]
var
  ModePage: TInputOptionWizardPage;
  Extracted: Boolean;

procedure InitializeWizard;
begin
  ModePage := CreateInputOptionPage(wpWelcome, '选择操作', '安装简体中文汉化，或恢复原版',
    '请先退出游戏，并在下一步选择 Renegade X 游戏目录。', True, False);
  ModePage.Add('安装或升级汉化');
  ModePage.Add('恢复安装前的文件');
  ModePage.SelectedValueIndex := 0;
  if ExpandConstant('{param:RESTORE|0}') = '1' then
    ModePage.SelectedValueIndex := 1;
end;

function ValidateGame: String;
begin
  Result := '';
  Log('Selected game directory: ' + WizardDirValue);
  if not FileExists(AddBackslash(WizardDirValue) + 'Binaries\Win64\UDK.exe') then
    Result := '这个目录里没有找到 Binaries\Win64\UDK.exe。请选择游戏根目录。'
  else if not DirExists(AddBackslash(WizardDirValue) + 'UDKGame') then
    Result := '这个目录里没有找到 UDKGame。请选择游戏根目录。';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Failure: String;
begin
  Result := True;
  if CurPageID = wpSelectDir then begin
    Failure := ValidateGame;
    Result := Failure = '';
    if not Result then MsgBox(Failure, mbError, MB_OK);
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Mode, LogPath, Detail: String;
  RawDetail: AnsiString;
  ExitCode: Integer;
begin
  Result := ValidateGame;
  if Result <> '' then Exit;
  Mode := 'install';
  if ModePage.SelectedValueIndex = 1 then Mode := 'restore';
  try
    if not Extracted then begin
      ExtractTemporaryFile('install.py');
      ExtractTemporaryFile('runner.py');
      ExtractTemporaryFiles('{tmp}\runtime\*');
      Extracted := True;
    end;
    if (Mode = 'install') and not FileExists(ExpandConstant('{tmp}\bundle.zip')) then
      ExtractTemporaryFile('bundle.zip');
    LogPath := ExpandConstant('{tmp}\result.txt');
    DeleteFile(LogPath);
    WizardForm.PreparingLabel.Caption := '正在处理游戏文件，可能需要几分钟，请稍候。';
    if not Exec(ExpandConstant('{tmp}\runtime\python.exe'),
      '"' + ExpandConstant('{tmp}\runner.py') + '" ' + Mode + ' "' +
      RemoveBackslashUnlessRoot(WizardDirValue) + '" "' + LogPath + '"',
      ExpandConstant('{tmp}'), SW_HIDE, ewWaitUntilTerminated, ExitCode) then begin
      Result := '无法启动内置安装程序。';
      Exit;
    end;
    if LoadStringFromFile(LogPath, RawDetail) then begin
      Detail := Trim(UTF8Decode(RawDetail));
      Log(Detail);
    end else Detail := '';
    if ExitCode <> 0 then begin
      Result := '操作未完成（错误码 ' + IntToStr(ExitCode) + '）。';
      if Detail <> '' then Result := Result + #13#10#13#10 + Detail;
    end;
  except
    Result := GetExceptionMessage;
  end;
end;
