@echo off
setlocal
title Detener Seguimiento de Egresados UNDAC
cd /d "%~dp0"
docker compose stop
if errorlevel 1 (
  echo No se pudieron detener los contenedores.
  pause
  exit /b 1
)
echo Aplicacion detenida. Los datos de MySQL se conservaron.
pause
