@echo off
setlocal

echo iniciando test...
set "PY_CMD=python"
where py >nul 2>nul && set "PY_CMD=py"

%PY_CMD% -m uv run python -m post_bess "E:\10 Estudios\08-Ajuste modelación BESS\Datos_EE\Model PRGdia_Full_Definitivo_BAT_AUX_otraPROP Solution"

endlocal
