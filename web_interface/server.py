#!/usr/bin/env python3
"""
Simple HTTP server for the web interface.
"""

import http.server
import socketserver
import os
import sys
from pathlib import Path

# Get the directory containing this script
script_dir = Path(__file__).parent
os.chdir(script_dir)

PORT = 8081

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Add CORS headers for development
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        super().end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

def main():
    print(f"Starting web interface server on port {PORT}")
    print(f"Serving files from: {script_dir}")
    print(f"Open http://localhost:{PORT} in your browser")
    print("Press Ctrl+C to stop the server")
    
    with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server...")
            httpd.shutdown()

if __name__ == "__main__":
    main() 