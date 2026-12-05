@echo off & REM Hide the commands so only the server's output is shown
cd /d "%~dp0" & REM Go to the folder this .bat is in, so server.py is found
where python >nul 2>nul && (python server.py) || (py server.py) & REM Run with "python", or fall back to "py" if not found
pause & REM Keep the window open so you can read any errors
