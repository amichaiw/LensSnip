@echo off
echo ===================================
echo  LensSnip Build Script
echo ===================================
echo.

echo [1/2] Installing dependencies...
py -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo ERROR: Failed to install dependencies.
    pause
    exit /b 1
)
echo.

echo [2/2] Building LensSnip.exe...
py -m PyInstaller lenssnip.spec --clean --noconfirm
if errorlevel 1 (
    echo ERROR: PyInstaller build failed.
    pause
    exit /b 1
)

echo.
echo ===================================
echo  Build complete!
echo  Output: dist\LensSnip.exe
echo ===================================
pause
