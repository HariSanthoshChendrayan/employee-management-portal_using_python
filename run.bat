@echo off
cd /d "%~dp0"
echo ===================================================
echo Starting Employee Management System (EMS)...
echo ===================================================
echo.
echo Opening browser: http://127.0.0.1:8000/
echo.
start http://127.0.0.1:8000/
python manage.py runserver 127.0.0.1:8000
pause
