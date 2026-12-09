@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

echo ============================================================
echo   BIM 4D/5D ^& Document AI Portal - Windows Server Installer
echo ============================================================
echo.

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Please right-click and choose "Run as Administrator".
    pause
    exit /b 1
)

set "SCRIPT_DIR=%~dp0scripts"

echo [Step 1] Running Windows Server preflight checks...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%\preflight.ps1"
if %errorlevel% neq 0 (
    echo [ERROR] Preflight checks failed. Review the messages above.
    pause
    exit /b %errorlevel%
)

echo.
echo [Step 2] Running production installer (directories, OCR/ONNX models, Docker, PostgreSQL)...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%\install.ps1" %*
if %errorlevel% neq 0 (
    echo [ERROR] Installation failed with exit code %errorlevel%.
    pause
    exit /b %errorlevel%
)

echo.
echo [DONE] BIM Portal installation finished successfully.
pause
endlocal
