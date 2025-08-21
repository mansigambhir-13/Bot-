@echo off
echo ========================================
echo Populating Clothes Collection
echo ========================================
echo.

REM Activate virtual environment
call "%~dp0..\venv\Scripts\activate.bat"

REM Run the population script
python "%~dp0populate_clothes_collection.py"

echo.
echo ========================================
echo Done! Press any key to exit...
pause > nul