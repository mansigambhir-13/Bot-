@echo off
REM Docker Run Script for Clothing Try-On Bot (Windows)

echo Starting Clothing Try-On Bot with Docker...

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker Desktop.
    exit /b 1
)

REM Check if docker-compose is available
where docker-compose >nul 2>&1
if errorlevel 1 (
    set COMPOSE_CMD=docker compose
) else (
    set COMPOSE_CMD=docker-compose
)

REM Check if .env file exists
if not exist .env (
    echo Error: .env file not found. Please create it from .env.example
    exit /b 1
)

REM Start services
echo Starting all services...
%COMPOSE_CMD% up -d

REM Check if services started successfully
if errorlevel 1 (
    echo Error starting services. Check the logs with:
    echo   %COMPOSE_CMD% logs
    exit /b 1
)

echo.
echo Services started successfully!
echo.
echo Service URLs:
echo   WhatsApp Webhook: http://localhost:8000
echo   Razorpay Webhook: http://localhost:8001
echo   MongoDB: mongodb://localhost:27017
echo   Redis: redis://localhost:6379
echo.
echo To view logs:
echo   %COMPOSE_CMD% logs -f
echo.
echo To view specific service logs:
echo   %COMPOSE_CMD% logs -f main-app
echo   %COMPOSE_CMD% logs -f razorpay-webhook
echo   %COMPOSE_CMD% logs -f mcp-server
echo   %COMPOSE_CMD% logs -f razorpay-mcp
echo.
echo To stop all services:
echo   %COMPOSE_CMD% down