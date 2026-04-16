@echo off
REM =====================================================
REM   WOLF HAND CONTROLLER - Quick Launcher
REM =====================================================
chcp 65001 >nul
title Wolf Hand Controller - Launcher

:MENU
cls
echo.
echo  ==========================================================
echo   🐺  WOLF HAND CONTROLLER  -  QUICK LAUNCHER
echo  ==========================================================
echo.
echo   [1]  Desktop Mode      (OpenCV + OSD Overlay)
echo   [2]  Web Mode          (Browser: http://127.0.0.1:5000)
echo   [3]  Desktop App       (WebView window)
echo   [4]  Tray Mode         (System tray - arkaplanda)
echo   [5]  Calibration       (Kamera / parmak kalibrasyon)
echo   [6]  Install requirements
echo   [7]  Build .exe
echo   [0]  Exit
echo.
echo  ==========================================================
set /p choice=   Secim:  

REM Sanal ortam varsa etkinlestir
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

if "%choice%"=="1" ( python main.py & pause & goto MENU )
if "%choice%"=="2" ( python app.py & pause & goto MENU )
if "%choice%"=="3" ( python launcher.py & pause & goto MENU )
if "%choice%"=="4" ( python tray_app.py & pause & goto MENU )
if "%choice%"=="5" ( python calibration.py & pause & goto MENU )
if "%choice%"=="6" ( pip install -r requirements.txt & pause & goto MENU )
if "%choice%"=="7" ( call build.bat & pause & goto MENU )
if "%choice%"=="0" ( exit )

goto MENU