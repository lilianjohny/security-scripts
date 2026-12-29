import os
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        msg = f"Hello from a container running as UID {os.getuid()}\n"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(msg.encode())

HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
