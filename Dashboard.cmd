@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0..\..\work\build\env\Scripts\python.exe"
if not exist "%PY%" (
 echo Please follow Quick start in README.md first.
 pause
 exit /b 1
)
"%PY%" -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8527 --browser.gatherUsageStats false
if errorlevel 1 pause
