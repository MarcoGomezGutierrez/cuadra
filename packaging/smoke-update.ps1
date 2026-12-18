# Smoke test of the updater on Windows: installs a built bundle, updates it to a "new" copy of itself and checks the new
# version answers, nothing in data\ was lost and a backup was made; then updates to a broken copy and checks the old
# version came back. Usage: smoke-update.ps1 -Bundle <cuadra-windows-x64.zip>
param([Parameter(Mandatory)][string]$Bundle)
$ErrorActionPreference = 'Stop'
$Port = '18737'
$env:CUADRA_PORT = $Port
$env:CUADRA_NO_OPEN = '1'
$root = Join-Path ([IO.Path]::GetTempPath()) ('cuadra-update-smoke-' + [Guid]::NewGuid().ToString('N'))
$app = Join-Path $root 'app'; $data = Join-Path $root 'data'; $log = Join-Path $data 'update.log'

function Get-Version { try { (Invoke-RestMethod "http://127.0.0.1:$Port/api/health" -TimeoutSec 3).version } catch { $null } }
function Assert($condition, $message) { if (-not $condition) { throw "FAILED: $message" } ; Write-Host "ok: $message" }

# A new copy of the installed app, as the app would leave it in app.new.
function New-Candidate($version, [switch]$Broken) {
    $new = Join-Path $root 'app.new'
    if (Test-Path $new) { Remove-Item $new -Recurse -Force }
    Copy-Item $app $new -Recurse
    Set-Content -Path (Join-Path $new 'VERSION') -Value $version
    if ($Broken) { Set-Content -Path (Join-Path $new 'backend\app\main.py') -Value 'this is not python (' }
}

# The updater runs from a private copy, like the app does.
function Invoke-Updater($version) {
    $private = Join-Path $root 'private'
    New-Item -ItemType Directory -Force $private | Out-Null
    Copy-Item (Join-Path $app 'scripts\update.ps1') $private -Force
    # Started from inside app\backend, like the running app does: Windows cannot rename a folder that is a working folder.
    Push-Location (Join-Path $app 'backend')
    try { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $private 'update.ps1') -Dir $root -Version $version -Port $Port }
    finally { Pop-Location }
}

try {
    Expand-Archive $Bundle -DestinationPath $app
    Set-Content -Path (Join-Path $app 'VERSION') -Value '0.0.1'   # bundles built on a pull request carry no valid version
    & (Join-Path $app 'scripts\cuadra.ps1')
    Assert ((Get-Version) -eq '0.0.1') 'the installed version answers as 0.0.1'
    Set-Content -Path (Join-Path $data 'keep.txt') -Value 'my data'

    New-Candidate '0.0.2'
    Invoke-Updater '0.0.2'
    Assert ((Get-Version) -eq '0.0.2') 'the new version answers as 0.0.2'
    Assert (-not (Test-Path (Join-Path $root 'app.old'))) 'app.old is gone'
    Assert (-not (Test-Path (Join-Path $root 'app.new'))) 'app.new is gone'
    Assert ((Get-Content (Join-Path $data 'keep.txt')) -eq 'my data') 'data was not touched'
    Assert (@(Get-ChildItem (Join-Path $data 'backups') -ErrorAction SilentlyContinue).Count -ge 1) 'a backup of the database was made'
    Assert ((Get-Content $log | Select-Object -Last 1) -match 'RESULT ok 0\.0\.2$') 'the log says it worked'

    New-Candidate '0.0.3' -Broken
    Invoke-Updater '0.0.3'
    Assert ((Get-Version) -eq '0.0.2') 'a broken update goes back to the old version'
    Assert (-not (Test-Path (Join-Path $root 'app.old'))) 'app.old is gone after the rollback'
    Assert (-not (Test-Path (Join-Path $root 'app.new'))) 'the broken files are gone'
    Assert ((Get-Content (Join-Path $data 'keep.txt')) -eq 'my data') 'data was not touched by the failed update'
    Assert ((Get-Content $log | Select-Object -Last 1) -match 'RESULT failed 0\.0\.3 ') 'the log says it failed'
    Write-Host 'Update smoke test passed.'
} finally {
    & (Join-Path $app 'scripts\stop.ps1') 2>$null
    Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$root\*" } | Stop-Process -Force
    Start-Sleep -Seconds 1
    Remove-Item $root -Recurse -Force -ErrorAction SilentlyContinue
}
# An assertion that fails throws and never gets here. Without this the exit code would be the one of the last program run
# (the broken version of the rollback test), and the CI would fail a test that passed.
exit 0
