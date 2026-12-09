# Cuadra installer for Windows. It is attached to every release, which stamps its version into it.
# Install or update with one command (replace "latest/download" by "download/vX.Y.Z" to pin a version):
#   irm https://github.com/<owner>/<repo>/releases/latest/download/get.ps1 | iex
# It downloads the files of that release, installs them in %LOCALAPPDATA%\Cuadra and starts the app.
# Running it again updates the app. Your data and your .env file are kept.
# Keep this file ASCII only and without BOM: it is run through "iex".
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$Version = '__VERSION__'
$Repo = '__REPO__'
$Base = "https://github.com/$Repo/releases/download/$Version"

if ($Version -notmatch '^v\d') { throw 'Download this script from a release, not from the source tree.' }
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Docker was not found. Install Docker Desktop first: https://www.docker.com/products/docker-desktop/'
}
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Dir = if ($env:CUADRA_HOME) { $env:CUADRA_HOME } else { Join-Path $env:LOCALAPPDATA 'Cuadra' }
$Tmp = Join-Path ([IO.Path]::GetTempPath()) ('cuadra-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $Tmp | Out-Null
try {
    Write-Host "Downloading Cuadra $Version ..."
    Invoke-WebRequest "$Base/cuadra.zip" -OutFile "$Tmp\cuadra.zip" -UseBasicParsing
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory("$Tmp\cuadra.zip", "$Tmp\files")
    New-Item -ItemType Directory -Force $Dir | Out-Null
    Remove-Item (Join-Path $Dir 'scripts') -Recurse -Force -ErrorAction SilentlyContinue
    Copy-Item "$Tmp\files\*" $Dir -Recurse -Force
} finally {
    Remove-Item $Tmp -Recurse -Force -ErrorAction SilentlyContinue
}
Write-Host "Installed in $Dir"

Push-Location $Dir
try { & (Join-Path $Dir 'scripts\install.ps1') } finally { Pop-Location }
