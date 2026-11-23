"""
Local HTTP Server for Fruit Ninja CV Web Edition
Serves web files on localhost:8080 and automatically opens your browser.
"""

import http.server
import os
import socketserver
import webbrowser
from pathlib import Path

PORT = 8080
DIRECTORY = Path(__file__).resolve().parent

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIRECTORY), **kwargs)

    def end_headers(self):
        # Enable CORS and caching headers for MediaPipe assets
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        super().end_headers()

def main():
    os.chdir(DIRECTORY)
    for p in range(PORT, PORT + 20):
        try:
            with socketserver.TCPServer(("", p), CustomHandler) as httpd:
                url = f"http://localhost:{p}/index.html"
                print(f"[Fruit Ninja CV] Server running at {url}")
                print(f"[Fruit Ninja CV] Opening default web browser...")
                webbrowser.open(url)
                print("[Fruit Ninja CV] Press Ctrl+C in this terminal to stop the server.")
                try:
                    httpd.serve_forever()
                except KeyboardInterrupt:
                    print("\n[Fruit Ninja CV] Server stopped cleanly. Goodbye!")
                break
        except OSError:
            continue

if __name__ == "__main__":
    main()

