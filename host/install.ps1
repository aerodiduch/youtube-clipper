# Registers the native messaging host on Windows for Brave, Chrome, Chromium, Edge and Vivaldi.
# Run: powershell -ExecutionPolicy Bypass -File host\install.ps1
#
# Nothing that already exists is replaced silently. A manifest in this folder that differs is
# copied to com.ytclipper.host.json.bak-<date> first, and a browser key that points somewhere
# else is listed in com.ytclipper.host.registry.bak-<date>.txt (key=previous value) with a warning.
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
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
# UTF-8 without a byte-order mark: the browser does not accept one.
$Utf8 = New-Object Text.UTF8Encoding $false
$ManifestJson = @{
    name            = $HostName
    description     = 'YouTube Clipper helper (yt-dlp + ffmpeg)'
    path            = $Bat
    type            = 'stdio'
    allowed_origins = @("chrome-extension://$ExtId/")
} | ConvertTo-Json

if ((Test-Path $Manifest) -and ([IO.File]::ReadAllText($Manifest) -ne $ManifestJson)) {
    Write-Warning "$Manifest already exists and differs. Saving a copy to $Manifest.bak-$Stamp before replacing it."
    Copy-Item -Path $Manifest -Destination "$Manifest.bak-$Stamp"
}
[IO.File]::WriteAllText($Manifest, $ManifestJson, $Utf8)

$Replaced = @()
foreach ($browser in @('Google\Chrome', 'Chromium', 'BraveSoftware\Brave-Browser', 'Microsoft\Edge', 'Vivaldi')) {
    $key = "HKCU:\Software\$browser\NativeMessagingHosts\$HostName"
    if (Test-Path $key) {
        $previous = (Get-Item $key).GetValue('')
        if ($previous -and $previous -ne $Manifest) {
            Write-Warning "$key already points to $previous. Replacing it."
            $Replaced += "$key=$previous"
        }
    } else {
        New-Item -Path $key -Force | Out-Null
    }
    Set-Item -Path $key -Value $Manifest
    Write-Host "OK: $key"
}
if ($Replaced.Count -gt 0) {
    $RegistryBackup = Join-Path $Dir "$HostName.registry.bak-$Stamp.txt"
    [IO.File]::WriteAllLines($RegistryBackup, [string[]]$Replaced, $Utf8)
    Write-Host "Previous registry values saved in $RegistryBackup"
}
Write-Host "Python: $Python"
