# Construye las imágenes, crea el acceso directo del escritorio y abre la aplicación.
# Sirve también para actualizar después de cambiar el código.
. "$PSScriptRoot\common.ps1"
Asegurar-Env
Asegurar-Docker
# Primero intenta descargar las imágenes publicadas; si no hay (aún) o no hay red, las construye en local.
docker compose pull --quiet 2>$null
if ($LASTEXITCODE -eq 0) { docker compose up -d --no-build } else { Write-Host 'No se han podido descargar las imágenes; se construyen en local.' -ForegroundColor Yellow; docker compose up -d --build }
if ($LASTEXITCODE -ne 0) { Write-Host 'Ha fallado el arranque. Revisa los mensajes de arriba.' -ForegroundColor Red; exit 1 }

$escritorio = [Environment]::GetFolderPath('Desktop')
$acceso = (New-Object -ComObject WScript.Shell).CreateShortcut("$escritorio\Cuadra.lnk")
$acceso.TargetPath = 'powershell.exe'
$acceso.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$PSScriptRoot\cuadra.ps1`""
$acceso.WorkingDirectory = $Raiz
$acceso.IconLocation = "$PSScriptRoot\cuadra.ico"
$acceso.WindowStyle = 7
$acceso.Save()

Esperar-App
Abrir-App
Write-Host 'Listo: tienes el acceso directo "Cuadra" en el escritorio.' -ForegroundColor Green
