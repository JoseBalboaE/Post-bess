@echo off
setlocal

set "PY_CMD=python"
where py >nul 2>nul && set "PY_CMD=py"

echo usando interprete: %PY_CMD%

echo actualizando pip y uv
%PY_CMD% -m pip install --upgrade pip
%PY_CMD% -m pip install --upgrade uv

echo instalando python 3.13 gestionado por uv
%PY_CMD% -m uv python install 3.13 --native-tls

echo instalando dependencias del proyecto dentro de uv
%PY_CMD% -m uv pip install --python 3.13 -r requirements.txt

echo instalando app como herramienta uv
%PY_CMD% -m uv tool install . --no-cache

endlocal
