#!/bin/bash

# Deployment Script for Clothing Try-On Bot
# This script deploys the application using Docker Compose

set -e

echo "🚀 Starting deployment of Clothing Try-On Bot..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found. Please create it from .env.example"
    echo "Run: cp .env.example .env"
    exit 1
fi

# Determine which docker-compose command to use
if ! command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker compose"
else
    COMPOSE_CMD="docker-compose"
fi

# Check if default ports are in use
USE_LOCAL_COMPOSE=false
if lsof -Pi :27017 -sTCP:LISTEN -t >/dev/null 2>&1 || lsof -Pi :6379 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠️  Default ports (27017 or 6379) are in use"
    echo "Using alternate port configuration..."
    USE_LOCAL_COMPOSE=true
fi

# Build images
echo "📦 Building Docker images..."
if [ "$USE_LOCAL_COMPOSE" = true ]; then
    $COMPOSE_CMD -f docker-compose.local.yml build --pull
else
    $COMPOSE_CMD build --pull
fi

# Stop existing containers
echo "🛑 Stopping existing containers..."
if [ "$USE_LOCAL_COMPOSE" = true ]; then
    $COMPOSE_CMD -f docker-compose.local.yml down
else
    $COMPOSE_CMD down
fi

# Start services
echo "🚀 Starting services..."
if [ "$USE_LOCAL_COMPOSE" = true ]; then
    $COMPOSE_CMD -f docker-compose.local.yml up -d
else
    $COMPOSE_CMD up -d
fi

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check service status
echo "✅ Checking service status..."
if [ "$USE_LOCAL_COMPOSE" = true ]; then
    $COMPOSE_CMD -f docker-compose.local.yml ps
else
    $COMPOSE_CMD ps
fi

echo ""
echo "🎉 Deployment complete!"
echo ""
echo "Service URLs:"
if [ "$USE_LOCAL_COMPOSE" = true ]; then
    echo "- WhatsApp Webhook: http://localhost:8000"
    echo "- Razorpay Webhook: http://localhost:8001"
    echo "- MongoDB: mongodb://localhost:27018"
    echo "- Redis: redis://localhost:6380"
else
    echo "- WhatsApp Webhook: http://localhost:8000"
    echo "- Razorpay Webhook: http://localhost:8001"
    echo "- MongoDB: mongodb://localhost:27017"
    echo "- Redis: redis://localhost:6379"
fi

echo ""
echo "To view logs:"
if [ "$USE_LOCAL_COMPOSE" = true ]; then
    echo "  $COMPOSE_CMD -f docker-compose.local.yml logs -f"
else
    echo "  $COMPOSE_CMD logs -f"
fi

echo ""
echo "To stop services:"
if [ "$USE_LOCAL_COMPOSE" = true ]; then
    echo "  $COMPOSE_CMD -f docker-compose.local.yml down"
else
    echo "  $COMPOSE_CMD down"
fi