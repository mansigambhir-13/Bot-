#!/usr/bin/env python3
"""
Build Razorpay MCP Server Docker Image
Builds the Docker image from the cloned Razorpay MCP server repository
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_docker():
    """Check if Docker is installed and running"""
    try:
        result = subprocess.run(
            ["docker", "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        logger.info(f"Docker found: {result.stdout.strip()}")
        
        # Check if Docker daemon is running
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            text=True,
            check=True
        )
        logger.info("Docker daemon is running")
        return True
    except subprocess.CalledProcessError:
        logger.error("Docker is not installed or not running")
        return False
    except FileNotFoundError:
        logger.error("Docker command not found. Please install Docker first")
        return False

def build_razorpay_image():
    """Build the Razorpay MCP server Docker image"""
    # Get the project root directory
    project_root = Path(__file__).parent.parent
    razorpay_dir = project_root / "src" / "mcp" / "razorpay-mcp-server"
    
    if not razorpay_dir.exists():
        logger.error(f"Razorpay MCP server directory not found: {razorpay_dir}")
        return False
    
    logger.info(f"Building Docker image from: {razorpay_dir}")
    
    try:
        # Change to the Razorpay directory
        original_dir = os.getcwd()
        os.chdir(razorpay_dir)
        
        # Build the Docker image
        logger.info("Starting Docker build...")
        result = subprocess.run(
            [
                "docker", "build",
                "-t", "razorpay-mcp-server:latest",
                "-f", "Dockerfile",
                "."
            ],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            logger.info("Docker image built successfully!")
            logger.info("Image tagged as: razorpay-mcp-server:latest")
            
            # List the image to confirm
            subprocess.run(
                ["docker", "images", "razorpay-mcp-server"],
                check=True
            )
            return True
        else:
            logger.error(f"Docker build failed: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"Error building Docker image: {e}")
        return False
    finally:
        # Change back to original directory
        os.chdir(original_dir)

def verify_image():
    """Verify the Docker image was built correctly"""
    try:
        result = subprocess.run(
            ["docker", "inspect", "razorpay-mcp-server:latest"],
            capture_output=True,
            text=True,
            check=True
        )
        logger.info("Docker image verified successfully")
        return True
    except subprocess.CalledProcessError:
        logger.error("Failed to verify Docker image")
        return False

def main():
    """Main function"""
    logger.info("="*60)
    logger.info("Razorpay MCP Server Docker Build Script")
    logger.info("="*60)
    
    # Check Docker
    if not check_docker():
        logger.error("Please install Docker and ensure it's running")
        sys.exit(1)
    
    # Build the image
    if not build_razorpay_image():
        logger.error("Failed to build Docker image")
        sys.exit(1)
    
    # Verify the image
    if not verify_image():
        logger.error("Failed to verify Docker image")
        sys.exit(1)
    
    logger.info("="*60)
    logger.info("Build completed successfully!")
    logger.info("You can now run the Razorpay MCP server using:")
    logger.info("  python scripts/run_razorpay_mcp_server.py")
    logger.info("="*60)

if __name__ == "__main__":
    main()