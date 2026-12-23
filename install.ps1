# Xvn installer (Windows PowerShell) — no admin, no pip, no PYTHONPATH.
# Installs xvn.pyz + xvn.cmd launcher into %LOCALAPPDATA%\Xvn.
# Uses a local xvn.pyz next to this script (bundle) if present, otherwise
# downloads the GitHub release. Pin with $env:XVN_VERSION = "v2.1.0".
# Requires Python 3.9+ (python or py launcher) on PATH.
$ErrorActionPreference = "Stop"
$Repo = "xanforge/xvn-lang"
$InstallDir = if ($env:XVN_INSTALL_DIR) { $env:XVN_INSTALL_DIR } else { Join-Path $env:LOCALAPPDATA "Xvn" }
$Python = if (Get-Command python -ErrorAction SilentlyContinue) { "python" }
          elseif (Get-Command py -ErrorAction SilentlyContinue) { "py" }
          else { throw "xvn: Python 3.9+ not found on PATH" }
& $Python -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)"
if ($LASTEXITCODE -ne 0) { throw "xvn: Python 3.9+ required" }

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
$Local = Join-Path $PSScriptRoot "xvn.pyz"
if (Test-Path $Local) {
  Copy-Item $Local (Join-Path $InstallDir "xvn.pyz") -Force
  Write-Host "xvn: installed bundled xvn.pyz"
} else {
  $Version = if ($env:XVN_VERSION) { $env:XVN_VERSION } else { "latest" }
  $Url = if ($Version -eq "latest") {
    "https://github.com/$Repo/releases/latest/download/xvn.pyz"
  } else {
    "https://github.com/$Repo/releases/download/$Version/xvn.pyz"
  }
  Write-Host "xvn: downloading $Url"
  Invoke-WebRequest -Uri $Url -OutFile (Join-Path $InstallDir "xvn.pyz")
}
@"
@echo off
$Python "$InstallDir\xvn.pyz" %*
"@ | Set-Content -Encoding ASCII (Join-Path $InstallDir "xvn.cmd")
& (Join-Path $InstallDir "xvn.cmd") --version
if ($env:PATH -notlike "*$InstallDir*") {
  Write-Host "xvn: add $InstallDir to your PATH, then: xvn doctor"
} else {
  Write-Host "xvn: ready - try: xvn doctor"
}
