@echo off
REM Run Razorpay MCP Server
REM This script launches the Razorpay MCP server using Docker

echo ========================================
echo Razorpay MCP Server Launcher
echo ========================================

REM Check if virtual environment exists
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo Virtual environment not found. Running with system Python...
)

REM Run the Python script
echo Starting Razorpay MCP server...
python scripts\run_razorpay_mcp_server.py

REM Check exit code
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Razorpay MCP server failed to start
    echo Please check the error messages above
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo Razorpay MCP server stopped
pause