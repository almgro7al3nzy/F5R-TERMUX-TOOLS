$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Url = "http://127.0.0.1:8765"
$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$Healthy = $false
try {
    $response = Invoke-WebRequest -UseBasicParsing -Uri "$Url/api/status" -TimeoutSec 2
    $Healthy = ($response.StatusCode -eq 200)
} catch { $Healthy = $false }

if (-not $Healthy) {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        Start-Process -FilePath $launcher.Source -ArgumentList @("-3", "main.py") -WorkingDirectory $Root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir "desktop.stdout.log") -RedirectStandardError (Join-Path $LogDir "desktop.stderr.log")
    } else {
        $python = Get-Command python -ErrorAction Stop
        Start-Process -FilePath $python.Source -ArgumentList @("main.py") -WorkingDirectory $Root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $LogDir "desktop.stdout.log") -RedirectStandardError (Join-Path $LogDir "desktop.stderr.log")
    }
    $deadline = (Get-Date).AddSeconds(25)
    do {
        Start-Sleep -Milliseconds 500
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri "$Url/api/status" -TimeoutSec 2
            $Healthy = ($response.StatusCode -eq 200)
        } catch { $Healthy = $false }
    } while (-not $Healthy -and (Get-Date) -lt $deadline)
}
if (-not $Healthy) { throw "F5R did not become ready. Review logs\error.log and logs\desktop.stderr.log." }

$browserCandidates = @(
    "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
)
$browser = $browserCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($browser) {
    $profile = Join-Path $env:LOCALAPPDATA "F5R-Desktop-Browser"
    New-Item -ItemType Directory -Force -Path $profile | Out-Null
    Start-Process -FilePath $browser -ArgumentList @("--user-data-dir=$profile", "--app=$Url", "--start-maximized", "--no-first-run")
} else {
    Start-Process $Url
}
