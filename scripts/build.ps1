<#
.SYNOPSIS
    Build Voice Typer into a standalone Windows executable.

.DESCRIPTION
    Wraps PyInstaller to produce a distributable folder under dist/voice-typer/.
    Supports CPU-only and GPU (CUDA) build variants.

.PARAMETER Gpu
    Include NVIDIA CUDA libraries for GPU acceleration.

.PARAMETER Clean
    Remove previous build artifacts before building.

.EXAMPLE
    .\scripts\build.ps1              # CPU-only build
    .\scripts\build.ps1 -Gpu         # GPU build (includes CUDA libs)
    .\scripts\build.ps1 -Clean       # Clean build
#>
param(
    [switch]$Gpu,
    [switch]$Clean
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot

Push-Location $ProjectRoot
try {
    # ── Pre-flight checks ───────────────────────────────────────
    Write-Host "=== Voice Typer Build ===" -ForegroundColor Cyan

    $uvRun = "uv"
    if (-not (Get-Command $uvRun -ErrorAction SilentlyContinue)) {
        Write-Error "uv is not installed. See https://docs.astral.sh/uv/"
        exit 1
    }

    # ── Clean previous artifacts ────────────────────────────────
    if ($Clean) {
        Write-Host "[Clean] Removing build/ and dist/ ..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue "build", "dist"
    }

    # ── Set GPU flag ────────────────────────────────────────────
    if ($Gpu) {
        $env:VOICE_TYPER_GPU = "1"
        Write-Host "[Mode] GPU (CUDA) build" -ForegroundColor Green
    } else {
        $env:VOICE_TYPER_GPU = "0"
        Write-Host "[Mode] CPU-only build" -ForegroundColor Green
    }

    # ── Run PyInstaller ─────────────────────────────────────────
    Write-Host "[Build] Running PyInstaller ..." -ForegroundColor Cyan
    & $uvRun run pyinstaller voice_typer.spec --noconfirm

    if ($LASTEXITCODE -ne 0) {
        Write-Error "PyInstaller failed with exit code $LASTEXITCODE"
        exit $LASTEXITCODE
    }

    # ── Summary ─────────────────────────────────────────────────
    $distPath = Join-Path $ProjectRoot "dist" "voice-typer"
    if (Test-Path $distPath) {
        $size = (Get-ChildItem -Recurse $distPath | Measure-Object -Property Length -Sum).Sum
        $sizeMB = [math]::Round($size / 1MB, 1)
        Write-Host ""
        Write-Host "=== Build Complete ===" -ForegroundColor Green
        Write-Host "  Output : $distPath" -ForegroundColor White
        Write-Host "  Size   : $sizeMB MB" -ForegroundColor White
        Write-Host "  GPU    : $(if ($Gpu) { 'Yes' } else { 'No' })" -ForegroundColor White
        Write-Host ""
        Write-Host "Run with: .\dist\voice-typer\voice-typer.exe" -ForegroundColor Yellow
    } else {
        Write-Error "Build output not found at $distPath"
        exit 1
    }
} finally {
    # ── Cleanup environment ─────────────────────────────────────
    Remove-Item Env:\VOICE_TYPER_GPU -ErrorAction SilentlyContinue
    Pop-Location
}
