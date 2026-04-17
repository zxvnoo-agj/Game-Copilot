@echo off
chcp 65001 >nul
echo.
echo ====================================
echo User Story 1 - Test Runner
echo ====================================
echo.
echo Choose test type:
echo 1. Quick Validation (all checks)
echo 2. Unit Tests only
echo 3. Integration Tests only
echo 4. Manual Test Checklist
echo 5. Backend Server + Test
echo.
set /p choice="Enter choice (1-5): "

if "%choice%"=="1" goto quick
if "%choice%"=="2" goto unit
if "%choice%"=="3" goto integration
if "%choice%"=="4" goto manual
if "%choice%"=="5" goto server
goto end

:quick
echo.
echo Running Quick Validation...
cd /d "%~dp0\.."
python scripts\validate_us1.py
pause
goto end

:unit
echo.
echo Running Unit Tests...
cd /d "%~dp0\..\backend"
python -m pytest tests\unit\ -v
pause
goto end

:integration
echo.
echo Running Integration Tests...
cd /d "%~dp0\..\backend"
python -m pytest tests\integration\ -v
pause
goto end

:manual
echo.
echo Opening Manual Test Checklist...
cd /d "%~dp0\..\backend\tests"
start notepad MANUAL_TEST_CHECKLIST.md
goto end

:server
echo.
echo Starting Backend Server...
cd /d "%~dp0\..\backend"
start cmd /k "python -m src.main"
echo.
echo Waiting for server to start...
timeout /t 3 >nul
echo Running Quick Validation...
cd /d "%~dp0\.."
python scripts\validate_us1.py
pause
goto end

:end
echo.
echo Done!
