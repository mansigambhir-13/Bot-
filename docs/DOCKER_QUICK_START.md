# 🚀 Docker Quick Start Guide

## Prerequisites
1. **Docker Desktop** must be running on Windows
2. **WSL 2 integration** must be enabled in Docker Desktop settings
3. Open a **Windows Terminal** or **Command Prompt** (not WSL)

## Step-by-Step Instructions

### 1. Open Windows Terminal/Command Prompt
```cmd
cd C:\Users\shiva\Desktop\Coustomer connect\clothing-tryon-bot
```

### 2. Build Docker Images
```cmd
docker-compose build
```
This will take 5-10 minutes the first time.

### 3. Start All Services
```cmd
docker-compose up -d
```

### 4. Check Services Status
```cmd
docker-compose ps
```
All services should show as "Up".

### 5. View Logs
```cmd
docker-compose logs -f
```
Press Ctrl+C to stop viewing logs.

### 6. Initialize Sample Data (Optional)
```cmd
docker-compose exec main-app python scripts/populate_clothes_simple.py
```

## 🔗 Access Points

- **WhatsApp Webhook**: http://localhost:8000
- **Razorpay Webhook**: http://localhost:8001
- **MongoDB**: localhost:27017
- **Redis**: localhost:6379

## 📱 Testing the Bot

1. **Configure Twilio Webhook**:
   - Go to Twilio Console
   - Set webhook URL to: `http://your-ngrok-url:8000/webhook/twilio`

2. **Send WhatsApp Message**:
   - Send "Hi" to your Twilio WhatsApp number
   - The bot should respond

## 🛠️ Common Commands

### View specific service logs:
```cmd
docker-compose logs -f main-app
docker-compose logs -f mongodb
docker-compose logs -f redis
```

### Restart a service:
```cmd
docker-compose restart main-app
```

### Stop all services:
```cmd
docker-compose down
```

### Stop and remove everything:
```cmd
docker-compose down -v
```

## 🐛 Troubleshooting

### "Cannot connect to Docker daemon"
- Make sure Docker Desktop is running
- Enable WSL 2 integration in Docker Desktop settings

### "Port already in use"
- Check if MongoDB or Redis is already running locally
- Stop local services or change ports in docker-compose.yml

### "Module not found" errors
- Rebuild the images: `docker-compose build --no-cache`

### MongoDB connection issues
- Wait 30 seconds after starting for MongoDB to initialize
- Check logs: `docker-compose logs mongodb`

## 🔄 Development Workflow

1. **Make code changes**
2. **Restart the service**:
   ```cmd
   docker-compose restart main-app
   ```
3. **View logs** to see changes:
   ```cmd
   docker-compose logs -f main-app
   ```

## 📝 Environment Variables

The `.env` file has been configured for Docker with:
- MongoDB using Docker service name: `mongodb`
- Redis using Docker service name: `redis`

To use your cloud MongoDB instead:
1. Edit `.env`
2. Change `MONGODB_URI` back to your cloud URL
3. Restart services

## 🚨 Important Notes

1. **First run** may take time as Docker downloads base images
2. **MongoDB** stores data in Docker volumes (persists between restarts)
3. **Logs** are stored in `./logs` directory
4. **Storage** for images is in `./storage` directory

## Need Help?

Check the full logs:
```cmd
docker-compose logs --tail=100
```

Or open an interactive shell:
```cmd
docker-compose exec main-app bash
```