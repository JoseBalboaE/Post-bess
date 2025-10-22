@echo off
setlocal

echo uninstall post-bess
set "PY_CMD=python"
where py >nul 2>nul && set "PY_CMD=py"

%PY_CMD% -m uv tool uninstall post-bess

echo re-install post-bess
%PY_CMD% -m uv tool install . --no-cache

endlocal
