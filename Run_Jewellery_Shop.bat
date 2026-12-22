@echo off
setlocal
cd /d "%~dp0"
if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo Created .env. Enter your MySQL application-user password in that file.
    echo Run sql\setup.sql in MySQL Workbench before opening the app.
    start "" notepad ".env"
    echo After saving .env, close this window and run the launcher again.
    pause
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
    if errorlevel 1 goto :error
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :error
".venv\Scripts\python.exe" app.py --open-browser
if errorlevel 1 goto :error
exit /b 0
:error
echo Could not start the app. Read START_HERE.md and check the message above.
pause
exit /b 1
