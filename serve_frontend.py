import http.server
import socketserver
import os

PORT = 5175
DIRECTORY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "dist")

class SPAHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_GET(self):
        path = self.translate_path(self.path)
        if not os.path.exists(path) or os.path.isdir(path):
            if not os.path.exists(path) and '.' not in os.path.basename(self.path):
                self.path = '/index.html'
        return super().do_GET()

with socketserver.TCPServer(("0.0.0.0", PORT), SPAHandler) as httpd:
    print(f"SPA server on http://0.0.0.0:{PORT}")
    httpd.serve_forever()
