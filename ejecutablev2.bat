@echo off
setlocal

:: ----------------------------
:: Configuracion de rutas
:: ----------------------------
set "VENV_DIR=%~dp0.venv"
set "REQ_FILE=%~dp0requirements.txt"
set "SCRIPT_MODULE=post_bess"
set "SCRIPT_ARG=E:\10 Estudios\08-Ajuste modelación BESS\Datos_EE\Model PRGdia_Full_Definitivo_BAT_AUX_otraPROP Solution"

:: ----------------------------
:: Detectar interprete
:: ----------------------------
set "PY_CMD=python"
where py >nul 2>nul && set "PY_CMD=py"
echo Usando interprete: %PY_CMD%

:: ----------------------------
:: Actualizar pip y uv
:: ----------------------------
echo Actualizando pip y uv...
%PY_CMD% -m pip install --upgrade pip >nul 2>&1 || echo ERROR: No se pudo actualizar pip
%PY_CMD% -m pip install --upgrade uv >nul 2>&1 || echo ERROR: No se pudo actualizar uv

:: ----------------------------
:: Verificar Python 3.13 en uv
:: ----------------------------
echo Verificando Python 3.13 en uv...
%PY_CMD% -m uv python find 3.13 >nul 2>&1
if errorlevel 1 (
    %PY_CMD% -m uv python install 3.13 --native-tls --no-link >nul 2>&1 || echo ERROR: No se pudo instalar Python 3.13 en uv
) else (
    echo Python 3.13 ya registrado en uv.
)
:: ----------------------------
:: Crear entorno virtual si no existe o esta roto
:: ----------------------------
set "VENV_BROKEN=0"
if exist "%VENV_DIR%\Scripts\python.exe" (
    "%VENV_DIR%\Scripts\python.exe" --version >nul 2>&1
    if errorlevel 1 set "VENV_BROKEN=1"
) else (
    set "VENV_BROKEN=1"
)

if "%VENV_BROKEN%"=="1" (
    echo Creando entorno virtual en %VENV_DIR%...
    rmdir /s /q "%VENV_DIR%"
    %PY_CMD% -m uv python create-venv "%VENV_DIR%" --python 3.13 >nul 2>&1 || echo ERROR: No se pudo crear el entorno virtual
) else (
    echo Entorno virtual ya existe y es valido.
)

:: ----------------------------
:: Instalar dependencias
:: ----------------------------
echo Instalando dependencias...
%PY_CMD% -m uv pip install --python 3.13 -r "%REQ_FILE%" >nul 2>&1 || echo ERROR: Fallo al instalar dependencias

:: ----------------------------
:: Ejecutar script
:: ----------------------------
echo Ejecutando %SCRIPT_MODULE%...
%PY_CMD% -m uv run python -m %SCRIPT_MODULE% "%SCRIPT_ARG%" || echo ERROR: Fallo al ejecutar el script

:: ----------------------------
:: Finalizar
:: ----------------------------
echo =========================================
echo Finalizado. Presione cualquier tecla para salir...
pause >nul
endlocal

