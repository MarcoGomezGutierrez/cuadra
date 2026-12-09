$ErrorActionPreference = 'Continue'
$Raiz = Split-Path -Parent $PSScriptRoot
$Url = 'http://localhost:8737'
Set-Location $Raiz

function Mostrar-Error($texto) {
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show($texto, 'Cuadra', 'OK', 'Error') | Out-Null
    exit 1
}

function Nuevo-Secreto {
    $bytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return (($bytes | ForEach-Object { $_.ToString('x2') }) -join '')
}

function Asegurar-Env {
    if (Test-Path "$Raiz\.env") { return }
    $lineas = "POSTGRES_PASSWORD=$(Nuevo-Secreto)`nAPP_SECRET_KEY=$(Nuevo-Secreto)`n"
    [System.IO.File]::WriteAllText("$Raiz\.env", $lineas)
}

# Una release trae un fichero VERSION: se fija en .env para que las imágenes coincidan con estos ficheros.
function Fijar-Version {
    if (-not (Test-Path "$Raiz\VERSION")) { return }
    $version = (Get-Content "$Raiz\VERSION" -Raw).Trim()
    $lineas = @(Get-Content "$Raiz\.env" | Where-Object { $_ -notmatch '^CUADRA_VERSION=' }) + "CUADRA_VERSION=$version"
    [System.IO.File]::WriteAllText("$Raiz\.env", ($lineas -join "`n") + "`n")
}

function Asegurar-Docker {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Mostrar-Error 'No se encuentra Docker. Instala Docker Desktop.' }
    docker info *> $null
    if ($LASTEXITCODE -eq 0) { return }
    $desktop = "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
    if (Test-Path $desktop) { Start-Process $desktop }
    foreach ($i in 1..60) {
        Start-Sleep -Seconds 3
        docker info *> $null
        if ($LASTEXITCODE -eq 0) { return }
    }
    Mostrar-Error 'Docker no responde. Abre Docker Desktop y vuelve a intentarlo.'
}

function Esperar-App {
    foreach ($i in 1..60) {
        try {
            Invoke-WebRequest "$Url/api/health" -UseBasicParsing -TimeoutSec 3 | Out-Null
            return
        } catch { Start-Sleep -Seconds 2 }
    }
    Mostrar-Error "La aplicación no ha arrancado. Revisa 'docker compose logs' en $Raiz."
}

function Abrir-App {
    $navegadores = @(
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
    )
    $exe = $navegadores | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($exe) { Start-Process $exe "--app=$Url" } else { Start-Process $Url }
}
