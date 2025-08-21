@echo off
echo Starting Clothing Try-On MCP Server...
echo ==========================================

REM Activate virtual environment and run the server
call venv\Scripts\activate.bat
python src\mcp\clothing_tryon_server.py

pause