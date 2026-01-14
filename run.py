#!/usr/bin/env python3
"""
SmaugNode - Remote GPU Compute Service
Main entry point for the service
Run with: uv run python run.py
"""

import os
import sys
import asyncio
import uvicorn
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

def main():
    """Main entry point"""
    print("🔥 Starting SmaugNode - Remote GPU Compute Service")
    print("=" * 60)
    
    # Check if this is Smaug or local development
    hostname = os.uname().nodename.lower()
    if "smaug" in hostname:
        print(f"🐉 Running on Smaug GPU workstation: {hostname}")
        host = "0.0.0.0"  # Accept external connections
    else:
        print(f"💻 Running on local development: {hostname}")
        host = "127.0.0.1"  # Local only for development
    
    # Load configuration
    port = int(os.getenv("SMAUGNODE_PORT", "8200"))
    reload = os.getenv("SMAUGNODE_ENV", "production") == "development"
    
    print(f"🌐 Service will be available at: http://{host}:{port}")
    print(f"📖 API documentation: http://{host}:{port}/docs")
    print(f"🔧 Development mode: {reload}")
    print(f"🚀 Using uv for package management")
    print()
    
    # Start the service
    try:
        uvicorn.run(
            "smaugnode.main:app",
            host=host,
            port=port,
            reload=reload,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n🛑 Service stopped by user")
    except Exception as e:
        print(f"\n❌ Service failed to start: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
