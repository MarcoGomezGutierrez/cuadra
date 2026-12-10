# Se ejecuta desde la carpeta instalada: crea los accesos directos y abre la aplicación.
. "$PSScriptRoot\common.ps1"
$ws = New-Object -ComObject WScript.Shell
$destinos = @([Environment]::GetFolderPath('Desktop'), (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'))
foreach ($carpeta in $destinos) {
    $acceso = $ws.CreateShortcut("$carpeta\Cuadra.lnk")
    $acceso.TargetPath = 'powershell.exe'
    $acceso.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$PSScriptRoot\cuadra.ps1`""
    $acceso.WorkingDirectory = $App
    $acceso.IconLocation = "$PSScriptRoot\cuadra.ico"
    $acceso.WindowStyle = 7
    $acceso.Save()
}
Iniciar-App
Abrir-App
Write-Host (T 'Listo: tienes el acceso directo "Cuadra" en el escritorio.' 'Done: there is a "Cuadra" shortcut on your desktop.') -ForegroundColor Green
