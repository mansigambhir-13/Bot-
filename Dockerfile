# Multi-stage build for Clothing Try-On Bot

# Stage 1: Build Razorpay MCP server
FROM golang:1.23-alpine AS razorpay-builder
RUN apk add --no-cache git
WORKDIR /build
COPY src/mcp/razorpay-mcp-server/ .
RUN go mod download && go mod tidy
RUN CGO_ENABLED=0 GOOS=linux go build -o razorpay-mcp-server ./cmd/razorpay-mcp-server

# Stage 2: Main application
FROM python:3.11-slim as base

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements-docker.txt requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Copy Razorpay binary from builder stage
COPY --from=razorpay-builder /build/razorpay-mcp-server /app/razorpay-mcp-server
RUN chmod +x /app/razorpay-mcp-server

# Copy and set permissions for entrypoint
COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Create necessary directories
RUN mkdir -p /app/storage /app/logs

# Set Python path
ENV PYTHONPATH=/app:$PYTHONPATH
ENV PYTHONUNBUFFERED=1

# Expose port for webhook server
EXPOSE 8000

# Create a non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Set entrypoint
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]

# Default command - webhook server
CMD ["uvicorn", "src.webhook.twilio_webhook:app", "--host", "0.0.0.0", "--port", "8000"]