#!/bin/bash

# Deployment Script for Ubuntu Server
# This script deploys the Clothing Try-On Bot on Ubuntu with existing nginx

set -e

# Configuration
PROJECT_DIR="/opt/clothing-tryon-bot"
NGINX_SITE_NAME="clothing-bot"
DOMAIN_NAME="${DOMAIN_NAME:-your-domain.com}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Check if running as root or with sudo
if [[ $EUID -ne 0 ]]; then
   log_error "This script must be run as root or with sudo"
   exit 1
fi

# Check prerequisites
log_info "Checking prerequisites..."

# Check Docker
if ! command -v docker &> /dev/null; then
    log_error "Docker is not installed. Please install Docker first."
    exit 1
fi

# Check Docker Compose
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    log_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Check nginx
if ! command -v nginx &> /dev/null; then
    log_error "Nginx is not installed. Please install nginx first."
    exit 1
fi

# Determine docker-compose command
if command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker-compose"
else
    COMPOSE_CMD="docker compose"
fi

# Navigate to project directory
if [ ! -d "$PROJECT_DIR" ]; then
    log_error "Project directory $PROJECT_DIR does not exist"
    log_info "Please clone the repository to $PROJECT_DIR first"
    exit 1
fi

cd "$PROJECT_DIR"

# Check if .env file exists
if [ ! -f .env ]; then
    log_error ".env file not found in $PROJECT_DIR"
    log_info "Please create .env file from .env.example"
    exit 1
fi

# Pull latest changes (optional)
if [ "$1" == "--pull" ]; then
    log_info "Pulling latest changes from git..."
    git pull origin main
fi

# Build and deploy with Docker Compose
log_info "Building Docker images..."
$COMPOSE_CMD -f docker-compose.prod.yml build

log_info "Stopping existing containers..."
$COMPOSE_CMD -f docker-compose.prod.yml down

log_info "Starting services..."
$COMPOSE_CMD -f docker-compose.prod.yml up -d

# Wait for services to be ready
log_info "Waiting for services to be ready..."
sleep 15

# Check service status
log_info "Checking service status..."
$COMPOSE_CMD -f docker-compose.prod.yml ps

# Configure nginx if not already configured
NGINX_SITE_CONFIG="/etc/nginx/sites-available/$NGINX_SITE_NAME"

if [ ! -f "$NGINX_SITE_CONFIG" ]; then
    log_info "Setting up nginx configuration..."
    
    # Copy nginx config
    cp nginx-site.conf "$NGINX_SITE_CONFIG"
    
    # Update domain name in nginx config
    sed -i "s/your-domain.com/$DOMAIN_NAME/g" "$NGINX_SITE_CONFIG"
    
    # Enable site
    ln -sf "$NGINX_SITE_CONFIG" "/etc/nginx/sites-enabled/$NGINX_SITE_NAME"
    
    # Test nginx configuration
    if nginx -t; then
        log_info "Nginx configuration is valid"
        systemctl reload nginx
    else
        log_error "Nginx configuration is invalid"
        rm -f "/etc/nginx/sites-enabled/$NGINX_SITE_NAME"
        exit 1
    fi
else
    log_info "Nginx site already configured"
    # Just reload nginx
    nginx -t && systemctl reload nginx
fi

# Setup SSL with Let's Encrypt (optional)
if [ "$1" == "--ssl" ] && [ "$DOMAIN_NAME" != "your-domain.com" ]; then
    log_info "Setting up SSL with Let's Encrypt..."
    
    # Check if certbot is installed
    if ! command -v certbot &> /dev/null; then
        log_warning "Certbot is not installed. Installing..."
        apt-get update
        apt-get install -y certbot python3-certbot-nginx
    fi
    
    # Get SSL certificate
    certbot --nginx -d "$DOMAIN_NAME" --non-interactive --agree-tos -m "admin@$DOMAIN_NAME"
fi

# Health check
log_info "Running health checks..."

# Check WhatsApp webhook
if curl -f -s -o /dev/null -w "%{http_code}" http://localhost:8010/health | grep -q "200"; then
    log_info "✅ WhatsApp webhook is healthy"
else
    log_warning "⚠️  WhatsApp webhook health check failed"
fi

# Check Razorpay webhook
if curl -f -s -o /dev/null -w "%{http_code}" http://localhost:8011/health | grep -q "200"; then
    log_info "✅ Razorpay webhook is healthy"
else
    log_warning "⚠️  Razorpay webhook health check failed"
fi

# Cleanup old Docker images
log_info "Cleaning up old Docker images..."
docker image prune -f --filter "until=24h"

# Show summary
echo ""
log_info "🎉 Deployment complete!"
echo ""
echo "Service URLs (via nginx):"
echo "  - WhatsApp Webhook: https://$DOMAIN_NAME/webhook/whatsapp"
echo "  - Razorpay Webhook: https://$DOMAIN_NAME/webhook/razorpay"
echo "  - Health Check: https://$DOMAIN_NAME/health"
echo ""
echo "Internal ports:"
echo "  - WhatsApp service: localhost:8010"
echo "  - Razorpay service: localhost:8011"
echo ""
echo "To view logs:"
echo "  $COMPOSE_CMD -f docker-compose.prod.yml logs -f"
echo ""
echo "To stop services:"
echo "  $COMPOSE_CMD -f docker-compose.prod.yml down"
echo ""

# Setup log rotation (optional)
if [ ! -f "/etc/logrotate.d/clothing-bot" ]; then
    log_info "Setting up log rotation..."
    cat > /etc/logrotate.d/clothing-bot << EOL
$PROJECT_DIR/logs/*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    sharedscripts
    postrotate
        docker-compose -f $PROJECT_DIR/docker-compose.prod.yml kill -s USR1 main-app razorpay-webhook
    endscript
}
EOL
fi