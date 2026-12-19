@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3.13 -m venv .venv
    )
    if errorlevel 1 goto fallback
)
".venv\Scripts\python.exe" -I -c "import flask" >nul 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install --no-index --find-links wheels -r requirements.txt
    if errorlevel 1 goto fallback
)
".venv\Scripts\python.exe" tools\tarayici_ac.py --mevcut
if not errorlevel 1 exit /b 0
rem Ayrı Python süreci sunucunun hazır olmasını bekler ve tarayıcıyı açar.
start "" /b ".venv\Scripts\python.exe" tools\tarayici_ac.py
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto fallback
exit /b 0

:fallback
echo Flask baslatilamadi. Cevrimdisi demo aciliyor.
if exist "DEMO_YEDEK\SIMULASYON.html" start "" "DEMO_YEDEK\SIMULASYON.html"
exit /b 1

