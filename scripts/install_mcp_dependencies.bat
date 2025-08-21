@echo off
echo Installing MCP Server Dependencies...
echo =====================================

REM Activate virtual environment if it exists
if exist "%~dp0..\venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call "%~dp0..\venv\Scripts\activate.bat"
) else (
    echo Warning: Virtual environment not found
)

echo.
echo Installing required packages...
echo.

REM Install each package separately to see which ones fail
pip install pymongo
pip install redis
pip install structlog
pip install httpx
pip install fal-client
pip install aioboto3
pip install pillow
pip install boto3
pip install mcp

echo.
echo =====================================
echo Installation complete!
echo.
echo Run "python scripts\debug_mcp_server.py" to test the server
pause