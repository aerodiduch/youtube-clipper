# Registers the native messaging host on Windows for Brave, Chrome, Chromium, Edge and Vivaldi.
# Run: powershell -ExecutionPolicy Bypass -File host\install.ps1
$ErrorActionPreference = 'Stop'
$HostName = 'com.ytclipper.host'
$ExtId = 'cnkbfgkmgeiahmfncmnpkcpnpgbohdbh'   # fixed by "key" in extension/manifest.json
$Dir = $PSScriptRoot

# The browser runs a .bat, so it needs the full path of a Python 3.
$Python = $null
foreach ($try in @(@('py', '-3'), @('python'), @('python3'))) {
    if (-not (Get-Command $try[0] -ErrorAction SilentlyContinue)) { continue }
    $pyArgs = @($try | Select-Object -Skip 1) + @('-c', 'import sys; print(sys.executable)')
    $out = & $try[0] @pyArgs 2>$null
    if ($LASTEXITCODE -eq 0 -and $out -and (Test-Path $out)) { $Python = $out.Trim(); break }
}
if (-not $Python) { throw 'Python 3 not found. Install it with: winget install Python.Python.3.12' }

$Bat = Join-Path $Dir 'clipper_host.bat'
Set-Content -Path $Bat -Encoding ASCII -Value "@echo off`r`n`"$Python`" `"%~dp0clipper_host.py`" %*"

$Manifest = Join-Path $Dir "$HostName.json"
@{
    name            = $HostName
    description     = 'YouTube Clipper helper (yt-dlp + ffmpeg)'
    path            = $Bat
    type            = 'stdio'
    allowed_origins = @("chrome-extension://$ExtId/")
} | ConvertTo-Json | ForEach-Object {
    # UTF-8 without a byte-order mark: the browser does not accept one.
    [IO.File]::WriteAllText($Manifest, $_, (New-Object Text.UTF8Encoding $false))
}

foreach ($browser in @('Google\Chrome', 'Chromium', 'BraveSoftware\Brave-Browser', 'Microsoft\Edge', 'Vivaldi')) {
    $key = "HKCU:\Software\$browser\NativeMessagingHosts\$HostName"
    New-Item -Path $key -Force | Out-Null
    Set-Item -Path $key -Value $Manifest
    Write-Host "OK: $key"
}
Write-Host "Python: $Python"
