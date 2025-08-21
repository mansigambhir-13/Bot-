#!/bin/bash
set -e

# Function to log messages
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

log "Starting Clothing Try-On Bot container..."

# Wait for dependencies to be ready
log "Waiting for dependencies..."

# Check MongoDB Atlas connection (non-blocking)
if [ -n "$MONGODB_URI" ]; then
    log "Checking MongoDB Atlas connection..."
    python3 -c "
import pymongo
import sys
import time
import os

uri = os.getenv('MONGODB_URI')
if uri and 'mongodb+srv://' in uri:
    try:
        client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=10000)
        client.server_info()
        print('MongoDB Atlas is ready')
    except Exception as e:
        print(f'MongoDB Atlas connection warning: {e}')
        print('Continuing anyway - connection will be retried by application')
else:
    print('MongoDB URI not configured or not Atlas connection')
" || {
        log "MongoDB connection check completed (will retry during app startup)"
    }
fi

# Wait for Redis
if [ -n "$REDIS_HOST" ]; then
    log "Checking Redis connection..."
    python3 -c "
import redis
import sys
import os

host = os.getenv('REDIS_HOST', 'localhost')
port = int(os.getenv('REDIS_PORT', 6379))
db = int(os.getenv('REDIS_DB', 0))

try:
    r = redis.Redis(host=host, port=port, db=db, socket_connect_timeout=5)
    r.ping()
    print('Redis is ready')
except Exception as e:
    print(f'Redis not ready: {e}')
    sys.exit(1)
" || {
        log "Redis connection failed, but continuing..."
    }
fi

# Create storage directory if it doesn't exist
mkdir -p /app/storage /app/logs

# Set proper permissions
chown -R appuser:appuser /app/storage /app/logs 2>/dev/null || true

log "Dependencies check completed. Starting application..."

# Execute the main command
exec "$@"
