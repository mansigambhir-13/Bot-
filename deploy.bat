@echo off
REM Deployment Script for Clothing Try-On Bot (Windows)

echo Starting deployment of Clothing Try-On Bot...

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker Desktop and try again.
    exit /b 1
)

REM Check if .env file exists
if not exist .env (
    echo Error: .env file not found. Please create it from .env.example
    echo Run: copy .env.example .env
    exit /b 1
)

REM Check which docker-compose command to use
where docker-compose >nul 2>&1
if errorlevel 1 (
    set COMPOSE_CMD=docker compose
) else (
    set COMPOSE_CMD=docker-compose
)

REM Check if default ports are in use
set USE_LOCAL_COMPOSE=false
netstat -an | findstr :27017 | findstr LISTENING >nul 2>&1
if not errorlevel 1 (
    set USE_LOCAL_COMPOSE=true
)
netstat -an | findstr :6379 | findstr LISTENING >nul 2>&1
if not errorlevel 1 (
    set USE_LOCAL_COMPOSE=true
)

if "%USE_LOCAL_COMPOSE%"=="true" (
    echo Default ports 27017 or 6379 are in use
    echo Using alternate port configuration...
)

REM Build images
echo Building Docker images...
if "%USE_LOCAL_COMPOSE%"=="true" (
    %COMPOSE_CMD% -f docker-compose.local.yml build --pull
) else (
    %COMPOSE_CMD% build --pull
)

REM Stop existing containers
echo Stopping existing containers...
if "%USE_LOCAL_COMPOSE%"=="true" (
    %COMPOSE_CMD% -f docker-compose.local.yml down
) else (
    %COMPOSE_CMD% down
)

REM Start services
echo Starting services...
if "%USE_LOCAL_COMPOSE%"=="true" (
    %COMPOSE_CMD% -f docker-compose.local.yml up -d
) else (
    %COMPOSE_CMD% up -d
)

REM Wait for services to be ready
echo Waiting for services to be ready...
timeout /t 10 /nobreak >nul

REM Check service status
echo Checking service status...
if "%USE_LOCAL_COMPOSE%"=="true" (
    %COMPOSE_CMD% -f docker-compose.local.yml ps
) else (
    %COMPOSE_CMD% ps
)

echo.
echo Deployment complete!
echo.
echo Service URLs:
if "%USE_LOCAL_COMPOSE%"=="true" (
    echo - WhatsApp Webhook: http://localhost:8000
    echo - Razorpay Webhook: http://localhost:8001
    echo - MongoDB: mongodb://localhost:27018
    echo - Redis: redis://localhost:6380
) else (
    echo - WhatsApp Webhook: http://localhost:8000
    echo - Razorpay Webhook: http://localhost:8001
    echo - MongoDB: mongodb://localhost:27017
    echo - Redis: redis://localhost:6379
)

echo.
echo To view logs:
if "%USE_LOCAL_COMPOSE%"=="true" (
    echo   %COMPOSE_CMD% -f docker-compose.local.yml logs -f
) else (
    echo   %COMPOSE_CMD% logs -f
)

echo.
echo To stop services:
if "%USE_LOCAL_COMPOSE%"=="true" (
    echo   %COMPOSE_CMD% -f docker-compose.local.yml down
) else (
    echo   %COMPOSE_CMD% down
)