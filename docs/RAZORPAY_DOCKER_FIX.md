# Razorpay MCP Server Docker Integration Fix

## Problem
The Razorpay MCP server was failing to connect in Docker deployments with the error:
```
Failed to connect to Razorpay: [Errno 2] No such file or directory: 'docker'
```

This occurred because the main application container was trying to use `docker exec` to communicate with the Razorpay container, but the Docker CLI wasn't available inside the container.

## Solution
Built the Razorpay MCP server binary directly into the main application container using a multi-stage Docker build.

### Changes Made:

1. **Updated Main Dockerfile** (`Dockerfile`)
   - Added multi-stage build to compile Razorpay MCP server from source
   - First stage builds the Go binary
   - Second stage copies the binary into the main Python container
   - Binary is placed at `/app/razorpay-mcp-server`

2. **Updated MCP Server Manager** (`src/mcp/mcp_server_manager.py`)
   - Detects Docker environment using `DOCKER_ENV` variable
   - Uses built-in binary at `/app/razorpay-mcp-server` when in Docker
   - Falls back to existing methods for local development

3. **Updated Docker Compose** (`docker-compose.yml`)
   - Added `DOCKER_ENV=true` to main-app container
   - Razorpay container can still run separately but is optional

## How It Works

1. When running in Docker:
   - Main app detects Docker environment via `DOCKER_ENV=true`
   - Launches `/app/razorpay-mcp-server` binary directly
   - Binary runs as a subprocess with stdio communication
   - No inter-container networking required

2. When running locally:
   - Falls back to existing methods (Docker run, npx, or local binary)
   - No changes to local development workflow

## Deployment

To deploy with the fix:

```bash
# Build and start all containers
docker-compose up --build -d

# Check logs to verify Razorpay connection
docker logs clothing-bot-main | grep -i razorpay
```

You should see:
```
Using built-in Razorpay MCP server binary
Connected to Razorpay with X tools
```

## Benefits

1. **Simple**: No complex networking or inter-container communication
2. **Self-contained**: Everything runs in a single container
3. **Reliable**: Direct process communication via stdio
4. **Efficient**: No network overhead or connection delays
5. **Secure**: No need to expose ports or mount Docker socket

## Testing

To test the Razorpay integration:

1. Send a WhatsApp message requesting payment
2. The bot should be able to create payment links
3. Check logs for successful Razorpay tool calls

```bash
docker logs clothing-bot-main | grep -i "Tool.*razorpay"
```

## Alternative Solutions Considered

1. **TCP Socket Bridge**: Required complex networking setup with socat
2. **Docker-in-Docker**: Security risks from mounting Docker socket
3. **Separate Container**: Communication overhead and complexity

The chosen solution (built-in binary) provides the best balance of simplicity, reliability, and security.