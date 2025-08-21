# Docker Setup for Clothing Try-On Bot

This guide explains how to run the Clothing Try-On Bot using Docker.

## Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- At least 4GB of available RAM

## Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd clothing-tryon-bot

# Copy environment template
cp .env.docker.example .env

# Edit .env with your API keys and credentials
nano .env
```

### 2. Build and Run

```bash
# Build all images
make build

# Start all services
make up

# Initialize with sample data
make init

# View logs
make logs
```

## Architecture

The Docker setup includes the following services:

1. **mongodb** - Database for storing users, orders, and clothing data
2. **redis** - Session storage and caching
3. **main-app** - WhatsApp webhook server (port 8000)
4. **mcp-server** - MCP clothing server (stdio mode)
5. **razorpay-mcp** - Razorpay MCP server (stdio mode)
6. **razorpay-webhook** - Razorpay webhook server (port 8001)

## Service Communication

```
WhatsApp → Twilio → main-app:8000 → mcp-server (stdio)
                                  ↓
                              mongodb/redis
                                  ↓
Razorpay → razorpay-webhook:8001 → Orders API
```

## Common Commands

### Development

```bash
# Start in development mode with live reload
docker-compose up

# Rebuild after code changes
make dev-build

# Open shell in container
make shell

# Run tests
make test
```

### Production

```bash
# Start in production mode
make prod-up

# Stop production services
make prod-down

# View production logs
docker-compose -f docker-compose.yml -f docker-compose.prod.yml logs -f
```

### Database Operations

```bash
# Open MongoDB shell
make db-shell

# Open Redis CLI
make redis-cli

# Backup MongoDB
make backup-db

# Backup Redis
make backup-redis
```

## Environment Variables

### Required Variables

- `OPENAI_API_KEY` - OpenAI API key for conversational AI
- `TWILIO_ACCOUNT_SID` - Twilio account SID
- `TWILIO_AUTH_TOKEN` - Twilio auth token
- `FAL_KEY` - fal.ai API key for virtual try-on

### Optional Variables

- `RAZORPAY_KEY_ID` - Razorpay key for payments
- `RAZORPAY_KEY_SECRET` - Razorpay secret
- `E2E_ACCESS_KEY_ID` - E2E storage access key
- `E2E_SECRET_ACCESS_KEY` - E2E storage secret

## Troubleshooting

### Container won't start

```bash
# Check logs
docker-compose logs main-app

# Verify services are healthy
docker-compose ps
```

### MongoDB connection issues

```bash
# Check MongoDB is running
docker-compose exec mongodb mongosh --eval "db.adminCommand('ping')"

# Verify connection string
echo $MONGODB_URI
```

### Redis connection issues

```bash
# Check Redis is running
docker-compose exec redis redis-cli ping
```

### MCP server issues

```bash
# Check MCP server logs
docker-compose logs mcp-server

# Restart MCP server
docker-compose restart mcp-server
```

## Production Deployment

### 1. SSL/TLS Setup

```bash
# Create SSL directory
mkdir -p nginx/ssl

# Copy your SSL certificates
cp /path/to/cert.pem nginx/ssl/
cp /path/to/key.pem nginx/ssl/

# Update nginx.conf with your domain
```

### 2. Security Hardening

```bash
# Use strong passwords in .env
MONGO_ROOT_PASSWORD=<strong-password>
REDIS_PASSWORD=<strong-password>

# Run with production compose
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### 3. Monitoring

```bash
# Set up Docker logging
docker-compose logs -f --tail=100

# Monitor resource usage
docker stats
```

## Backup and Restore

### Backup

```bash
# Full backup
make backup-db
make backup-redis

# Automated daily backup (add to crontab)
0 2 * * * cd /path/to/project && make backup-db && make backup-redis
```

### Restore

```bash
# Restore MongoDB
docker cp backup-mongodb-20240101-120000 clothing-bot-mongodb:/data/restore
docker-compose exec mongodb mongorestore /data/restore

# Restore Redis
docker cp backup-redis-20240101-120000.rdb clothing-bot-redis:/data/dump.rdb
docker-compose restart redis
```

## Scaling

### Horizontal Scaling

```bash
# Scale main app instances
docker-compose up -d --scale main-app=3

# Add load balancer in nginx.conf
upstream main_app {
    server main-app:8000;
    server main-app_2:8000;
    server main-app_3:8000;
}
```

### Resource Limits

Add to docker-compose.yml:

```yaml
services:
  main-app:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

## Maintenance

### Update Images

```bash
# Pull latest base images
docker-compose pull

# Rebuild with new dependencies
make build
```

### Clean Up

```bash
# Remove unused images
docker image prune -a

# Remove all containers and volumes
make clean
```

## Known Issues

1. **MCP Server stdio mode**: MCP servers run in stdio mode which requires special handling in Docker. The current setup uses stdin_open and tty flags.

2. **Volume permissions**: On some systems, you may need to adjust volume permissions:
   ```bash
   sudo chown -R 1000:1000 ./storage ./logs
   ```

3. **Memory usage**: MongoDB and Redis can consume significant memory. Adjust Docker Desktop memory allocation if needed.

## Support

For issues specific to Docker setup:
1. Check service logs: `make logs`
2. Verify environment variables: `docker-compose config`
3. Test individual services: `docker-compose up mongodb`

For application issues, refer to the main README.md.