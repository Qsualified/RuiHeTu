@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
if not defined PYTHON set "PYTHON=D:\Python\Python313\python.exe"
echo RuiHeTu 1K - 1280x720, 24 fps, 1440 frames
"%PYTHON%" "scripts\render_cool.py" %*
set "STATUS=%ERRORLEVEL%"
if not "%STATUS%"=="0" echo Stopped with code %STATUS%. Check the error above, then run again to resume.
if "%~1"=="" pause
exit /b %STATUS%
