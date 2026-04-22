@echo off
setlocal

REM Args
if "%~1"=="" (
  echo Uso: %~nx0 "C:\ruta\Solution"
  exit /b 1
)
set "SOLUTION_DIR=%~1"
if "%SOLUTION_DIR:~-1%"=="\" set "SOLUTION_DIR=%SOLUTION_DIR:~0,-1%"
if not exist "%SOLUTION_DIR%" (
  echo ERROR: no existe "%SOLUTION_DIR%"
  exit /b 1
)

REM Proyecto (prefiere E:\ si existe; si no, la carpeta del .bat)
set "PROJECT_DIR="
if exist "E:\Aplicaciones\BESS_access\Post-bess\src\post_bess\__init__.py" set "PROJECT_DIR=E:\Aplicaciones\BESS_access\Post-bess"
if not defined PROJECT_DIR if exist "%~dp0src\post_bess\__init__.py" set "PROJECT_DIR=%~dp0"
if not defined PROJECT_DIR (
  echo ERROR: no se encontro post_bess.
  exit /b 1
)

REM UV o modulo uv
where uv >nul 2>nul && (set "UV=uv") || (set "UV=python -m uv")

REM Python 3.13
%UV% python install 3.13 --native-tls || exit /b 1

REM Ejecutar post_bess
%UV% run --no-cache --native-tls -p 3.13 --with "%PROJECT_DIR%" -m post_bess "%SOLUTION_DIR%"
exit /b %ERRORLEVEL%
