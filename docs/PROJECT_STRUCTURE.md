# Project Structure & Organization

## 📁 Directory Structure

```
clothing-tryon-bot/
├── 📂 src/                        # Source code
│   ├── 📂 core/                   # Core functionality
│   │   ├── session_manager.py     # Redis session management
│   │   └── prompts/               # AI prompts
│   ├── 📂 mcp/                    # Model Context Protocol servers
│   │   ├── clothing_tryon_server.py
│   │   ├── clothing_mcp_client.py
│   │   ├── mcp_server_manager.py
│   │   ├── mcp_client_pool.py
│   │   └── razorpay-mcp-server/  # Go-based Razorpay MCP
│   ├── 📂 models/                 # Database models
│   │   ├── database.py
│   │   └── mongodb_wrapper.py
│   ├── 📂 services/               # Business services
│   │   ├── tryon_service.py
│   │   ├── image_service.py
│   │   └── razorpay_service.py
│   └── 📂 webhook/                # Webhook servers
│       ├── twilio_webhook.py      # WhatsApp webhook
│       └── razorpay_webhook.py    # Payment webhook
│
├── 📂 scripts/                    # Utility scripts
│   ├── populate_clothes_simple.py # Add sample data
│   ├── start_bot.py               # Start all services
│   └── archived/                  # Old/unused scripts
│
├── 📂 tests/                      # Test files
│   ├── test_clothes_tool.py
│   ├── test_tryon.py
│   └── test_payment_first_flow.py
│
├── 📂 docs/                       # Documentation
│   ├── DOCKER_README.md           # Docker setup guide
│   ├── docker-build.bat/sh        # Build scripts
│   ├── docker-run.bat/sh          # Run scripts
│   └── *.md                       # Other docs
│
├── 📂 cloths_image/               # Sample clothing images
├── 📂 storage/                    # Local file storage
├── 📂 logs/                       # Application logs
├── 📂 archive/                    # Archived files
├── 📂 miscellaneous/              # Other files
│
├── 📄 docker-compose.yml          # Main Docker config
├── 📄 docker-compose.local.yml    # Alternate ports
├── 📄 Dockerfile                  # Main app container
├── 📄 Dockerfile.mcp              # MCP server container
├── 📄 Dockerfile.webhook          # Razorpay webhook container
├── 📄 requirements.txt            # Python dependencies
├── 📄 requirements-docker.txt     # Docker dependencies
├── 📄 requirements_razorpay.txt   # Razorpay dependencies
├── 📄 .env.example                # Environment template
├── 📄 README.md                   # Project documentation
└── 📄 Makefile                    # Build automation
```

## 🔑 Key Components

### 1. **WhatsApp Bot** (`src/webhook/twilio_webhook.py`)
- Receives messages via Twilio webhook
- Processes text and images
- Manages conversation flow

### 2. **MCP Servers**
- **Clothing MCP** (`src/mcp/clothing_tryon_server.py`)
  - Handles clothing catalog
  - Virtual try-on processing
  - Order management
- **Razorpay MCP** (`src/mcp/razorpay-mcp-server/`)
  - Payment link creation
  - Payment status checking
  - Refund processing

### 3. **Payment Flow** (`src/webhook/razorpay_webhook.py`)
- Receives payment confirmations
- Triggers order placement
- Updates order status

### 4. **Session Management** (`src/core/session_manager.py`)
- Redis-based sessions
- 24-hour expiration
- Stores user context and cart

### 5. **Database Models** (`src/models/`)
- MongoDB collections:
  - `cloths_collection_clothes` - Clothing catalog
  - `users` - User profiles
  - `orders` - Order records
  - `sessions` - Session data

## 🐳 Docker Services

1. **main-app** - WhatsApp webhook server (port 8000)
2. **razorpay-webhook** - Payment webhook (port 8001)
3. **mcp-server** - Clothing MCP server
4. **razorpay-mcp** - Razorpay MCP server
5. **mongodb** - Database (port 27017/27018)
6. **redis** - Session store (port 6379/6380)

## 📝 Environment Variables

### Required
- `AZURE_OPENAI_*` - AI configuration
- `MONGODB_URI` - Database connection
- `REDIS_*` - Session store
- `TWILIO_*` - WhatsApp integration
- `RAZORPAY_*` - Payment processing

### Optional
- `FAL_KEY` - Virtual try-on API
- `E2E_*` - Cloud storage

## 🚀 Quick Commands

```bash
# Build everything
./docker-build.bat  # Windows
./docker-build.sh   # Linux/Mac

# Start services
./docker-run.bat    # Windows
./docker-run.sh     # Linux/Mac

# View logs
docker-compose logs -f

# Stop everything
docker-compose down
```

## 📦 Order Flow

1. User browses catalog → Bot shows items
2. User selects item → Bot collects details
3. Bot creates payment link → Sends to user
4. User pays → Razorpay webhook triggered
5. Webhook confirms → Order placed in DB
6. User notified → Order complete

## 🔧 Development Tips

- Use `docker-compose.local.yml` if ports conflict
- Check logs with `docker-compose logs -f [service]`
- MongoDB data persists in Docker volumes
- Redis sessions expire after 24 hours
- All images stored locally in `storage/`

## 📚 Documentation

- `README.md` - Main project overview
- `docs/DOCKER_README.md` - Docker setup details
- `docs/PAYMENT_FIRST_FLOW_GUIDE.md` - Payment integration
- `docs/RAZORPAY_INTEGRATION_GUIDE.md` - Razorpay setup