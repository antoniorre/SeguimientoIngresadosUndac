@echo off
setlocal
title Seguimiento de Egresados UNDAC
cd /d "%~dp0"

where docker >nul 2>&1
if errorlevel 1 (
  echo Docker no esta instalado o no esta en el PATH.
  pause
  exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
  echo Abriendo Docker Desktop...
  if exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" (
    start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
  ) else if exist "%ProgramFiles(x86)%\Docker\Docker\Docker Desktop.exe" (
    start "" "%ProgramFiles(x86)%\Docker\Docker\Docker Desktop.exe"
  ) else (
    echo No se encontro Docker Desktop. Abrelo manualmente y vuelve a ejecutar este archivo.
    pause
    exit /b 1
  )

  echo Esperando a que Docker este listo...
  for /l %%N in (1,1,30) do (
    docker info >nul 2>&1
    if not errorlevel 1 (
      goto docker_ready
    )
    timeout /t 2 /nobreak >nul
  )
  docker info >nul 2>&1
  if errorlevel 1 (
    echo Docker Desktop no termino de iniciar. Revisa Docker Desktop e intenta nuevamente.
    pause
    exit /b 1
  )
)

:docker_ready
echo Iniciando la aplicacion...
docker compose up -d
if errorlevel 1 (
  echo No se pudo iniciar la aplicacion. Revisa Docker Desktop.
  pause
  exit /b 1
)

echo Aplicacion lista en http://localhost:3000
start "" "http://localhost:3000"
echo Puedes cerrar esta ventana; los contenedores continuaran ejecutandose.
timeout /t 5 /nobreak >nul
exit /b 0
