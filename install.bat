@echo off

echo instalando python
uv python install 3.13 --native-tls

echo instalando app
uv tool install . --no-cache
