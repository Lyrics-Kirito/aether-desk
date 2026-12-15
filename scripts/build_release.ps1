<#
.SYNOPSIS
  One-click release builder for 星屿 · Aether.
  Rebuilds Aether.exe + deps_fingerprint + Inno Setup full installer + ~4MB hot-patch zip + SHA256SUMS.txt + latest.json.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\build_release.ps1 -Version 1.0.5 -GithubRepo "Lyrics-Kirito/aether-desk" -Notes "更新说明"
#>
param(
    [string]$Version = "",
    [string]$Notes = "",
    [string]$GithubRepo = "Lyrics-Kirito/aether-desk"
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

# Compute stable dependency fingerprint of `_internal` excluding `frontend/`
$FpScript = @"
import hashlib
from pathlib import Path
internal = Path(r'$Root\dist\Aether\_internal')
entries = []
for p in sorted(internal.rglob('*')):
    if not p.is_file():
        continue
    rel = p.relative_to(internal).as_posix()
    if rel.startswith('frontend/') or rel == 'deps_fingerprint.txt':
        continue
    entries.append(f'{rel}:{p.stat().st_size}')
fp = hashlib.sha256('\n'.join(entries).encode('utf-8')).hexdigest().lower()
(internal / 'deps_fingerprint.txt').write_text(fp, encoding='utf-8')
print(fp)
"@
$DepsFingerprint = (& $PyExe -c $FpScript).Trim()
if (-not $DepsFingerprint -or $DepsFingerprint.Length -ne 64) { throw "Failed to compute deps_fingerprint" }

# Build lightweight ~4MB Hot-Patch ZIP (Aether.exe + _internal/frontend + deps_fingerprint)
New-Item -ItemType Directory -Force -Path "$Root\release" | Out-Null
$PatchName = "Aether-Patch-$Version.zip"
$PatchPath = Join-Path $Root "release\$PatchName"
$PatchScript = @"
import zipfile
from pathlib import Path
dist_dir = Path(r'$Root\dist\Aether')
out_zip = Path(r'$PatchPath')
if out_zip.exists():
    out_zip.unlink()
with zipfile.ZipFile(out_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    zf.write(dist_dir / 'Aether.exe', 'Aether.exe')
    zf.write(dist_dir / '_internal' / 'deps_fingerprint.txt', '_internal/deps_fingerprint.txt')
    fe_dir = dist_dir / '_internal' / 'frontend'
    for p in sorted(fe_dir.rglob('*')):
        if p.is_file():
            rel = p.relative_to(dist_dir).as_posix()
            zf.write(p, rel)
"@
& $PyExe -c $PatchScript
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $PatchPath)) { throw "Hot-patch zip creation failed" }

# Compile full Inno Setup installer
& $IsccExe "$IssFile"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compile failed" }

$SetupName = "Aether-Setup-$Version.exe"
$SetupPath = Join-Path $Root "release\$SetupName"
if (-not (Test-Path $SetupPath)) { throw "Expected installer missing: $SetupPath" }

$SetupHash = (Get-FileHash -Path $SetupPath -Algorithm SHA256).Hash.ToLower()
$SetupSize = (Get-Item $SetupPath).Length
$PatchHash = (Get-FileHash -Path $PatchPath -Algorithm SHA256).Hash.ToLower()
$PatchSize = (Get-Item $PatchPath).Length

@(
    "$SetupHash  $SetupName",
    "$PatchHash  $PatchName"
) | Set-Content -Path (Join-Path $Root "release\SHA256SUMS.txt") -Encoding UTF8

$BaseDl = if ($GithubRepo) { "https://github.com/$GithubRepo/releases/download/v$Version" } else { "" }
$LatestObj = [ordered]@{
    version          = $Version
    filename         = $SetupName
    url              = if ($BaseDl) { "$BaseDl/$SetupName" } else { $SetupName }
    sha256           = $SetupHash
    size             = $SetupSize
    patch_filename   = $PatchName
    patch_url        = if ($BaseDl) { "$BaseDl/$PatchName" } else { $PatchName }
    patch_sha256     = $PatchHash
    patch_size       = $PatchSize
    deps_fingerprint = $DepsFingerprint
    published_at     = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    notes            = if ($Notes) { $Notes } else { "星屿 · Aether v$Version 更新" }
}
$LatestObj | ConvertTo-Json -Depth 4 | Set-Content -Path (Join-Path $Root "release\latest.json") -Encoding UTF8

Write-Host ""
Write-Host "BUILD SUCCESSFUL:" -ForegroundColor Green
Write-Host "  Full Setup : $SetupPath ($([math]::Round($SetupSize/1MB, 2)) MB)"
Write-Host "  Hot Patch  : $PatchPath ($([math]::Round($PatchSize/1MB, 2)) MB)"
Write-Host "  Deps FP    : $DepsFingerprint"
Write-Host "  Manifest   : $(Join-Path $Root 'release\latest.json')"
