@echo off
cd /d "%~dp0"

set "PY="
py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if not defined PY (
  python -c "import sys" >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo Chua tim thay Python 3 tren may.
  echo Hay tai va cai tai https://www.python.org/downloads/
  echo Khi cai, nho tick o "Add python.exe to PATH" va giu muc "tcl/tk and IDLE".
  pause
  exit /b 1
)

%PY% -c "import tkinter" >nul 2>nul
if errorlevel 1 (
  echo Python cua ban thieu thanh phan tkinter.
  echo Hay cai lai Python va giu muc "tcl/tk and IDLE".
  pause
  exit /b 1
)

%PY% -c "import qrcode, PIL" >nul 2>nul
if errorlevel 1 (
  echo Dang cai thu vien lan dau ^(can mang internet^)...
  %PY% -m pip install --user -r requirements.txt
  if errorlevel 1 (
    echo Cai thu vien that bai. Kiem tra ket noi mang roi chay lai.
    pause
    exit /b 1
  )
)

%PY% app.py
if errorlevel 1 pause
