#!/bin/bash

# Docker Run Script for Clothing Try-On Bot

set -e

echo "Starting Clothing Try-On Bot with Docker..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Error: Docker is not running. Please start Docker Desktop and ensure WSL integration is enabled."
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker compose"
else
    COMPOSE_CMD="docker-compose"
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Error: .env file not found. Please create it from .env.example"
    exit 1
fi

# Start services
echo "Starting all services..."
$COMPOSE_CMD up -d

# Check if services started successfully
if [ $? -ne 0 ]; then
    echo "Error starting services. Check the logs with:"
    echo "  $COMPOSE_CMD logs"
    exit 1
fi

echo ""
echo "Services started successfully!"
echo ""
echo "Service URLs:"
echo "  WhatsApp Webhook: http://localhost:8000"
echo "  Razorpay Webhook: http://localhost:8001"
echo "  MongoDB: mongodb://localhost:27017"
echo "  Redis: redis://localhost:6379"
echo ""
echo "To view logs:"
echo "  $COMPOSE_CMD logs -f"
echo ""
echo "To view specific service logs:"
echo "  $COMPOSE_CMD logs -f main-app"
echo "  $COMPOSE_CMD logs -f razorpay-webhook"
echo "  $COMPOSE_CMD logs -f mcp-server"
echo "  $COMPOSE_CMD logs -f razorpay-mcp"
echo ""
echo "To stop all services:"
echo "  $COMPOSE_CMD down"