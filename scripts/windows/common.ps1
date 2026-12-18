# Funciones comunes de los lanzadores de Windows. Este fichero va en app\scripts dentro de la carpeta de instalación.
$ErrorActionPreference = 'Stop'
$App = Split-Path -Parent $PSScriptRoot            # app\: Python, código y web (se reemplaza al actualizar)
$Datos = Join-Path (Split-Path -Parent $App) 'data' # data\: base de datos, clave y copias (nunca se toca)
$Puerto = if ($env:CUADRA_PORT) { $env:CUADRA_PORT } else { '8737' }
# Las comprobaciones usan 127.0.0.1: "localhost" puede tardar o fallar por IPv6 en algunos equipos.
$Url = "http://127.0.0.1:$Puerto"

function T($es, $en) { if ((Get-Culture).TwoLetterISOLanguageName -eq 'es') { $es } else { $en } }

function Mostrar-Error($texto) {
    if ($env:CUADRA_SILENT) { throw $texto }   # el actualizador no tiene a nadie delante: un error, no un cuadro
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show($texto, 'Cuadra', 'OK', 'Error') | Out-Null
    exit 1
}

# Devuelve $true si responde esta versión de Cuadra; $false si no hay nada; falla si otra cosa ocupa el puerto.
function Estado-App {
    try { $r = Invoke-RestMethod "$Url/api/health" -TimeoutSec 2 } catch { return $false }
    if ($null -eq $r.schema) {
        Mostrar-Error (T "El puerto $Puerto está ocupado por otra versión de Cuadra (la de Docker). Páralo con 'docker compose down' en su carpeta y vuelve a abrir Cuadra." "Port $Puerto is used by another Cuadra version (the Docker one). Stop it with 'docker compose down' in its folder and open Cuadra again.")
    }
    return $true
}

function Iniciar-App {
    if (Estado-App) { return }
    New-Item -ItemType Directory -Force $Datos | Out-Null
    $env:DATA_DIR = $Datos
    $env:WEB_DIR = "$App\web"
    Start-Process "$App\python\python.exe" -ArgumentList '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', $Puerto `
        -WorkingDirectory "$App\backend" -WindowStyle Hidden `
        -RedirectStandardOutput "$Datos\cuadra.log" -RedirectStandardError "$Datos\cuadra-error.log"
    foreach ($i in 1..60) {
        if (Estado-App) { return }
        Start-Sleep -Seconds 1
    }
    Mostrar-Error (T "La aplicación no ha arrancado. Revisa $Datos\cuadra-error.log" "The app did not start. Check $Datos\cuadra-error.log")
}

function Detener-App {
    Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$App\python\*" } | Stop-Process -Force
}

function Abrir-App {
    if ($env:CUADRA_NO_OPEN) { return }
    $navegadores = @(
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
    )
    $exe = $navegadores | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($exe) { Start-Process $exe "--app=$Url" } else { Start-Process $Url }
}
