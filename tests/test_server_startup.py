#!/usr/bin/env python3
"""
Test server startup without client
"""

import os
import sys
import subprocess
import time
import signal

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_server():
    server_path = os.path.join(project_root, "src", "mcp", "clothing_tryon_server.py")
    
    print(f"Starting server: {server_path}")
    
    # Create environment
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUTF8'] = '1'
    env['PYTHONPATH'] = project_root
    
    # Start server process
    process = subprocess.Popen(
        [sys.executable, "-u", server_path],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        text=True,
        bufsize=0  # Unbuffered
    )
    
    print(f"Server PID: {process.pid}")
    
    # Give server time to start
    time.sleep(1)
    
    # Check if still running
    if process.poll() is None:
        print("Server is running!")
        
        # Send a test initialize request
        test_request = '{"jsonrpc": "2.0", "method": "initialize", "params": {"protocolVersion": "1.0", "capabilities": {}}, "id": 1}\n'
        print(f"Sending: {test_request.strip()}")
        
        try:
            process.stdin.write(test_request)
            process.stdin.flush()
            
            # Read response with timeout
            import select
            if sys.platform == 'win32':
                # Windows doesn't support select on pipes
                time.sleep(0.5)
                response = process.stdout.readline()
            else:
                # Unix-like systems
                ready, _, _ = select.select([process.stdout], [], [], 2.0)
                if ready:
                    response = process.stdout.readline()
                else:
                    response = None
            
            if response:
                print(f"Response: {response.strip()}")
            else:
                print("No response received")
            
        except Exception as e:
            print(f"Error communicating with server: {e}")
        
        # Terminate server
        process.terminate()
        process.wait(timeout=5)
        print("Server terminated")
        
    else:
        # Server already exited
        returncode = process.poll()
        stdout, stderr = process.communicate()
        
        print(f"Server exited with code: {returncode}")
        if stdout:
            print("STDOUT:")
            print(stdout)
        if stderr:
            print("STDERR:")
            print(stderr)

if __name__ == "__main__":
    test_server()