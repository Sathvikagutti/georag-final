@echo off
cd /d "%~dp0"
echo GeoRAG-X local research portal
where py >nul 2>nul
if errorlevel 1 (
  echo Install Python 3.11 or 3.12 from python.org and enable the Python launcher.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import numpy, shapely, pyproj" >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
echo Open http://127.0.0.1:8765 in your browser. Keep this window running.
".venv\Scripts\python.exe" server.py --open
pause
exit /b 0
:failed
echo Setup failed. Check Python and internet connection, then retry.
pause
exit /b 1
