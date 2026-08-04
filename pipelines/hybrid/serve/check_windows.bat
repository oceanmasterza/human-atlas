@echo off
setlocal
cd /d "%~dp0..\..\.."

echo === Human Atlas: Ollama / Open WebUI checklist ===
echo.

if not exist ".env" (
  echo Creating .env from .env.example ...
  copy /Y .env.example .env >nul
  echo Edit .env and set GEMINI_API_KEY when ready.
  echo.
)

python -m pipelines.hybrid.check_stack %*
set ERR=%ERRORLEVEL%
echo.
if %ERR% NEQ 0 (
  echo Stack not fully ready. Install Ollama, pull a model, then re-run:
  echo   ollama pull llama3.1:8b-instruct-q4_K_M
  echo   pipelines\hybrid\serve\check_windows.bat --live-extract
)
exit /b %ERR%
