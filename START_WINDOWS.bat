@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if not exist ".venv\Scripts\python.exe" goto failed
if not exist ".venv\ready-locations" (
 ".venv\Scripts\python.exe" -m pip install -r requirements.txt
 if errorlevel 1 goto failed
 echo ready > .venv\ready-locations
)
".venv\Scripts\python.exe" setup_local.py
if errorlevel 1 goto failed
set "ADMIN_TOKEN="
set "SURVEY_KEY_V1="
set "SURVEY_CODE="
echo Open http://127.0.0.1:8000 in Chrome once startup finishes.
".venv\Scripts\python.exe" server.py
pause
exit /b
:failed
echo Setup failed. Confirm Python 3.11 or 3.12 is on PATH and check the message above.
pause
