<#
.SYNOPSIS
    Build check-if-email-exists CLI from source on Windows.
.DESCRIPTION
    Idempotent: safe to run multiple times; skips if binary already exists.
    Requires Rust toolchain (rustup) to be installed.
#>

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Binary = Join-Path $ScriptDir "check_if_email_exists.exe"
$BuildDir = Join-Path $Env:USERPROFILE ".openclaw\check-if-email-exists-build"
$RepoUrl = "https://github.com/reacherhq/check-if-email-exists.git"

function Info    { param($m) Write-Host "[INFO]  $m" -ForegroundColor Cyan }
function Ok      { param($m) Write-Host "[OK]    $m" -ForegroundColor Green }
function Warn    { param($m) Write-Host "[WARN]  $m" -ForegroundColor Yellow }
function ErrorF  { param($m) Write-Host "[ERROR] $m" -ForegroundColor Red }

# Check if already installed
if (Test-Path $Binary) {
    $ver = & $Binary --version 2>$null
    if ($LASTEXITCODE -eq 0) {
        Ok "Already installed: $Binary"
        Ok "Version: $ver"
        Write-Host ""
        Write-Host "To reinstall, remove the binary first:"
        Write-Host "  Remove-Item '$Binary'"
        exit 0
    }
}

# Check Rust toolchain
try {
    $rustVer = & rustc --version 2>$null
    if ($LASTEXITCODE -ne 0) { throw "not found" }
    Ok "Rust found: $rustVer"
} catch {
    ErrorF "Rust toolchain not found. Install it from https://rustup.rs/"
    Write-Host ""
    Write-Host "In PowerShell:"
    Write-Host "  winget install Rustlang.Rustup"
    Write-Host "  # Then restart your terminal"
    exit 1
}

try {
    $cargoVer = & cargo --version 2>$null
    if ($LASTEXITCODE -ne 0) { throw "not found" }
    Ok "Cargo found: $cargoVer"
} catch {
    ErrorF "cargo not found. Check your Rust installation."
    exit 1
}

# Clone / update source
Info "Preparing source code..."

if (Test-Path (Join-Path $BuildDir ".git")) {
    Info "Source already cloned, pulling latest..."
    Set-Location $BuildDir
    git pull --ff-only 2>$null
    if ($LASTEXITCODE -ne 0) {
        git checkout -- . 2>$null
        git pull --ff-only 2>$null
    }
} else {
    Info "Cloning repository..."
    if (Test-Path $BuildDir) { Remove-Item -Recurse -Force $BuildDir }
    git clone --depth 1 $RepoUrl $BuildDir
    Set-Location $BuildDir
}

# Build
Info "Building check-if-email-exists-cli in release mode..."
Info "This may take a few minutes on first build..."
Write-Host ""

$buildOut = & cargo build --release -p check-if-email-exists-cli 2>&1
$buildOut | Select-Object -Last 20 | ForEach-Object { Write-Host $_ }

$BuiltBinary = Join-Path $BuildDir "target\release\check_if_email_exists.exe"

if (-not (Test-Path $BuiltBinary)) {
    ErrorF "Build completed but binary not found at $BuiltBinary"
    exit 1
}

# Install
Info "Installing binary to $Binary..."
Copy-Item $BuiltBinary $Binary -Force

$ver = & $Binary --version 2>$null

Write-Host ""
Ok "Installation complete!"
Ok "Binary: $Binary"
Ok "Version: $ver"
Write-Host ""
Write-Host "Usage:"
Write-Host "  uv run python $ScriptDir\verify.py user@example.com"
