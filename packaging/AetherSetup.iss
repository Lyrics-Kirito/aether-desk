; Inno Setup 6 Script for 星屿 · Aether
; Features:
; - Single-installation enforcement across the entire PC (detects prior install via AppId,
;   supports seamless in-place upgrades OR automatic data migration + full removal of prior path)
; - Self-contained `<InstallDir>\data` and `<InstallDir>\workspace` folders created inside install dir
; - Full Chinese install & uninstall wizard (Windows Apps & Features + Start Menu uninstall entry)

#define MyAppName "星屿 · Aether"
#define MyAppVersion "2.14.1"
#define MyAppPublisher "Aether StarIsle"
#define MyAppExeName "Aether.exe"
#define MyAppGuid "{8E92D6F4-A7B1-4C5E-9A2B-1F4D8C7E2026}"

[Setup]
AppId={{8E92D6F4-A7B1-4C5E-9A2B-1F4D8C7E2026}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Aether
DefaultGroupName={#MyAppName}
UsePreviousAppDir=yes
DisableDirPage=no
AppendDefaultDirName=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
SetupMutex=AetherStarIsleSetupMutex_8E92D6F4
OutputDir=..\release
OutputBaseFilename=Aether-Setup-{#MyAppVersion}
SetupIconFile=..\frontend\aether.ico
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
CloseApplicationsFilter=*.exe
RestartApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "zh"; MessagesFile: "compiler:Default.isl"

[Messages]
zh.SetupWindowTitle=安装 — %1
zh.WelcomeLabel1=欢迎安装 [name]
zh.WelcomeLabel2=安装程序将在您的电脑上安装 [name/ver]（多智能体同席协作与实时语音桌面端）。%n%n本安装包实行全机唯一安装机制：支持原路径无损升级，若更换磁盘或目录将自动迁移数据并清除旧路径残留。%n%n点击「下一步」继续。
zh.ButtonNext=下一步 >
zh.ButtonBack=< 上一步
zh.ButtonInstall=立即安装
zh.ButtonCancel=取消
zh.ButtonFinish=完成
zh.ButtonBrowse=浏览...
zh.WizardSelectDir=选择安装位置
zh.SelectDirDesc=您希望将 [name] 安装在哪个文件夹中？
zh.SelectDirLabel3=安装程序将把 [name] 安装到以下文件夹（将在其下自动建立 data 与 workspace 独立目录）：
zh.SelectDirBrowseLabel=点击「下一步」继续，或点击「浏览...」选择其他磁盘或文件夹。
zh.WizardSelectTasks=选择附加任务
zh.SelectTasksDesc=勾选安装时同时创建的快捷方式。
zh.SelectTasksLabel2=选择安装 [name] 时要执行的附加任务：
zh.WizardReady=准备安装
zh.ReadyLabel1=安装程序已准备就绪，点击「立即安装」即可开始安装 [name]。
zh.WizardInstalling=正在安装
zh.InstallingLabel=正在安装 [name]，请稍候片刻…
zh.FinishedHeadingLabel=[name] 安装完成
zh.FinishedLabelNoIcons=[name] 已成功安装到您的电脑。
zh.FinishedLabel=[name] 已成功安装到您的电脑，可通过桌面或开始菜单快捷方式随时启动。
zh.ClickFinish=点击「完成」退出安装向导。
zh.UninstallAppTitle=卸载 %1
zh.UninstallAppFullTitle=卸载 %1
zh.ConfirmUninstall=确定要从您的电脑上彻底卸载 %1 及其所有组件吗？
zh.UninstallStatusLabel=正在从您的电脑中移除 %1，请稍候…
zh.UninstalledAll=%1 已成功从您的电脑中移除。
zh.UninstalledMost=%1 卸载已完成。%n%n部分用户数据或文件夹已被保留，您可按需手动清理。

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式（星屿 · Aether）"; GroupDescription: "快捷方式："; Flags: checkedonce
Name: "startmenuicon"; Description: "创建开始菜单快捷方式（含卸载入口）"; GroupDescription: "快捷方式："; Flags: checkedonce

[Dirs]
Name: "{app}\data"; Permissions: users-modify
Name: "{app}\workspace"; Permissions: users-modify

[Files]
Source: "..\dist\Aether\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: startmenuicon
Name: "{autoprograms}\{#MyAppName}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"; Tasks: startmenuicon
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: files; Name: "{app}\*.log"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "安装完成后立即启动 {#MyAppName}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#MyAppExeName}"; Flags: nowait; Check: ShouldRelaunchAfterAutoUpdate

[Code]
const
  UninstallSubKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#MyAppGuid}_is1';

var
  ConfirmedRelocate: Boolean;
  ConfirmedOldDir: String;
  ConfirmedOldUninst: String;

function ShouldRelaunchAfterAutoUpdate(): Boolean;
begin
  Result := (ExpandConstant('{param:AETHER_AUTOUPDATE|0}') = '1');
end;

function NormalizeDir(const S: String): String;
begin
  Result := Trim(S);
  if Result <> '' then
    Result := RemoveBackslashUnlessRoot(Result);
end;

function IsSubPath(const ParentDir, ChildDir: String): Boolean;
var
  P, C: String;
begin
  P := Lowercase(AddBackslash(NormalizeDir(ParentDir)));
  C := Lowercase(AddBackslash(NormalizeDir(ChildDir)));
  Result := (P <> '') and (C <> '') and (Pos(P, C) = 1);
end;

function GetPreviousInstallInfo(var OldDir, OldUninstaller: String): Boolean;
var
  RootKey: Integer;
  Found: Boolean;
  RawLoc, RawUninst: String;
begin
  OldDir := '';
  OldUninstaller := '';
  Found := False;

  RootKey := HKEY_CURRENT_USER;
  if RegKeyExists(RootKey, UninstallSubKey) then
    Found := True
  else
  begin
    RootKey := HKEY_LOCAL_MACHINE;
    if RegKeyExists(RootKey, UninstallSubKey) then
      Found := True;
  end;

  if Found then
  begin
    if not RegQueryStringValue(RootKey, UninstallSubKey, 'InstallLocation', RawLoc) then
      RegQueryStringValue(RootKey, UninstallSubKey, 'Inno Setup: App Path', RawLoc);
    RegQueryStringValue(RootKey, UninstallSubKey, 'UninstallString', RawUninst);

    OldDir := NormalizeDir(RemoveQuotes(RawLoc));
    OldUninstaller := Trim(RemoveQuotes(RawUninst));

    if (OldDir = '') and (OldUninstaller <> '') then
      OldDir := NormalizeDir(ExtractFileDir(OldUninstaller));
  end;

  Result := (OldDir <> '') and (DirExists(OldDir) or ((OldUninstaller <> '') and FileExists(OldUninstaller)));
end;

procedure StopRunningAether();
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM {#MyAppExeName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(250);
end;

procedure CopyDirRecursive(const SrcDir, DstDir: String);
var
  FindRec: TFindRec;
  SrcPath, DstPath: String;
begin
  if not DirExists(SrcDir) then
    Exit;
  ForceDirectories(DstDir);
  if FindFirst(AddBackslash(SrcDir) + '*', FindRec) then
  begin
    try
      repeat
        if (FindRec.Name <> '.') and (FindRec.Name <> '..') then
        begin
          SrcPath := AddBackslash(SrcDir) + FindRec.Name;
          DstPath := AddBackslash(DstDir) + FindRec.Name;
          if (FindRec.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
            CopyDirRecursive(SrcPath, DstPath)
          else
            CopyFile(SrcPath, DstPath, False);
        end;
      until not FindNext(FindRec);
    finally
      FindClose(FindRec);
    end;
  end;
end;

procedure CleanupLegacyStartMenuShortcut();
var
  OldShortcut: String;
begin
  // Remove legacy v1.0.0 flat Start Menu shortcut if present
  OldShortcut := ExpandConstant('{autoprograms}\{#MyAppName}.lnk');
  if FileExists(OldShortcut) then
    DeleteFile(OldShortcut);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  OldDir, OldUninst, TargetDir, PromptMsg: String;
begin
  Result := True;

  if CurPageID = wpSelectDir then
  begin
    ConfirmedRelocate := False;
    ConfirmedOldDir := '';
    ConfirmedOldUninst := '';

    TargetDir := NormalizeDir(WizardDirValue);
    if GetPreviousInstallInfo(OldDir, OldUninst) then
    begin
      if CompareText(OldDir, TargetDir) <> 0 then
      begin
        if IsSubPath(OldDir, TargetDir) or IsSubPath(TargetDir, OldDir) then
        begin
          MsgBox(
            '新安装目录不能与旧安装目录（' + OldDir + '）互相嵌套。' + #13#10 +
            '请选择原路径进行覆盖升级，或选择一个独立的全新文件夹。',
            mbError, MB_OK
          );
          Result := False;
          Exit;
        end;

        PromptMsg :=
          '检测到本机已在其他位置安装「{#MyAppName}」：' + #13#10 +
          '旧位置：' + OldDir + #13#10 +
          '新位置：' + TargetDir + #13#10#13#10 +
          '为确保全机唯一安装、避免多磁盘重复残留，继续安装到新位置将会：' + #13#10 +
          '  1. 自动保留并迁移原目录下的本地数据与工作区（data / workspace）；' + #13#10 +
          '  2. 自动卸载并彻底删除旧位置中的程序文件。' + #13#10#13#10 +
          '是否确认迁移并安装到新位置？';

        if MsgBox(PromptMsg, mbConfirmation, MB_YESNO) = IDNO then
        begin
          Result := False;
          Exit;
        end;

        ConfirmedRelocate := True;
        ConfirmedOldDir := OldDir;
        ConfirmedOldUninst := OldUninst;
      end;
    end;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  OldDir, OldUninst, TargetDir: String;
  ResultCode, Retry: Integer;
begin
  Result := '';
  StopRunningAether();
  CleanupLegacyStartMenuShortcut();

  TargetDir := NormalizeDir(ExpandConstant('{app}'));

  // Re-check here so silent/unattended installs also enforce single installation
  if ConfirmedRelocate then
  begin
    OldDir := ConfirmedOldDir;
    OldUninst := ConfirmedOldUninst;
  end
  else if not GetPreviousInstallInfo(OldDir, OldUninst) then
  begin
    Exit;
  end;

  if (OldDir <> '') and (CompareText(OldDir, TargetDir) <> 0) then
  begin
    if IsSubPath(OldDir, TargetDir) or IsSubPath(TargetDir, OldDir) then
    begin
      Result := '新安装路径与旧安装路径（' + OldDir + '）存在嵌套关系，已取消安装。';
      Exit;
    end;

    // Step 1: Safely terminate WSL sandbox (if any) & migrate user data before uninstalling old copy
    Exec(ExpandConstant('{sys}\wsl.exe'), '--terminate Aether-Sandbox', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    ForceDirectories(TargetDir);
    if DirExists(AddBackslash(OldDir) + 'data') then
      CopyDirRecursive(AddBackslash(OldDir) + 'data', AddBackslash(TargetDir) + 'data');
    if DirExists(AddBackslash(OldDir) + 'workspace') then
      CopyDirRecursive(AddBackslash(OldDir) + 'workspace', AddBackslash(TargetDir) + 'workspace');

    // Step 2: Silently uninstall old installation & remove old directory
    if (OldUninst <> '') and FileExists(OldUninst) then
    begin
      Exec(
        OldUninst,
        '/VERYSILENT /NORESTART /SUPPRESSMSGBOXES /AETHER_RELOCATE=1',
        '',
        SW_HIDE,
        ewWaitUntilTerminated,
        ResultCode
      );
    end;

    // Wait briefly for Inno's self-deleting uninstaller stub to release OldDir, then wipe cleanly
    if (Length(OldDir) > 3) then
    begin
      for Retry := 1 to 6 do
      begin
        if not DirExists(OldDir) then
          Break;
        Sleep(350);
        DelTree(OldDir, True, True, True);
      end;
    end;
  end;
end;

function InitializeUninstall(): Boolean;
begin
  StopRunningAether();
  Result := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  AppDir, DataDir, WsDir, LegacyDir: String;
  RemoveData: Boolean;
  WslRc: Integer;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    CleanupLegacyStartMenuShortcut();
    AppDir := NormalizeDir(ExpandConstant('{app}'));
    DataDir := AddBackslash(AppDir) + 'data';
    WsDir := AddBackslash(AppDir) + 'workspace';
    LegacyDir := ExpandConstant('{localappdata}\Aether');

    if UninstallSilent then
    begin
      // Silent uninstall: during cross-drive relocation wipe OldDir completely; otherwise only remove if empty
      if (ExpandConstant('{param:AETHER_RELOCATE|0}') = '1') then
      begin
        if (Length(AppDir) > 3) and DirExists(AppDir) then
          DelTree(AppDir, True, True, True);
      end
      else if (Length(AppDir) > 3) and DirExists(AppDir) then
      begin
        RemoveDir(AppDir);
      end;
      Exit;
    end;

    if DirExists(DataDir) or DirExists(WsDir) then
    begin
      RemoveData :=
        MsgBox(
          '「{#MyAppName}」主程序已卸载完成。' + #13#10#13#10 +
          '是否同时删除安装目录下的本地聊天记录、引擎配置与默认工作区（data / workspace）？' + #13#10 +
          '• 点击「是」：彻底清除全部个人数据与安装目录' + #13#10 +
          '• 点击「否」：仅卸载程序，保留您的数据目录以便日后重装恢复',
          mbConfirmation,
          MB_YESNO
        ) = IDYES;

      if RemoveData then
      begin
        Exec(ExpandConstant('{sys}\wsl.exe'), '--unregister Aether-Sandbox', '', SW_HIDE, ewWaitUntilTerminated, WslRc);
        if DirExists(DataDir) then
          DelTree(DataDir, True, True, True);
        if DirExists(WsDir) then
          DelTree(WsDir, True, True, True);
        if (Length(AppDir) > 3) and DirExists(AppDir) then
          DelTree(AppDir, True, True, True);
        if (CompareText(NormalizeDir(LegacyDir), AppDir) <> 0) and DirExists(LegacyDir) then
          DelTree(LegacyDir, True, True, True);
      end;
    end
    else
    begin
      if (Length(AppDir) > 3) and DirExists(AppDir) then
        RemoveDir(AppDir);
    end;
  end;
end;




































































