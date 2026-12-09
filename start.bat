@echo off
rem Starts Agent Learn and opens it in your browser. Sets everything up the first time.
cd /d "%~dp0"
if not exist .env copy .env.example .env >nul
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || goto failed
  .venv\Scripts\python -m pip install -r agent_learn_api\requirements.txt || goto failed
)
if not exist agent-learn-ui\dist\index.html (
  pushd agent-learn-ui
  call npm install || goto failed
  call npm run build || goto failed
  popd
)
echo Starting Agent Learn. Keep this window open while you use it.
set OPEN_BROWSER=1
.venv\Scripts\python -m agent_learn_api.app
:failed
echo.
echo Agent Learn has stopped. If it was already running, close the other window first.
pause
