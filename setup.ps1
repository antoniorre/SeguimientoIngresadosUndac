$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (!(Test-Path -LiteralPath '.env')) {
    function New-Secret {
        $bytes = New-Object byte[] 32
        $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
        $rng.GetBytes($bytes)
        $rng.Dispose()
        return [BitConverter]::ToString($bytes).Replace('-', '').ToLower()
    }
    $config = Get-Content -LiteralPath '.env.example' -Raw
    foreach ($key in @('SECRET_KEY','DB_PASSWORD','DB_ROOT_PASSWORD')) {
        $config = $config.Replace("$key=", "$key=$(New-Secret)")
    }
    [IO.File]::WriteAllText((Join-Path $PSScriptRoot '.env'), $config)
}
docker info --format '{{.ServerVersion}}'
if ($LASTEXITCODE -ne 0) { throw 'No se puede acceder al motor. Comprueba Docker Desktop y los permisos de esta terminal.' }
Write-Host 'Construyendo imágenes. El detalle se guarda en build-docker.log.'
$previousErrorPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = 'Continue'
    docker compose --progress plain build 2>&1 | Tee-Object -FilePath 'build-docker.log'
    $buildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $previousErrorPreference
}
if ($buildExitCode -ne 0) { throw 'Falló la construcción. Revisa las líneas anteriores al error final en build-docker.log. El motor puede estar funcionando correctamente.' }
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw 'Las imágenes se construyeron, pero falló el arranque. Revisa docker compose ps y docker compose logs --tail 80.' }
Write-Host 'AplicaciÃ³n: http://localhost:3000'
docker compose exec -T flask flask --app run upgrade-students
if ($LASTEXITCODE -ne 0) { throw 'No se pudo actualizar estudiantes.' }
docker compose exec -T flask flask --app run upgrade-tracking
if ($LASTEXITCODE -ne 0) { throw 'No se pudo actualizar seguimiento.' }
docker compose exec -T flask flask --app run upgrade-accounts
if ($LASTEXITCODE -ne 0) { throw 'No se pudo actualizar cuentas.' }

docker compose exec -T flask python bootstrap_admin.py
if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el administrador.' }
Write-Host 'Administrador: admin@undac.edu.pe. Consulta ACCESO_ADMIN.md para el primer acceso.'

docker compose exec -T flask flask --app run upgrade-security
if ($LASTEXITCODE -ne 0) { throw 'No se pudo actualizar seguridad.' }
