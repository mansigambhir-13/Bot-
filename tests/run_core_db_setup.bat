@echo off
echo Setting up Core_db collections using Windows venv...
echo.

cd /d "%~dp0"

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Running Core_db setup script...
python scripts\setup_core_db_collections.py

echo.
echo Core_db setup completed!
pause