# Arranca los contenedores (si hace falta) y abre Cuadra como ventana de aplicación.
. "$PSScriptRoot\common.ps1"
Asegurar-Env
Asegurar-Docker
docker compose up -d *> $null
if ($LASTEXITCODE -ne 0) { Mostrar-Error "No se han podido arrancar los contenedores. Ejecuta 'docker compose up' en $Raiz para ver el error." }
Esperar-App
Abrir-App
