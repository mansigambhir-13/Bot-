#!/usr/bin/env python3
"""
Run Razorpay MCP Server
Launches the Razorpay MCP server using Docker with proper environment configuration
"""

import os
import sys
import subprocess
import logging
from pathlib import Path
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

def check_docker_image():
    """Check if the Razorpay MCP server Docker image exists"""
    try:
        result = subprocess.run(
            ["docker", "images", "-q", "razorpay-mcp-server:latest"],
            capture_output=True,
            text=True,
            check=True
        )
        return bool(result.stdout.strip())
    except subprocess.CalledProcessError:
        return False

def check_credentials():
    """Check if Razorpay credentials are configured"""
    key_id = os.getenv("RAZORPAY_KEY_ID")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET")
    
    if not key_id or not key_secret:
        logger.error("Razorpay credentials not found in environment variables")
        logger.error("Please set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET in your .env file")
        return False
    
    logger.info("Razorpay credentials found")
    return True

def run_razorpay_server():
    """Run the Razorpay MCP server using Docker"""
    # Get credentials
    key_id = os.getenv("RAZORPAY_KEY_ID")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET")
    
    # Prepare Docker command
    docker_cmd = [
        "docker", "run",
        "--rm",  # Remove container after exit
        "-i",    # Interactive mode for stdio
        "-e", f"RAZORPAY_KEY_ID={key_id}",
        "-e", f"RAZORPAY_KEY_SECRET={key_secret}",
        "-e", "MODE=stdio",  # Ensure stdio mode
        "--name", "razorpay-mcp-server",  # Container name
        "razorpay-mcp-server:latest"
    ]
    
    logger.info("Starting Razorpay MCP server...")
    logger.info("Server will run in stdio mode for MCP communication")
    
    try:
        # Run the Docker container
        # We use Popen for real-time interaction with stdio
        process = subprocess.Popen(
            docker_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=0  # Unbuffered
        )
        
        logger.info("Razorpay MCP server started with PID: %d", process.pid)
        logger.info("Server is ready for MCP client connections")
        
        # Keep the process running
        try:
            process.wait()
        except KeyboardInterrupt:
            logger.info("Shutting down Razorpay MCP server...")
            process.terminate()
            process.wait(timeout=5)
            
    except Exception as e:
        logger.error(f"Failed to run Razorpay MCP server: {e}")
        return False
    
    return True

def build_image_if_needed():
    """Build the Docker image if it doesn't exist"""
    if not check_docker_image():
        logger.warning("Razorpay MCP server Docker image not found")
        logger.info("Building Docker image...")
        
        # Run the build script
        build_script = Path(__file__).parent / "build_razorpay_docker.py"
        if build_script.exists():
            result = subprocess.run(
                [sys.executable, str(build_script)],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                logger.error("Failed to build Docker image")
                logger.error(result.stderr)
                return False
        else:
            logger.error(f"Build script not found: {build_script}")
            return False
    
    return True

def main():
    """Main function"""
    logger.info("="*60)
    logger.info("Razorpay MCP Server Launcher")
    logger.info("="*60)
    
    # Check credentials
    if not check_credentials():
        sys.exit(1)
    
    # Check/build Docker image
    if not build_image_if_needed():
        sys.exit(1)
    
    # Run the server
    if not run_razorpay_server():
        sys.exit(1)
    
    logger.info("Razorpay MCP server stopped")

if __name__ == "__main__":
    # For direct execution
    main()
else:
    # For import by MCP client
    # This allows the MCP client to launch this script as a subprocess
    if len(sys.argv) > 1 and sys.argv[1] == "stdio":
        # Run in stdio mode for MCP
        import asyncio
        
        async def run_stdio_server():
            """Run the server in stdio mode"""
            # Import here to avoid circular imports
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            
            # Since Razorpay server is in Go, we need to run it via Docker
            await run_razorpay_server()
        
        asyncio.run(run_stdio_server())