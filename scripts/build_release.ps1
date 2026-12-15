<#
.SYNOPSIS
  One-click release builder for 星屿 · Aether.
  Rebuilds Aether.exe + Inno Setup installer + SHA256SUMS.txt + latest.json.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\build_release.ps1 -Version 1.0.3 -Notes "优化语音响应速度"
#>
param(
    [string]$Version = "",
    [string]$Notes = "",
    [string]$GithubRepo = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$VerPy = Join-Path $Root "backend\version.py"
$IssFile = Join-Path $Root "packaging\AetherSetup.iss"
$PyExe = Join-Path $Root ".venv\Scripts\python.exe"
$PyiExe = Join-Path $Root ".venv\Scripts\pyinstaller.exe"
$IsccExe = Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"

if (-not $Version) {
    $m = [regex]::Match((Get-Content $VerPy -Raw -Encoding UTF8), 'APP_VERSION\s*=\s*"([^"]+)"')
    if (-not $m.Success) { throw "Cannot detect APP_VERSION in backend/version.py" }
    $Version = $m.Groups[1].Value
} else {
    $vText = Get-Content $VerPy -Raw -Encoding UTF8
    $vText = [regex]::Replace($vText, 'APP_VERSION\s*=\s*"[^"]+"', "APP_VERSION = `"$Version`"")
    if ($GithubRepo) {
        $vText = [regex]::Replace($vText, 'DEFAULT_UPDATE_SOURCE\s*=\s*"[^"]*"', "DEFAULT_UPDATE_SOURCE = `"$GithubRepo`"")
    }
    Set-Content -Path $VerPy -Value $vText -Encoding UTF8

    $iText = Get-Content $IssFile -Raw -Encoding UTF8
    $iText = [regex]::Replace($iText, '#define MyAppVersion "[^"]+"', "#define MyAppVersion `"$Version`"")
    Set-Content -Path $IssFile -Value $iText -Encoding UTF8
}

Write-Host "=== Building 星屿 · Aether v$Version ===" -ForegroundColor Cyan
Set-Location $Root

& $PyExe -m py_compile launch.pyw backend/version.py backend/updater.py backend/paths.py backend/store.py backend/server.py backend/agy_adapter.py
if ($LASTEXITCODE -ne 0) { throw "py_compile failed" }

if (Test-Path "$Root\dist\Aether") { Remove-Item "$Root\dist\Aether" -Recurse -Force }
if (Test-Path "$Root\build") { Remove-Item "$Root\build" -Recurse -Force }

& $PyiExe --clean --noconfirm "$Root\packaging\Aether.spec"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
if (Test-Path "$Root\build") { Remove-Item "$Root\build" -Recurse -Force }

& $IsccExe "$IssFile"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compile failed" }

$SetupName = "星屿-Aether-Setup-$Version.exe"
$SetupPath = Join-Path $Root "release\$SetupName"
if (-not (Test-Path $SetupPath)) { throw "Expected installer missing: $SetupPath" }

$Hash = (Get-FileHash -Path $SetupPath -Algorithm SHA256).Hash.ToLower()
$Size = (Get-Item $SetupPath).Length

Set-Content -Path (Join-Path $Root "release\SHA256SUMS.txt") -Value "$Hash  $SetupName" -Encoding UTF8

$DownloadUrl = if ($GithubRepo) {
    "https://github.com/$GithubRepo/releases/download/v$Version/$SetupName"
} else {
    $SetupName
}

$LatestObj = [ordered]@{
    version      = $Version
    filename     = $SetupName
    url          = $DownloadUrl
    sha256       = $Hash
    size         = $Size
    published_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    notes        = if ($Notes) { $Notes } else { "星屿 · Aether v$Version 更新" }
}
$LatestObj | ConvertTo-Json -Depth 4 | Set-Content -Path (Join-Path $Root "release\latest.json") -Encoding UTF8

Write-Host ""
Write-Host "BUILD SUCCESSFUL:" -ForegroundColor Green
Write-Host "  Installer : $SetupPath ($([math]::Round($Size/1MB, 2)) MB)"
Write-Host "  SHA-256   : $Hash"
Write-Host "  Manifest  : $(Join-Path $Root 'release\latest.json')"
Write-Host "  Checksums : $(Join-Path $Root 'release\SHA256SUMS.txt')"
