#!/usr/bin/env python3
"""
WSGI entry point for CivicComm Dashboard.
This file is optimized for Gunicorn deployment.
"""

import os
import sys

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

# Import the Flask application
from app import app, socketio

# For deployment
application = app

if __name__ == "__main__":
    # For development
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)