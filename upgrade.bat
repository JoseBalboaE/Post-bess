@echo off

echo uninstall post-bess
uv tool uninstall post-bess

echo re-install post-bess
uv tool install . --no-cache
