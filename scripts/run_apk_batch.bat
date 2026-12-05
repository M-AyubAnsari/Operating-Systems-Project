@echo off
REM ====================================================================
REM  1-Click Real-APK 100-Trial Runner (For Rashad & Team Devices)
REM ====================================================================

set PATH=%~dp0..;%PATH%
cd /d "%~dp0.."

if not exist output mkdir output

echo ====================================================================
echo  REAL-APK ON-DEVICE PERSISTENCE EXPERIMENT
echo ====================================================================
echo.
set /p OPERATOR_NAME="Enter Operator Name (e.g. RASHAD or AYUB): "
set /p DEVICE_TAG="Enter Device Tag (e.g. GALAXY_A56 or GALAXY_A34): "
set /p OUT_FILE="Enter Output CSV filename (e.g. apk_runs_rashad_dev1.csv): "

echo.
echo [1/3] Checking connected Android device via ADB...
adb devices -l

echo.
echo [2/3] Installing CanaryApp.apk on connected device...
adb install -r CanaryApp.apk
if errorlevel 1 (
    echo [ERROR] Failed to install CanaryApp.apk!
    echo Make sure USB Debugging (and Install via USB on Xiaomi/Redmi) is enabled.
    pause
    exit /b 1
)

echo.
echo [3/3] Running 100-trial on-device persistence and forensic matrix...
apk_experiment_runner.exe --repeats 5 --operator %OPERATOR_NAME% --device-tag %DEVICE_TAG% --output output\%OUT_FILE%

echo.
echo ====================================================================
echo [DONE] Results saved to: output\%OUT_FILE%
echo ====================================================================
pause
