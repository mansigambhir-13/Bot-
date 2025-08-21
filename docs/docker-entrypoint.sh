#!/bin/bash
set -e

echo "Starting Clothing Try-On Bot..."

# Wait for MongoDB
echo "Waiting for MongoDB..."
python -c "
import os
import time
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

uri = os.getenv('MONGODB_URI', 'mongodb://mongodb:27017')
while True:
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        print('MongoDB is ready!')
        break
    except ConnectionFailure:
        print('Waiting for MongoDB...')
        time.sleep(2)
"

# Wait for Redis
echo "Waiting for Redis..."
python -c "
import os
import time
import redis

host = os.getenv('REDIS_HOST', 'redis')
port = int(os.getenv('REDIS_PORT', 6379))
while True:
    try:
        r = redis.Redis(host=host, port=port, socket_connect_timeout=5)
        r.ping()
        print('Redis is ready!')
        break
    except:
        print('Waiting for Redis...')
        time.sleep(2)
"

# Run database initialization if needed
if [ "$1" = "init" ]; then
    echo "Initializing database..."
    python scripts/populate_clothes_simple.py
    shift
fi

# Execute the main command
exec "$@"