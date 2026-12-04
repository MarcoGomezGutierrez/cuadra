# Construye las imágenes, crea el acceso directo del escritorio y abre la aplicación.
# Sirve también para actualizar después de cambiar el código.
. "$PSScriptRoot\common.ps1"
Asegurar-Env
Asegurar-Docker
docker compose up -d --build
if ($LASTEXITCODE -ne 0) { Write-Host 'Ha fallado la construcción. Revisa los mensajes de arriba.' -ForegroundColor Red; exit 1 }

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
