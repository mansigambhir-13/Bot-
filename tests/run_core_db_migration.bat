@echo off
echo Migrating data from Client_db to Core_db using Windows venv...
echo.

cd /d "%~dp0"

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Running migration script...
python scripts\migrate_client_to_core_db.py

echo.
echo Migration completed!
pause