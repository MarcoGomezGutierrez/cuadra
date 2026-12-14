# Copia de seguridad de la base de datos en data\backups.
. "$PSScriptRoot\common.ps1"
$env:DATA_DIR = $Datos
Set-Location "$App\backend"
& "$App\python\python.exe" -m app.database.backup
