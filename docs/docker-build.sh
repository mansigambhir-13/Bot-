#!/bin/bash

# Docker Build Script for Clothing Try-On Bot

set -e

echo "Building Clothing Try-On Bot with Docker..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Error: Docker is not running. Please start Docker Desktop and ensure WSL integration is enabled."
    echo "Visit https://docs.docker.com/desktop/wsl/ for setup instructions."
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "Using 'docker compose' (Docker Compose V2)"
    COMPOSE_CMD="docker compose"
else
    echo "Using 'docker-compose' (Docker Compose V1)"
    COMPOSE_CMD="docker-compose"
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "Please update .env with your actual credentials before running the services."
fi

# Build all services
echo "Building all services..."
$COMPOSE_CMD build --no-cache

echo "Build completed successfully!"
echo ""
echo "To start the services, run:"
echo "  $COMPOSE_CMD up -d"
echo ""
echo "To view logs:"
echo "  $COMPOSE_CMD logs -f"
echo ""
echo "To stop services:"
echo "  $COMPOSE_CMD down"