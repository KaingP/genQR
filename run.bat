@echo off
setlocal EnableExtensions
title genQR
cd /d "%~dp0"

rem ============================================================
rem  genQR - bam dup de chay. Tu tim / tu cai Python + thu vien.
rem ============================================================

set "PYVER=3.13.1"
set "PYDIR=%LOCALAPPDATA%\Programs\Python\Python313-genQR"
set "PY="

rem ---- 1. Tim Python 3.9+ co san tren may ----
call :try "%PYDIR%\python.exe"
if defined PY goto have_python
call :try py -3
if defined PY goto have_python
call :try python
if defined PY goto have_python
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if not defined PY call :try "%%~fD\python.exe"
if defined PY goto have_python
for /d %%D in ("%ProgramFiles%\Python3*") do if not defined PY call :try "%%~fD\python.exe"
if defined PY goto have_python

rem ---- 2. Khong co -> tu tai va cai Python (chi cho user hien tai, khong can quyen admin) ----
echo Chua co Python tren may. Dang tai Python %PYVER% (khoang 25 MB, can mang internet)...
set "ARCH=amd64"
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "ARCH=arm64"
if /i "%PROCESSOR_ARCHITECTURE%"=="x86" if not defined PROCESSOR_ARCHITEW6432 set "ARCH=win32"
if "%ARCH%"=="win32" (
  set "PYURL=https://www.python.org/ftp/python/%PYVER%/python-%PYVER%.exe"
) else (
  set "PYURL=https://www.python.org/ftp/python/%PYVER%/python-%PYVER%-%ARCH%.exe"
)
set "PYSETUP=%TEMP%\genqr-python-setup.exe"
if exist "%PYSETUP%" del /f /q "%PYSETUP%" >nul 2>nul

curl.exe -L --fail -o "%PYSETUP%" "%PYURL%" 2>nul
if not exist "%PYSETUP%" (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol='Tls12'; Invoke-WebRequest -UseBasicParsing -Uri '%PYURL%' -OutFile '%PYSETUP%'"
)
if not exist "%PYSETUP%" goto download_failed

echo Dang cai Python, vui long doi 1-2 phut...
"%PYSETUP%" /quiet InstallAllUsers=0 PrependPath=1 Include_tcltk=1 Include_pip=1 Include_test=0 Include_doc=0 Include_launcher=0 Shortcuts=0 TargetDir="%PYDIR%"
del /f /q "%PYSETUP%" >nul 2>nul
call :try "%PYDIR%\python.exe"
if defined PY goto have_python
echo.
echo Cai Python tu dong that bai.
goto manual_python

:download_failed
echo.
echo Khong tai duoc Python (kiem tra ket noi mang).
:manual_python
echo Hay tu cai Python tai https://www.python.org/downloads/
echo Khi cai, nho tick o "Add python.exe to PATH" roi chay lai file nay.
pause
exit /b 1

:have_python
rem ---- 3. Kiem tra tkinter ----
%PY% -c "import tkinter" >nul 2>nul
if errorlevel 1 (
  echo Python tren may thieu thanh phan tkinter.
  echo Hay cai lai Python tu https://www.python.org/downloads/ va giu muc "tcl/tk and IDLE".
  pause
  exit /b 1
)

rem ---- 4. Cai thu vien neu thieu ----
%PY% -c "import qrcode, PIL" >nul 2>nul
if not errorlevel 1 goto run_app

echo Dang cai thu vien lan dau (can mang internet)...
%PY% -m pip --version >nul 2>nul
if errorlevel 1 %PY% -m ensurepip --user >nul 2>nul
%PY% -m pip install --user --disable-pip-version-check -r requirements.txt
%PY% -c "import qrcode, PIL" >nul 2>nul
if not errorlevel 1 goto run_app
rem thu lai khong dung --user (vd. Python trong venv / may chan user site)
%PY% -m pip install --disable-pip-version-check -r requirements.txt
%PY% -c "import qrcode, PIL" >nul 2>nul
if not errorlevel 1 goto run_app
echo Cai thu vien that bai. Kiem tra ket noi mang roi chay lai.
pause
exit /b 1

:run_app
rem ---- 5. Chay ung dung ----
%PY% app.py
if errorlevel 1 (
  echo.
  echo Ung dung bi loi, xem thong bao phia tren.
  pause
)
exit /b 0

rem ------------------------------------------------------------
rem :try <lenh python>  -> dat PY neu lenh do la Python 3.9+ chay duoc
:try
%* -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
if not errorlevel 1 set PY=%*
exit /b 0
