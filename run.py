"""
CareNexa Unified Application Launcher
Spins up the FastAPI backend and serves the HTML/CSS/JS frontend on http://localhost:8000
"""

import uvicorn
import os
import sys

# Ensure workspace root is in python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.app.config import HOST, PORT, DEBUG

if __name__ == "__main__":
    print("=" * 65)
    print("  CareNexa: Smart Eldercare & Healthcare Management Platform")
    print(f"  Running on: http://localhost:{PORT}")
    print(f"  Interactive API Docs: http://localhost:{PORT}/docs")
    print("=" * 65)
    uvicorn.run("backend.app.main:app", host=HOST, port=PORT, reload=DEBUG)
