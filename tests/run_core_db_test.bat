@echo off
echo Testing Core_db collections using Windows venv...
echo.

cd /d "%~dp0"

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Running test script...
python scripts\test_core_db_collections.py

echo.
echo Testing completed!
pause