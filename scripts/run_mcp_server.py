#!/usr/bin/env python3
"""
Script to run the MCP server directly
"""

import os
import sys
import subprocess

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

def run_server():
    """Run the MCP server"""
    server_path = os.path.join(project_root, "src", "mcp", "clothing_tryon_server.py")
    
    if not os.path.exists(server_path):
        print(f"Error: Server not found at {server_path}")
        sys.exit(1)
    
    print(f"Running MCP server: {server_path}")
    print(f"Python: {sys.executable}")
    print("-" * 60)
    
    # Set environment for UTF-8
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUTF8'] = '1'
    
    try:
        # Run the server
        subprocess.run([sys.executable, "-u", server_path], env=env)
    except KeyboardInterrupt:
        print("\nServer stopped by user")
    except Exception as e:
        print(f"Error running server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    run_server()