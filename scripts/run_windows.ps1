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
    throw "Python 3.10+ was not found. Run scripts\install_windows.ps1 after installing Python."
}

& $Python @PythonPrefix -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 'Python 3.10+ required')"
if ($LASTEXITCODE -ne 0) { throw "Python version check failed." }

& $Python @PythonPrefix main.py @args
if ($LASTEXITCODE -ne 0) {
    throw "F5R exited with code $LASTEXITCODE. Check logs\error.log for details."
}
