"""
Image Host Utility
Temporarily serves a local directory over HTTP so the Instagram API
can fetch images during development/testing.

Production note: On a server, use NGINX or S3 instead.
"""

import os
import threading
import logging
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

logger = logging.getLogger(__name__)


class ImageServer:
    """
    Simple HTTP server that serves a local folder.
    Start it before posting; stop it after all API calls are done.

    Usage
    -----
    server = ImageServer("generated_posts", port=8765)
    server.start()
    # ... post images ...
    server.stop()
    """

    def __init__(self, folder: str, port: int = 8765, public_url: str = ""):
        self.folder = Path(folder).resolve()
        self.port = port
        # public_url is the externally-reachable URL, e.g. from ngrok
        self.public_url = public_url or f"http://localhost:{port}"
        self._server: HTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self):
        """Start serving in a background thread."""
        original_dir = os.getcwd()
        os.chdir(self.folder)

        class Handler(SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass  # suppress per-request logs

        self._server = HTTPServer(("0.0.0.0", self.port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        logger.info("Image server started on port %d (serving %s)", self.port, self.folder)
        os.chdir(original_dir)

    def stop(self):
        if self._server:
            self._server.shutdown()
            logger.info("Image server stopped.")

    def url_for(self, filename: str) -> str:
        return f"{self.public_url.rstrip('/')}/{filename}"
