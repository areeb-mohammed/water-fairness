@echo off
setlocal
cd /d "%~dp0"
if not exist "run_demo.py" (
    echo Extract the entire ZIP before starting Water Fairness.
    pause
    exit /b 1
)
py -3.11 -V >nul 2>&1
if not errorlevel 1 (
    py -3.11 run_demo.py %*
) else (
    python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
    if errorlevel 1 (
        echo Install Python 3.11 from https://www.python.org/downloads/ then run this launcher again.
        pause
        exit /b 1
    )
    python run_demo.py %*
)
if errorlevel 1 (
    echo Startup failed. Check the error above and your internet connection for first-time setup.
    pause
    exit /b 1
)
