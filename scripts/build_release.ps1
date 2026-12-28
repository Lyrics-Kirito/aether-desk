<#
.SYNOPSIS
  One-click 3-tier release builder for 星屿 · Aether:
  - Tier 1: Aether-HotPatch-<ver>.zip (~100 KB, backend/*.py + frontend/*, ~0.2s update!)
  - Tier 2: Aether-Patch-<ver>.zip (~9.4 MB, Aether.exe + app_code + frontend)
  - Tier 3: Aether-Setup-<ver>.exe (~48.5 MB, full standalone Windows installer)
  Plus SHA256SUMS.txt & latest.json with deps_fingerprint + core_fingerprint.
#>
param(
    [string]$Version = "",
    [string]$Notes = "",
    [string]$GithubRepo = "Lyrics-Kirito/aether-desk",
    [switch]$FastHotPatch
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

& $PyExe -m py_compile launch.pyw backend/version.py backend/platform_compat.py backend/worktree_mgr.py backend/engineering_ops.py backend/workspace_hub.py backend/public_tunnel.py backend/remote_access.py backend/browser_proxy.py backend/updater.py backend/account_pool.py backend/wsl_agy.py backend/cli_installer.py backend/attachments.py backend/extra_engines.py backend/voice.py backend/live_realtime.py backend/paths.py backend/store.py backend/server.py backend/agy_adapter.py backend/codex_adapter.py backend/coordinator.py
if ($LASTEXITCODE -ne 0) { throw "py_compile failed" }

if ($FastHotPatch -and (Test-Path "$Root\dist\Aether\Aether.exe") -and (Test-Path "$Root\dist\Aether\_internal\app_code")) {
    Write-Host "=== FastHotPatch mode: preserving Aether.exe & core_fingerprint ===" -ForegroundColor Yellow
    if (Test-Path "$Root\dist\Aether\_internal\frontend") { Remove-Item "$Root\dist\Aether\_internal\frontend" -Recurse -Force }
    if (Test-Path "$Root\dist\Aether\_internal\app_code\backend") { Remove-Item "$Root\dist\Aether\_internal\app_code\backend" -Recurse -Force }
    Copy-Item "$Root\frontend" "$Root\dist\Aether\_internal\frontend" -Recurse -Force
    Copy-Item "$Root\backend" "$Root\dist\Aether\_internal\app_code\backend" -Recurse -Force
} else {
    if (Test-Path "$Root\dist\Aether") { Remove-Item "$Root\dist\Aether" -Recurse -Force }
    if (Test-Path "$Root\build") { Remove-Item "$Root\build" -Recurse -Force }

    & $PyiExe --clean --noconfirm "$Root\packaging\Aether.spec"
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
    if (Test-Path "$Root\build") { Remove-Item "$Root\build" -Recurse -Force }
}

# Remove any __pycache__ and any stray test runtime data/workspace inside dist\Aether so builds stay 100% clean
$appPyCache = "$Root\dist\Aether\_internal\app_code\backend\__pycache__"
if (Test-Path $appPyCache) { Remove-Item $appPyCache -Recurse -Force }
foreach ($stray in @("$Root\dist\Aether\data", "$Root\dist\Aether\workspace")) {
    if (Test-Path $stray) { Remove-Item $stray -Recurse -Force }
}

# Compute BOTH deps_fingerprint (_internal deps) AND core_fingerprint (Aether.exe + _internal deps)
$FpPy = "$env:TEMP\aether_fp_gen.py"
@"
import hashlib
from pathlib import Path
app_dir = Path(r'$Root\dist\Aether')
internal = app_dir / '_internal'
entries = []
for p in sorted(internal.rglob('*')):
    if not p.is_file():
        continue
    rel = p.relative_to(internal).as_posix()
    if rel.startswith('frontend/') or rel.startswith('app_code/') or rel in ('deps_fingerprint.txt', 'core_fingerprint.txt'):
        continue
    entries.append(f'{rel}:{p.stat().st_size}')
deps_fp = hashlib.sha256('\n'.join(entries).encode('utf-8')).hexdigest().lower()
(internal / 'deps_fingerprint.txt').write_text(deps_fp, encoding='utf-8')

h = hashlib.sha256()
h.update(deps_fp.encode('utf-8'))
with open(app_dir / 'Aether.exe', 'rb') as fh:
    for chunk in iter(lambda: fh.read(512 * 1024), b''):
        h.update(chunk)
core_fp = h.hexdigest().lower()
(internal / 'core_fingerprint.txt').write_text(core_fp, encoding='utf-8')
print(deps_fp)
print(core_fp)
"@ | Set-Content -Path $FpPy -Encoding UTF8
$fpLines = (& $PyExe $FpPy)
Remove-Item $FpPy -Force -ErrorAction SilentlyContinue
$DepsFingerprint = $fpLines[0].Trim()
$CoreFingerprint = $fpLines[1].Trim()
if ($DepsFingerprint.Length -ne 64 -or $CoreFingerprint.Length -ne 64) { throw "Fingerprint generation failed" }

# Build Tier 1 (~100 KB HotPatch) & Tier 2 (~9.4 MB Patch)
New-Item -ItemType Directory -Force -Path "$Root\release" | Out-Null
$HotPatchName = "Aether-HotPatch-$Version.zip"
$HotPatchPath = Join-Path $Root "release\$HotPatchName"
$PatchName = "Aether-Patch-$Version.zip"
$PatchPath = Join-Path $Root "release\$PatchName"

$ZipPy = "$env:TEMP\aether_zip_gen.py"
@"
import zipfile
from pathlib import Path
dist_dir = Path(r'$Root\dist\Aether')
hot_zip = Path(r'$HotPatchPath')
patch_zip = Path(r'$PatchPath')
for z in (hot_zip, patch_zip):
    if z.exists():
        z.unlink()

def add_tree(zf, sub_rel):
    base = dist_dir / sub_rel
    for p in sorted(base.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts and p.suffix.lower() != '.pyc':
            zf.write(p, p.relative_to(dist_dir).as_posix())

with zipfile.ZipFile(hot_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    add_tree(zf, '_internal/frontend')
    add_tree(zf, '_internal/app_code/backend')

with zipfile.ZipFile(patch_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    zf.write(dist_dir / 'Aether.exe', 'Aether.exe')
    zf.write(dist_dir / '_internal/deps_fingerprint.txt', '_internal/deps_fingerprint.txt')
    zf.write(dist_dir / '_internal/core_fingerprint.txt', '_internal/core_fingerprint.txt')
    add_tree(zf, '_internal/frontend')
    add_tree(zf, '_internal/app_code/backend')
"@ | Set-Content -Path $ZipPy -Encoding UTF8
& $PyExe $ZipPy
Remove-Item $ZipPy -Force -ErrorAction SilentlyContinue
if ($LASTEXITCODE -ne 0) { throw "Patch zip creation failed" }

# Compile Tier 3 full Inno Setup installer
& $IsccExe "$IssFile"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compile failed" }

$SetupName = "Aether-Setup-$Version.exe"
$SetupPath = Join-Path $Root "release\$SetupName"
if (-not (Test-Path $SetupPath)) { throw "Expected installer missing: $SetupPath" }

$SetupHash = (Get-FileHash -Path $SetupPath -Algorithm SHA256).Hash.ToLower()
$SetupSize = (Get-Item $SetupPath).Length
$PatchHash = (Get-FileHash -Path $PatchPath -Algorithm SHA256).Hash.ToLower()
$PatchSize = (Get-Item $PatchPath).Length
$HotHash = (Get-FileHash -Path $HotPatchPath -Algorithm SHA256).Hash.ToLower()
$HotSize = (Get-Item $HotPatchPath).Length

@(
    "$SetupHash  $SetupName",
    "$PatchHash  $PatchName",
    "$HotHash  $HotPatchName"
) | Set-Content -Path (Join-Path $Root "release\SHA256SUMS.txt") -Encoding UTF8

$BaseDl = if ($GithubRepo) { "https://github.com/$GithubRepo/releases/download/v$Version" } else { "" }
$LatestObj = [ordered]@{
    version           = $Version
    filename          = $SetupName
    url               = if ($BaseDl) { "$BaseDl/$SetupName" } else { $SetupName }
    sha256            = $SetupHash
    size              = $SetupSize
    patch_filename    = $PatchName
    patch_url         = if ($BaseDl) { "$BaseDl/$PatchName" } else { $PatchName }
    patch_sha256      = $PatchHash
    patch_size        = $PatchSize
    deps_fingerprint  = $DepsFingerprint
    hotpatch_filename = $HotPatchName
    hotpatch_url      = if ($BaseDl) { "$BaseDl/$HotPatchName" } else { $HotPatchName }
    hotpatch_sha256   = $HotHash
    hotpatch_size     = $HotSize
    hotpatch_min_version = "2.0.0"
    core_fingerprint  = $CoreFingerprint
    published_at      = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    notes             = if ($Notes) { $Notes } else { "星屿 · Aether v$Version 更新" }
}
$LatestObj | ConvertTo-Json -Depth 4 | Set-Content -Path (Join-Path $Root "release\latest.json") -Encoding UTF8

# Auto-prune older local release packages so only the latest version remains on disk
$KeepReleaseFiles = @($SetupName, $PatchName, $HotPatchName, "latest.json", "SHA256SUMS.txt")
$PrunedCount = 0
$PrunedBytes = [int64]0
Get-ChildItem -LiteralPath (Join-Path $Root "release") -File -Force | Where-Object {
    ($KeepReleaseFiles -notcontains $_.Name) -and ($_.Name -match '^Aether-(Setup|Patch|HotPatch)-.*\.(exe|zip)$')
} | ForEach-Object {
    $PrunedBytes += $_.Length
    $PrunedCount += 1
    Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue
}
if ($PrunedCount -gt 0) {
    Write-Host ("  Pruned old pkgs : {0} files freed ({1:N2} MB)" -f $PrunedCount, ($PrunedBytes / 1MB)) -ForegroundColor DarkGray
}

Write-Host ""
Write-Host "BUILD SUCCESSFUL:" -ForegroundColor Green
Write-Host "  Tier 1 HotPatch : $HotPatchPath ($([math]::Round($HotSize/1KB, 1)) KB)"
Write-Host "  Tier 2 AppPatch : $PatchPath ($([math]::Round($PatchSize/1MB, 2)) MB)"
Write-Host "  Tier 3 FullExe  : $SetupPath ($([math]::Round($SetupSize/1MB, 2)) MB)"
Write-Host "  Core FP         : $CoreFingerprint"
Write-Host "  Deps FP         : $DepsFingerprint"
