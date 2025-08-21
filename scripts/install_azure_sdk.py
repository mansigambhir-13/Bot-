#!/usr/bin/env python3
"""
Install Azure Storage Blob SDK
"""

import subprocess
import sys

print("📦 Installing Azure Storage Blob SDK...")
print("-" * 40)

try:
    # Install azure-storage-blob
    subprocess.check_call([sys.executable, "-m", "pip", "install", "azure-storage-blob"])
    print("\n✅ Azure Storage Blob SDK installed successfully!")
    print("\nYou can now run: python3 upload_to_azure_blob.py")
    
except subprocess.CalledProcessError as e:
    print(f"\n❌ Failed to install Azure SDK: {e}")
    print("\nTry running manually:")
    print("pip install azure-storage-blob")