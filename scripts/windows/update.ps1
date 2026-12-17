# Replaces the installed app with the already verified files in app.new, and goes back to the old version if the new one
# does not answer. Usage: update.ps1 -Dir <install dir> -Version <new version> -Port <port>
# The app starts this from a private copy, because it replaces the folder it lives in. It never touches data\ except
# for the backup and the log. Everything it does goes to data\update.log; the last line says how it ended (RESULT ok|failed).
param(
    [Parameter(Mandatory)][string]$Dir,
    [Parameter(Mandatory)][string]$Version,
    [string]$Port = '8737'
)
$ErrorActionPreference = 'Stop'
$env:CUADRA_PORT = $Port
$env:CUADRA_NO_OPEN = '1'
$env:CUADRA_SILENT = '1'   # a failure must be an error here, not a dialog nobody would see

# The app that starts this runs with its working folder inside app\, and Windows cannot rename a folder that a process
# has as its working folder. Leave it before anything else.
Set-Location -LiteralPath $Dir
[Environment]::CurrentDirectory = $Dir

$App = Join-Path $Dir 'app'; $New = Join-Path $Dir 'app.new'; $Old = Join-Path $Dir 'app.old'
$Data = Join-Path $Dir 'data'; $Log = Join-Path $Data 'update.log'
New-Item -ItemType Directory -Force $Data | Out-Null

function Write-Log($text) { Add-Content -Path $Log -Value ('{0} {1}' -f (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'), $text) }
function Get-RunningVersion { try { (Invoke-RestMethod "http://127.0.0.1:$Port/api/health" -TimeoutSec 2).version } catch { $null } }
function Wait-Until($test, $seconds) { foreach ($i in 1..$seconds) { if (& $test) { return $true }; Start-Sleep -Seconds 1 }; return $false }
function Stop-App { Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$App\python\*" } | Stop-Process -Force }
function Start-App { & { . (Join-Path $App 'scripts\common.ps1'); Iniciar-App } }
# Windows refuses to move a folder while something (a scanner, a slow process) still holds a file in it: try for a while.
function Move-Folder($from, $to) {
    foreach ($i in 1..15) { try { Move-Item -LiteralPath $from -Destination $to -ErrorAction Stop; return } catch { Start-Sleep -Seconds 1 } }
    throw "could not move $from"
}
function Remove-Folder($path) { if (Test-Path $path) { Remove-Item -LiteralPath $path -Recurse -Force -ErrorAction SilentlyContinue } }

# Puts the old version back (when it was moved away) and starts it, then reports the failure.
function Fail($reason) {
    Write-Log $reason
    try {
        if (Test-Path $Old) { Stop-App; Start-Sleep -Seconds 1; Remove-Folder $App; Move-Folder $Old $App }
        Remove-Folder $New
        Start-App
    } catch { Write-Log "could not restart the old version: $_" }
    Write-Log "RESULT failed $Version $reason"
    exit 1
}

Write-Log "updating to $Version"
if (-not (Test-Path $New)) { Write-Log "RESULT failed $Version app.new is missing"; exit 1 }
Start-Sleep -Seconds 2   # let the app finish answering the web page that asked for the update

Stop-App
if (-not (Wait-Until { $null -eq (Get-RunningVersion) } 30)) { Fail 'the running app did not stop' }
try {
    Push-Location (Join-Path $App 'backend')
    $env:DATA_DIR = $Data
    & (Join-Path $App 'python\python.exe') -m app.database.backup *>> $Log
    if ($LASTEXITCODE -ne 0) { throw 'backup exit code' }
} catch { Pop-Location; Fail 'the backup of the database failed' }
Pop-Location

Remove-Folder $Old
try { Move-Folder $App $Old } catch { Fail 'could not move the old version away' }
try { Move-Folder $New $App } catch { Fail 'could not put the new version in place' }

try { Start-App } catch { Fail 'the new version did not start' }
if (-not (Wait-Until { (Get-RunningVersion) -eq $Version } 30)) { Fail "the new version did not answer as $Version" }

Remove-Folder $Old
Write-Log "RESULT ok $Version"
