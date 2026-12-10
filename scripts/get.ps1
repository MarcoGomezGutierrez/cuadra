# Cuadra installer for Windows. It is attached to every release, which stamps its version into it.
# Install or update with one command (replace "latest/download" by "download/vX.Y.Z" to pin a version):
#   irm https://github.com/<owner>/<repo>/releases/latest/download/get.ps1 | iex
# It needs nothing installed: the release carries its own Python. Nothing here asks for administrator rights.
# Running it again updates the app. Your data (the "data" folder) is never touched.
# Keep this file ASCII only and without BOM: it is run through "iex".
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$Version = '__VERSION__'
$Repo = '__REPO__'
$Base = "https://github.com/$Repo/releases/download/$Version"

if ($Version -notmatch '^v\d') { throw 'Download this script from a release, not from the source tree.' }
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Dir = if ($env:CUADRA_HOME) { $env:CUADRA_HOME } else { Join-Path $env:LOCALAPPDATA 'Cuadra' }
$App = Join-Path $Dir 'app'

# 1. Stop the running app: Windows does not let us replace files that are in use.
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$App\python\*" } | Stop-Process -Force
Start-Sleep -Seconds 1

# 2. Leftovers of the old Docker version: stop its containers (the data volume is kept) and set its files aside.
if (Test-Path (Join-Path $Dir 'docker-compose.yml')) {
    if (Get-Command docker -ErrorAction SilentlyContinue) {
        try { Push-Location $Dir; docker compose down 2>$null | Out-Null } catch { } finally { Pop-Location }
    }
    $old = Join-Path $Dir 'old-docker'
    New-Item -ItemType Directory -Force $old | Out-Null
    foreach ($name in 'docker-compose.yml', 'install.cmd', 'backup.cmd', 'README.md', 'scripts', 'VERSION', '.env') {
        $path = Join-Path $Dir $name
        if (Test-Path $path) { Move-Item $path $old -Force }
    }
    Write-Host "The old Docker files were moved to $old"
}

# 3. Download this release and replace the app folder.
$Tmp = Join-Path ([IO.Path]::GetTempPath()) ('cuadra-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $Tmp | Out-Null
try {
    Write-Host "Downloading Cuadra $Version ..."
    Invoke-WebRequest "$Base/cuadra-windows-x64.zip" -OutFile "$Tmp\cuadra.zip" -UseBasicParsing
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory("$Tmp\cuadra.zip", "$Tmp\files")
    New-Item -ItemType Directory -Force $Dir | Out-Null
    Remove-Item $App -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path $App) { throw "Could not replace $App. Close Cuadra and try again." }
    Move-Item "$Tmp\files" $App
} finally {
    Remove-Item $Tmp -Recurse -Force -ErrorAction SilentlyContinue
}
Write-Host "Installed in $Dir"

# 4. Shortcuts and start.
& (Join-Path $App 'scripts\install.ps1')
