@echo off
cd /d "%~dp0"
call venv\Scripts\activate
python db.py --reset
echo.
echo Abriendo http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000
python app.py
pause
