
@echo off
chcp 65001 > nul
setlocal
cd /d "%~dp0"

if not exist "LOGS" mkdir "LOGS"

set "BUILD_LOG=%~dp0LOGS\build.log"
set "PYTHON=%~dp0.venv\Scripts\python.exe"

echo ========================================================== > "%BUILD_LOG%"
echo LocalMind ONEFILE build started: %date% %time% >> "%BUILD_LOG%"
echo Project: %~dp0 >> "%BUILD_LOG%"
echo ========================================================== >> "%BUILD_LOG%"

echo.
echo [1/5] Checking Python...

if not exist "%PYTHON%" goto NO_PYTHON

"%PYTHON%" --version >> "%BUILD_LOG%" 2>&1
if errorlevel 1 goto BUILD_ERROR

echo.
echo [2/5] Checking dependencies...

"%PYTHON%" -m pip install -r "%~dp0requirements.txt" >> "%BUILD_LOG%" 2>&1
if errorlevel 1 goto BUILD_ERROR

echo.
echo [3/5] Updating version...

"%PYTHON%" "%~dp0make_version.py" >> "%BUILD_LOG%" 2>&1
if errorlevel 1 goto BUILD_ERROR

echo.
echo [4/5] Cleaning previous build...

if exist "%~dp0build" rmdir /s /q "%~dp0build"
if exist "%~dp0dist" rmdir /s /q "%~dp0dist"
if exist "%~dp0LocalMind.spec" del /q "%~dp0LocalMind.spec"

echo.
echo [5/5] Running PyInstaller...

"%PYTHON%" -m PyInstaller --clean --onefile --noconsole --name LocalMind --version-file "%~dp0version_info.txt" --collect-all streamlit --collect-all altair --collect-all pypdf --collect-all docx --add-data "%~dp0app.py;." --add-data "%~dp0version.txt;." --distpath "%~dp0dist" --workpath "%~dp0build" --specpath "%~dp0." "%~dp0launcher.py" >> "%BUILD_LOG%" 2>&1

if errorlevel 1 goto BUILD_ERROR

echo.>> "%BUILD_LOG%"
echo BUILD SUCCESS: %date% %time% >> "%BUILD_LOG%"

echo.
echo ==========================================================
echo BUILD SUCCESSFUL
echo ==========================================================
echo EXE: "%~dp0dist\LocalMind.exe"
echo VERSION:
type "%~dp0VERSION.txt"
echo.
echo Build log: "%BUILD_LOG%"
pause
exit /b 0

:NO_PYTHON
echo Python not found: "%PYTHON%"
echo ERROR: Python not found >> "%BUILD_LOG%"
pause
exit /b 1

:BUILD_ERROR
echo.
echo BUILD FAILED. See:
echo "%BUILD_LOG%"
echo BUILD FAILED: %date% %time% >> "%BUILD_LOG%"
pause
exit /b 1
