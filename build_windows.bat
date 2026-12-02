@echo off
setlocal
cd /d "%~dp0"
echo Installing build requirements...
py -m pip install --upgrade pip
py -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto failed
echo Building portable Windows application...
py -m PyInstaller --noconfirm --clean --name Inventory --onedir --collect-all flask --collect-all jinja2 --collect-all werkzeug --add-data "templates;templates" --add-data "static;static" app.py
if errorlevel 1 goto failed
if not exist "dist\Inventory\data" mkdir "dist\Inventory\data"
copy /Y "data\*.csv" "dist\Inventory\data\" >nul
echo.
echo BUILD SUCCESSFUL.
echo Distribute the COMPLETE dist\Inventory folder, not only Inventory.exe.
echo Keep the data folder beside Inventory.exe when transferring existing records.
pause
exit /b 0
:failed
echo BUILD FAILED. Review the error above.
pause
exit /b 1
