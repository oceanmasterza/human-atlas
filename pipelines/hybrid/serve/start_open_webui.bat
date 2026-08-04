@echo off
setlocal
REM Open WebUI on 8081 (8080 reserved for Kinetic Space / other apps)
set PORT=8081
set OLLAMA_BASE_URL=http://127.0.0.1:11434
cd /d C:\Dev\HumanAtlas
call .venvs\open-webui\Scripts\activate.bat
echo Starting Open WebUI on http://127.0.0.1:%PORT%
echo Ollama backend: %OLLAMA_BASE_URL%
open-webui serve --host 127.0.0.1 --port %PORT%
