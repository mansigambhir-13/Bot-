# 👗 Clothing Try-On WhatsApp Bot

A WhatsApp-based virtual clothing try-on system that allows users to browse clothes, virtually try them on using their photos, and place orders - all through WhatsApp!

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![MCP](https://img.shields.io/badge/MCP-Protocol-green.svg)
![WhatsApp](https://img.shields.io/badge/WhatsApp-Twilio-brightgreen.svg)
![MongoDB](https://img.shields.io/badge/MongoDB-Database-green.svg)
![Redis](https://img.shields.io/badge/Redis-Session-red.svg)
![Razorpay](https://img.shields.io/badge/Razorpay-Payments-blue.svg)
![Docker](https://img.shields.io/badge/Docker-Containerized-blue.svg)

## ✨ Features

- 🛍️ **Browse Clothing Catalog** - Search and filter by category, size, color, and price
- 👗 **Virtual Try-On** - Upload your photo and see how clothes look on you
- 📱 **WhatsApp Integration** - Natural conversation through WhatsApp via Twilio
- 🤖 **AI-Powered Conversations** - Intelligent responses using Azure OpenAI
- 💾 **Session Management** - Redis-based state tracking for seamless conversations
- 📊 **Data Persistence** - MongoDB for user profiles, orders, and clothing catalog
- 🖼️ **Image Storage** - Local storage with S3-compatible service support
- 💳 **Payment Integration** - Secure payments via Razorpay with webhook confirmation
- 📦 **Order Management** - Complete order flow from selection to payment confirmation
- 🐳 **Docker Support** - Fully containerized application for easy deployment

## 🏗️ Architecture Overview

```mermaid
graph TD
    A[WhatsApp User] -->|Twilio| B[Webhook Server]
    B --> C[MCP Client Pool]
    C --> D[Azure OpenAI]
    C --> E[MCP Clothing Server]
    C --> J[MCP Razorpay Server]
    E --> F[MongoDB]
    E --> G[Redis Sessions]
    E --> H[fal.ai Try-On API]
    E --> I[Image Storage]
    J --> K[Razorpay API]
    K -->|Webhook| L[Razorpay Webhook Server]
    L --> F
```

## 📋 Prerequisites

Before you begin, ensure you have:

- **Python 3.11+** installed
- **MongoDB** running locally or remotely
- **Redis** server installed
- **Twilio Account** with WhatsApp sandbox configured
- **Azure OpenAI** API access
- **fal.ai API Key** for virtual try-on (optional - will use mock mode without it)
- **Razorpay Account** with API keys for payment processing
- **Docker & Docker Compose** (recommended for deployment)

## 🚀 Quick Start

### 🐳 Using Docker (Recommended)

```bash
# Clone and setup
git clone <repository-url>
cd clothing-tryon-bot

# Copy environment file
cp .env.example .env
# Edit .env with your API keys

# Build all services
./docker-build.bat  # Windows
./docker-build.sh   # Linux/Mac

# Start all services
./docker-run.bat    # Windows
./docker-run.sh     # Linux/Mac

# Or use docker-compose directly
docker-compose up -d

# If ports conflict, use alternate ports:
docker-compose -f docker-compose.local.yml up -d
```

For detailed Docker instructions, see [docs/DOCKER_README.md](docs/DOCKER_README.md).

### 💻 Manual Setup

#### 1️⃣ Clone & Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/clothing-tryon-bot.git
cd clothing-tryon-bot

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2️⃣ Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your credentials
# Required variables:
# - AZURE_OPENAI_ENDPOINT
# - OPENAI_API_KEY
# - AZURE_OPENAI_DEPLOYMENT
# - MONGODB_URI
# - TWILIO_ACCOUNT_SID
# - TWILIO_AUTH_TOKEN
# - TWILIO_WHATSAPP_NUMBER
# - FAL_KEY (optional for try-on)
```

### 3️⃣ Configure Services

```bash
# Required environment variables:
# - AZURE_OPENAI_ENDPOINT
# - OPENAI_API_KEY
# - AZURE_OPENAI_DEPLOYMENT
# - MONGODB_URI
# - TWILIO_ACCOUNT_SID
# - TWILIO_AUTH_TOKEN
# - TWILIO_WHATSAPP_NUMBER
# - FAL_KEY (optional for try-on)
# - RAZORPAY_KEY_ID
# - RAZORPAY_KEY_SECRET
# - RAZORPAY_WEBHOOK_SECRET
```

### 4️⃣ Populate Sample Data

```bash
# Add sample clothing items to database
python scripts/populate_clothes_simple.py
```

### 5️⃣ Start Services

#### Option A: Using Docker (Recommended)

```bash
# Start all services with Docker
docker-compose up -d

# View logs
docker-compose logs -f

# Services will be available at:
# - WhatsApp Webhook: http://localhost:8000
# - Razorpay Webhook: http://localhost:8001
# - MongoDB: mongodb://localhost:27017
# - Redis: redis://localhost:6379
```

#### Option B: Using the Start Script

```bash
# This will start all required services
python scripts/start_bot.py
```

#### Option C: Manual Start

**Terminal 1 - Start Redis:**
```bash
redis-server
```

**Terminal 2 - Start Webhook Server:**
```bash
cd src/webhook
uvicorn twilio_webhook:app --host 0.0.0.0 --port 8000 --reload
```

### 6️⃣ Configure Webhooks

#### Twilio Webhook

**Expose your local server:**
```bash
# Install ngrok if not already installed
# Download from: https://ngrok.com/download

# Expose port 8000
ngrok http 8000
```

**Configure Twilio:**
1. Copy the HTTPS URL from ngrok (e.g., `https://abc123.ngrok.io`)
2. Go to [Twilio Console](https://console.twilio.com)
3. Navigate to Messaging → Settings → WhatsApp Sandbox Settings
4. Set webhook URL: `https://your-ngrok-url.ngrok.io/webhook/whatsapp`
5. Save the configuration

#### Razorpay Webhook

1. Go to [Razorpay Dashboard](https://dashboard.razorpay.com)
2. Navigate to Settings → Webhooks
3. Add webhook URL: `https://your-domain.com:8001/webhook/razorpay`
4. Select events: `payment.captured`, `payment.failed`
5. Copy the webhook secret to `.env` as `RAZORPAY_WEBHOOK_SECRET`

### 7️⃣ Test the Bot

1. Add the Twilio sandbox number to your WhatsApp contacts
2. Send the join code to activate (e.g., "join sunny-cloud")
3. Start chatting!

## 💬 Usage Examples

### Browse Clothes
```
You: Hi, I want to see some clothes
Bot: I'll help you browse our clothing collection! Let me show you what we have available.
[Shows clothing items with images and details]
```

### Virtual Try-On
```
You: I want to try the blue t-shirt
Bot: Great choice! To virtually try this on, please send me a clear front-facing photo of yourself
You: [uploads photo]
Bot: [Generates and sends try-on image]
Bot: How does this look? Are you satisfied with how it fits?
```

### Place Order with Payment
```
You: Yes, I love it! I want to order this
Bot: Great! Let me prepare your order. Please confirm your details:
- Name: Yathrath
- Address: Delhi
- Product: Blue T-Shirt (M)
- Price: ₹599

Bot: I've created a payment link for you: [Razorpay Payment Link]
Please complete the payment to confirm your order.

[After payment]
Bot: Payment successful! Your order #ORD123 has been placed.
```

## 📁 Project Structure

```
clothing-tryon-bot/
├── 📂 src/
│   ├── 📂 mcp/                    # MCP servers and clients
│   │   ├── 📄 clothing_tryon_server.py
│   │   ├── 📄 clothing_mcp_client.py
│   │   ├── 📄 mcp_server_manager.py
│   │   ├── 📄 mcp_client_pool.py
│   │   └── 📂 razorpay-mcp-server/ # Go-based Razorpay MCP
│   ├── 📂 webhook/                # Webhook servers
│   │   ├── 📄 twilio_webhook.py  # WhatsApp webhook
│   │   └── 📄 razorpay_webhook.py # Payment webhook
│   ├── 📂 models/                 # Database models
│   │   ├── 📄 database.py
│   │   └── 📄 mongodb_wrapper.py
│   ├── 📂 services/               # Business logic
│   │   ├── 📄 tryon_service.py
│   │   ├── 📄 image_service.py
│   │   └── 📄 razorpay_service.py
│   └── 📂 core/                   # Core utilities
│       ├── 📄 session_manager.py
│       └── 📂 prompts/
│           └── 📄 clothing_bot_prompt.md
├── 📂 scripts/                    # Utility scripts
├── 📂 tests/                      # Test files
├── 📂 docs/                       # Documentation
│   ├── 📄 DOCKER_README.md
│   ├── 📄 docker-build.bat/sh
│   └── 📄 docker-run.bat/sh
├── 📂 cloths_image/              # Sample clothing images
├── 📄 docker-compose.yml         # Main Docker config
├── 📄 docker-compose.local.yml   # Alternate ports config
├── 📄 Dockerfile*                # Container definitions
├── 📄 requirements.txt
├── 📄 .env.example
└── 📄 README.md
```

## 🛠️ Development

### Running Tests
```bash
# Run all tests
pytest tests/

# Run specific test
python tests/test_clothes_tool.py
```

### Adding New Clothes
```python
# Use the script
python scripts/populate_clothes_simple.py

# Or programmatically:
from src.models import Clothes

new_item = Clothes(
    sku="DRESS001",
    name="Summer Floral Dress",
    category="dress",
    price=79.99,
    available_sizes=["S", "M", "L"],
    colors=["Red", "Blue"],
    main_image_url="/cloths_image/dress.jpg"
)
await new_item.save()
```

### Testing Virtual Try-On
```bash
# Test with sample images
python scripts/test_tryon.py
```

## 🔧 Configuration

### MCP Tools Available

| Tool | Description | Server |
|------|-------------|--------|
| `get_cloth_product` | Fetch available clothing items with filters | Clothing MCP |
| `virtual_tryon` | Process virtual try-on with user photo | Clothing MCP |
| `update_session` | Update user session state | Clothing MCP |
| `place_order` | Create order (called by webhook after payment) | Clothing MCP |
| `create_payment_link` | Generate Razorpay payment link | Razorpay MCP |
| `fetch_payment` | Get payment details | Razorpay MCP |
| `create_refund` | Process refunds | Razorpay MCP |

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL | ✅ |
| `OPENAI_API_KEY` | OpenAI API key | ✅ |
| `AZURE_OPENAI_DEPLOYMENT` | Model deployment name | ✅ |
| `MONGODB_URI` | MongoDB connection string | ✅ |
| `DB_NAME` | MongoDB database name | ✅ |
| `REDIS_HOST` | Redis server host | ✅ |
| `REDIS_PORT` | Redis server port | ✅ |
| `TWILIO_ACCOUNT_SID` | Twilio account SID | ✅ |
| `TWILIO_AUTH_TOKEN` | Twilio auth token | ✅ |
| `TWILIO_WHATSAPP_NUMBER` | Twilio WhatsApp number | ✅ |
| `FAL_KEY` | fal.ai API key for try-on | ❌ |
| `RAZORPAY_KEY_ID` | Razorpay API key ID | ✅ |
| `RAZORPAY_KEY_SECRET` | Razorpay API secret | ✅ |
| `RAZORPAY_WEBHOOK_SECRET` | Razorpay webhook secret | ✅ |

## 🐛 Troubleshooting

### Common Issues

<details>
<summary><b>WhatsApp messages not being received</b></summary>

- Check if ngrok is running and showing connections
- Verify webhook URL in Twilio console matches ngrok URL
- Ensure you've joined the sandbox with the correct code
- Check webhook server logs for incoming requests

</details>

<details>
<summary><b>MongoDB connection errors</b></summary>

- Verify MongoDB is running: `mongosh`
- Check connection string in `.env`
- Ensure database user has correct permissions
- Try connecting with MongoDB Compass to verify

</details>

<details>
<summary><b>Virtual try-on not working</b></summary>

- Check if FAL_KEY is set in `.env`
- Without FAL_KEY, system uses mock mode (placeholder images)
- Ensure uploaded images are clear and front-facing
- Check logs for specific error messages

</details>

<details>
<summary><b>Redis connection issues</b></summary>

- Ensure Redis is running: `redis-cli ping`
- Check REDIS_HOST and REDIS_PORT in `.env`
- Default Redis port is 6379
- Try `redis-server` to start Redis

</details>

## 📦 Order Management

### Order Flow

1. **User selects item** → Bot collects order details
2. **Bot creates payment link** → Sends to user via WhatsApp
3. **User completes payment** → Razorpay sends webhook
4. **Webhook confirms payment** → Order is placed in database
5. **User receives confirmation** → Order details sent via WhatsApp

### Payment States

- `pending` - Payment link created, awaiting payment
- `captured` - Payment successful, order placed
- `failed` - Payment failed, order cancelled

## 🐳 Docker Deployment

### Quick Start
```bash
# Build and run all services
./docker-build.bat && ./docker-run.bat  # Windows
./docker-build.sh && ./docker-run.sh    # Linux/Mac
```

### Services Included
- **main-app**: WhatsApp webhook server (port 8000)
- **razorpay-webhook**: Payment webhook server (port 8001)
- **mcp-server**: Clothing MCP server
- **razorpay-mcp**: Razorpay MCP server
- **mongodb**: Database (port 27017)
- **redis**: Session store (port 6379)

### Docker Commands
```bash
# View all services
docker-compose ps

# View logs
docker-compose logs -f main-app
docker-compose logs -f razorpay-webhook

# Stop all services
docker-compose down

# Rebuild after changes
docker-compose build --no-cache
```

## 📊 Monitoring

### Check System Status
```bash
# View webhook logs
# Logs are displayed in the terminal running uvicorn

# Monitor Redis sessions
redis-cli
> KEYS session:*
> TTL session:+1234567890

# Check MongoDB collections
mongosh
> use clothing_bot
> db.cloths_collection_clothes.countDocuments()
```

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [MCP SDK](https://github.com/modelcontextprotocol) for the protocol implementation
- [fal.ai](https://fal.ai) for the CatVTON virtual try-on model
- [Twilio](https://www.twilio.com) for WhatsApp integration
- [Azure OpenAI](https://azure.microsoft.com/en-us/products/ai-services/openai-service) for conversational AI

---

<p align="center">
  Made with ❤️ by the Clothing Try-On Bot Team
</p>