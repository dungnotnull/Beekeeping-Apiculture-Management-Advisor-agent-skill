# local_setup.ps1 — Windows local setup & validation
# Verifies Python, optionally creates a venv, and runs all validators/test suite.

param(
    [switch]$SkipVenv
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Write-Host "Beekeeping Advisor - local setup" -ForegroundColor Cyan
Write-Host "Project root: $root"

# 1. Python check
try {
    $pyVer = python --version 2>&1
    Write-Host "[OK] Python: $pyVer"
} catch {
    Write-Error "Python not found on PATH. Install Python 3.9+ and retry."
    exit 1
}

# 2. Optional venv
if (-not $SkipVenv) {
    $venv = Join-Path $root ".venv"
    if (-not (Test-Path $venv)) {
        Write-Host "Creating virtual environment at .venv ..."
        python -m venv $venv
        if ($IsWindows -or $env:OS -eq "Windows_NT") {
            & (Join-Path $venv "Scripts\Activate.ps1")
        } else {
            & (Join-Path $venv "bin\Activate.ps1")
        }
    } else {
        Write-Host "[OK] venv already exists at .venv"
    }
}

# 3. Validators
Push-Location $root
try {
    python scripts\validate_config.py
    if ($LASTEXITCODE -ne 0) { throw "validate_config failed" }
    python scripts\validate_skill.py
    if ($LASTEXITCODE -ne 0) { throw "validate_skill failed" }
    python scripts\validate_schemas.py
    if ($LASTEXITCODE -ne 0) { throw "validate_schemas failed" }
    python scripts\seed_knowledge_base.py
    if ($LASTEXITCODE -ne 0) { throw "seed_knowledge_base failed" }
    python scripts\run_test_prompts.py
    if ($LASTEXITCODE -ne 0) { throw "run_test_prompts failed" }
    Write-Host "[OK] All checks passed." -ForegroundColor Green
} finally {
    Pop-Location
}
