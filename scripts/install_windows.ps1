$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (Get-Command py -ErrorAction SilentlyContinue) {
    $Python = "py"
    $PythonPrefix = @("-3")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $Python = "python"
    $PythonPrefix = @()
} else {
    throw "Python 3.10+ was not found. Install Python from https://www.python.org/downloads/windows/ and enable Add Python to PATH."
}

& $Python @PythonPrefix -c "import sys; print('Python', sys.version.split()[0]); raise SystemExit(0 if sys.version_info >= (3,10) else 'Python 3.10+ required')"
if ($LASTEXITCODE -ne 0) { throw "Python version check failed." }

New-Item -ItemType Directory -Force -Path "data","logs","backups","workspace","renders","cache","exports" | Out-Null
& $Python @PythonPrefix -m compileall -q app main.py
if ($LASTEXITCODE -ne 0) { throw "Python compilation failed." }

& $Python @PythonPrefix -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Unit tests failed. Review the output above and logs/error.log if created." }

Write-Host ""
Write-Host "F5R Windows setup checks completed." -ForegroundColor Green
Write-Host "Start with: powershell -ExecutionPolicy Bypass -File .\scripts\run_windows.ps1"
