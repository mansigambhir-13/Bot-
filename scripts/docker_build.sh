#!/bin/bash
# Docker build script for Clothing Try-On Bot

set -e

echo "🐳 Building Clothing Try-On Bot Docker Images..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Check prerequisites
echo "Checking prerequisites..."

if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed"
    exit 1
fi
print_status "Docker found"

if ! command -v docker-compose &> /dev/null; then
    print_error "Docker Compose is not installed"
    exit 1
fi
print_status "Docker Compose found"

# Check if .env exists
if [ ! -f .env ]; then
    print_warning ".env file not found, copying from template..."
    cp .env.docker.example .env
    print_warning "Please edit .env with your API keys before running"
fi

# Build images
echo ""
echo "Building Docker images..."

# Build with BuildKit for better performance
export DOCKER_BUILDKIT=1
export COMPOSE_DOCKER_CLI_BUILD=1

# Pull base images first
echo "Pulling base images..."
docker-compose pull --quiet

# Build all services
echo "Building services..."
docker-compose build --parallel

# Tag images for easier reference
docker tag clothing-tryon-bot_main-app:latest clothing-bot:main
docker tag clothing-tryon-bot_mcp-server:latest clothing-bot:mcp
docker tag clothing-tryon-bot_razorpay-webhook:latest clothing-bot:webhook

print_status "All images built successfully!"

# Show built images
echo ""
echo "Built images:"
docker images | grep clothing-bot

# Instructions
echo ""
echo "Next steps:"
echo "1. Edit .env file with your API keys"
echo "2. Run 'make up' to start all services"
echo "3. Run 'make init' to populate sample data"
echo "4. Run 'make logs' to view logs"

echo ""
print_status "Build complete!"