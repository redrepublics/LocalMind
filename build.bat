cd C:\Users\redre\PycharmProjects\LocalMind

taskkill /F /IM LocalMind.exe 2>$null

$exe = ".\dist\LocalMind.exe"

attrib -R $exe
takeown /F $exe
icacls $exe /grant "$($env:USERNAME):(F)"

Remove-Item $exe -Force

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
echo [1/6] Checking Python...

if not exist "%PYTHON%" goto NO_PYTHON

"%PYTHON%" --version >> "%BUILD_LOG%" 2>&1
if errorlevel 1 goto BUILD_ERROR

echo.
echo [2/6] Checking dependencies...

"%PYTHON%" -m pip install -r "%~dp0requirements.txt" >> "%BUILD_LOG%" 2>&1
if errorlevel 1 goto BUILD_ERROR

echo.
echo [3/6] Updating version...

"%PYTHON%" "%~dp0make_version.py" >> "%BUILD_LOG%" 2>&1
if errorlevel 1 goto BUILD_ERROR

echo.
echo [4/6] Stopping LocalMind...

taskkill /F /IM LocalMind.exe >> "%BUILD_LOG%" 2>&1

echo.
echo [5/6] Cleaning previous build...

if exist "%~dp0dist\LocalMind.exe" (
    del /F /Q "%~dp0dist\LocalMind.exe" >> "%BUILD_LOG%" 2>&1
)

if exist "%~dp0dist\LocalMind.exe" (
    echo ERROR: Cannot delete old LocalMind.exe.
    echo Close the application or check antivirus.
    echo ERROR: Cannot delete old EXE >> "%BUILD_LOG%"
    goto BUILD_ERROR
)

if exist "%~dp0build" (
    rmdir /S /Q "%~dp0build" >> "%BUILD_LOG%" 2>&1
)

if exist "%~dp0dist" (
    rmdir /S /Q "%~dp0dist" >> "%BUILD_LOG%" 2>&1
)

if exist "%~dp0LocalMind.spec" (
    del /F /Q "%~dp0LocalMind.spec" >> "%BUILD_LOG%" 2>&1
)

if exist "%~dp0build" goto BUILD_ERROR
if exist "%~dp0dist" goto BUILD_ERROR
if exist "%~dp0LocalMind.spec" goto BUILD_ERROR

echo.
echo [6/6] Running PyInstaller...

"%PYTHON%" -m PyInstaller --clean --onefile --noconsole --name LocalMind --version-file "%~dp0version_info.txt" --collect-all streamlit --collect-all altair --collect-all pypdf --collect-all docx --add-data "%~dp0app.py;." --add-data "%~dp0version.txt;." --add-data "%~dp0assets;assets" --distpath "%~dp0dist" --workpath "%~dp0build" --specpath "%~dp0." "%~dp0launcher.py" >> "%BUILD_LOG%" 2>&1

if errorlevel 1 goto BUILD_ERROR

if not exist "%~dp0dist\LocalMind.exe" goto BUILD_ERROR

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
