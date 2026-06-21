@echo off
setlocal
title Resume Analyzer Launcher

pushd "%~dp0resume_analyzer"
if errorlevel 1 (
    echo Could not find the resume_analyzer folder next to this launcher.
    pause
    exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found on PATH. Install Python 3.10 or newer, then run this launcher again.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo Failed to create the virtual environment.
        pause
        exit /b 1
    )
)

echo Installing or updating dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Dependency installation failed. Check the messages above.
    pause
    exit /b 1
)

echo.
echo Starting Resume Analyzer...
echo Open http://localhost:8501 if your browser does not open automatically.
echo Press Ctrl+C in this window to stop the app.
echo.
".venv\Scripts\python.exe" -m streamlit run app.py

popd
endlocal
