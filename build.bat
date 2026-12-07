@echo off
setlocal
cd /d "%~dp0"
rem Dong goi genQR thanh 1 file exe: release\genQR.exe
rem Can Python 3.9+ (py hoac python) tren may build.

set "PY=py -3"
%PY% -c "import sys" >nul 2>nul || set "PY=python"

%PY% -m pip install --disable-pip-version-check -q -r requirements.txt pyinstaller || goto fail
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name genQR --exclude-module numpy ^
  --distpath release --workpath build --specpath build app.py || goto fail

echo.
echo Xong: release\genQR.exe
pause
exit /b 0

:fail
echo Build that bai.
pause
exit /b 1
