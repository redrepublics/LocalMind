
@echo off
chcp 65001 > nul
setlocal
cd /d "%~dp0"

set "BUILD_LOG=%~dp0LOGS\build.log"

if not exist LOGS mkdir LOGS

echo ======================================= > "%BUILD_LOG%"
echo LocalMind build: %date% %time% >> "%BUILD_LOG%"
echo ======================================= >> "%BUILD_LOG%"

echo.
echo [1/5] Установка зависимостей...

python -m pip install -r requirements.txt >> "%BUILD_LOG%" 2>&1
if errorlevel 1 goto BUILD_ERROR

echo.
echo [2/5] Очистка предыдущей сборки...

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist LocalMind.spec del LocalMind.spec

echo.
echo [3/5] Сборка LocalMind...

python -m PyInstaller ^
 --clean ^
 --onedir ^
 --console ^
 --name LocalMind ^
 --collect-all streamlit ^
 --collect-all altair ^
 --add-data "app.py;." ^
 launcher.py >> "%BUILD_LOG%" 2>&1

if errorlevel 1 goto BUILD_ERROR

echo.
echo [4/5] Создание папки логов...

if not exist "dist\LocalMind\LOGS" mkdir "dist\LocalMind\LOGS"

copy /y "%BUILD_LOG%" "dist\LocalMind\LOGS\build.log" > nul

echo.
echo [5/5] Создание лаунчера...

(
echo Set WshShell = CreateObject("WScript.Shell"^)
echo Set FSO = CreateObject("Scripting.FileSystemObject"^)
echo AppDir = FSO.GetParentFolderName(WScript.ScriptFullName^)
echo LogDir = AppDir ^& "\LOGS"
echo If Not FSO.FolderExists(LogDir^) Then FSO.CreateFolder(LogDir^)
echo LogFile = LogDir ^& "\startup.log"
echo Command = """" ^& AppDir ^& "\LocalMind.exe"" 1^>^>""" ^& LogFile ^& """ 2^>^&1"
echo WshShell.CurrentDirectory = AppDir
echo WshShell.Run "cmd.exe /c " ^& Command, 0, True
) > "dist\LocalMind\Start_LocalMind.vbs"

echo Build completed: %date% %time% >> "%BUILD_LOG%"

echo.
echo =======================================
echo LOCALMIND BUILD SUCCESSFUL
echo =======================================
echo.
echo EXE: dist\LocalMind\LocalMind.exe
echo START: dist\LocalMind\Start_LocalMind.vbs
echo LOGS: dist\LocalMind\LOGS
echo.
pause
exit /b 0

:BUILD_ERROR
echo.
echo BUILD FAILED: %date% %time% >> "%BUILD_LOG%"
echo.
echo ОШИБКА СБОРКИ!
echo Подробности: LOGS\build.log
echo.
pause
exit /b 1
