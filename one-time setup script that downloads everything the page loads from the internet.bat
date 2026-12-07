@echo off & REM Hide the commands
cd /d "%~dp0" & REM Go to this folder
where python >nul 2>nul && (python make-offline.py) || (py make-offline.py) & REM Run the offline setup with python or py
pause & REM Keep the window open to read the result
