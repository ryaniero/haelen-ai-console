@echo off
rem Haelen AI Console: starts the gateway and the console on Windows.
rem Double-click this file. It opens two windows; close them to stop.
setlocal
cd /d "%~dp0"

findstr /R "^DATABASE_URL=.*YOUR-DATABASE-PASSWORD ^DATABASE_URL=.*PASTE-NEW-PASSWORD-HERE" gateway\.env >nul 2>&1
if %errorlevel%==0 (
  echo.
  echo  gateway\.env still has a password placeholder in DATABASE_URL.
  echo  Open gateway\.env in Notepad, paste your Supabase database password there, save, and run this again.
  echo.
  start notepad gateway\.env
  pause
  exit /b 1
)
findstr /R /C:"^VITE_SUPABASE_ANON_KEY=PASTE-ANON-KEY-HERE" console\.env.local >nul 2>&1
if %errorlevel%==0 (
  echo.
  echo  console\.env.local still needs the anon key. Paste it, save, and run this again.
  echo.
  start notepad console\.env.local
  pause
  exit /b 1
)

where python >nul 2>&1 || (echo Python not found. Install Python 3.11+ from python.org and try again. & pause & exit /b 1)
where npm >nul 2>&1 || (echo Node.js not found. Install Node 20+ from nodejs.org and try again. & pause & exit /b 1)

if not exist gateway\.venv (
  echo Setting up the gateway's Python environment, first run only...
  python -m venv gateway\.venv || (pause & exit /b 1)
  gateway\.venv\Scripts\python -m pip install -q -r gateway\requirements.txt || (pause & exit /b 1)
)
if not exist console\node_modules (
  echo Installing the console's packages, first run only...
  pushd console & call npm install & popd
)

start "Haelen gateway :8000" cmd /k "cd /d %~dp0gateway && .venv\Scripts\python -m uvicorn app.main:app --port 8000 --env-file .env"
start "Haelen console :5173" cmd /k "cd /d %~dp0console && npm run dev"
timeout /t 6 >nul
start http://localhost:5173
echo Started. Gateway: http://localhost:8000/docs   Console: http://localhost:5173
endlocal
