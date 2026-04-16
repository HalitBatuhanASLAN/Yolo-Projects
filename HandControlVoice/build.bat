@echo off
chcp 65001 >nul
title Wolf Hand Controller - Build

echo.
echo  ==========================================================
echo   🐺  BUILDING WOLF HAND CONTROLLER .EXE
echo  ==========================================================
echo.

REM Sanal ortam
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
) else (
    echo [UYARI] venv bulunamadi. Sistem Python'u kullanilacak.
)

REM Eski build artıklarını temizle
if exist "build"   rmdir /s /q build
if exist "dist"    rmdir /s /q dist

echo [1/2] PyInstaller calistiriliyor...
pyinstaller launcher.spec --noconfirm --clean

if %errorlevel% neq 0 (
    echo.
    echo ❌ BUILD BASARISIZ.
    pause
    exit /b 1
)

echo.
echo [2/2] templates klasoru kopyalaniyor...
if exist "templates" (
    xcopy /E /I /Y templates "dist\templates" >nul
)

echo.
echo  ==========================================================
echo   ✅ BUILD TAMAMLANDI!
echo   Cikti:  dist\WolfHandController.exe
echo  ==========================================================
echo.
pause