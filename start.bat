@echo off
echo Starting IG Parser Pro...
python main.py
if %errorlevel% neq 0 (
    echo Error occurred. Press any key to exit.
    pause
)
