. "$PSScriptRoot\common.ps1"
Asegurar-Docker
New-Item -ItemType Directory -Force "$Raiz\backups" | Out-Null
$destino = "$Raiz\backups\cuadra-$(Get-Date -Format 'yyyyMMdd-HHmm').sql"
docker compose exec -T db pg_dump -U cuadra -d cuadra -f /tmp/copia.sql
if ($LASTEXITCODE -ne 0) { Write-Host 'No se ha podido hacer la copia (¿está arrancada la app?).' -ForegroundColor Red; exit 1 }
docker compose cp db:/tmp/copia.sql $destino
Write-Host "Copia guardada en $destino" -ForegroundColor Green
