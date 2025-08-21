@echo off
REM Docker Build Script for Clothing Try-On Bot (Windows)

echo Building Clothing Try-On Bot with Docker...

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker Desktop.
    exit /b 1
)

REM Check if docker-compose is available
where docker-compose >nul 2>&1
if errorlevel 1 (
    echo Using 'docker compose' (Docker Compose V2)
    set COMPOSE_CMD=docker compose
) else (
    echo Using 'docker-compose' (Docker Compose V1)
    set COMPOSE_CMD=docker-compose
)

REM Create .env file if it doesn't exist
if not exist .env (
    echo Creating .env file from .env.example...
    copy .env.example .env
    echo Please update .env with your actual credentials before running the services.
)

REM Build all services
echo Building all services...
%COMPOSE_CMD% build --no-cache

echo.
echo Build completed successfully!
echo.
echo To start the services, run:
echo   %COMPOSE_CMD% up -d
echo.
echo To view logs:
echo   %COMPOSE_CMD% logs -f
echo.
echo To stop services:
echo   %COMPOSE_CMD% down