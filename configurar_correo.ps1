$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
docker compose run --rm --no-deps --user 0 --volume "${PSScriptRoot}:/config" flask python /config/configurar_correo.py
if ($LASTEXITCODE -ne 0) { throw 'No se completó la configuración del correo.' }
