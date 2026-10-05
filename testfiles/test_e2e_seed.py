"""Check the Paperless API seeding flow against a local fake HTTP server."""

from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import re
import tempfile
import threading
import unittest
from urllib.parse import parse_qs, urlsplit

from e2e.seed_paperless import seed_document


class PaperlessApiHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlsplit(self.path)
        if parsed.path == "/":
            self.send_response(200)
            self.end_headers()
        elif parsed.path == "/api/tasks/":
            self.respond_json(
                [{"task_id": "test-task", "status": "SUCCESS"}]
            )
        elif parsed.path == "/api/documents/":
            self.server.title = parse_qs(parsed.query)["title_search"][0]
            self.respond_json(
                {"results": [{"id": 418, "title": self.server.title}]}
            )
        else:
            self.send_error(404)

    def do_POST(self):
        size = int(self.headers["Content-Length"])
        body = self.rfile.read(size)
        if self.path == "/api/token/":
            self.server.credentials = json.loads(body)
            self.respond_json({"token": "test-token"})
        elif self.path == "/api/documents/post_document/":
            self.server.authorization = self.headers.get("Authorization")
            self.server.upload = body
            title = re.search(rb'name="title"\r\n\r\n([^\r\n]+)', body)
            self.server.upload_title = title.group(1).decode()
            self.respond_json("test-task")
        else:
            self.send_error(404)

    def respond_json(self, payload):
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format_string, *args):
        pass


class PaperlessSeed(unittest.TestCase):
    def test_uploads_fixture_and_discovers_document_id_from_api(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), PaperlessApiHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "fixture.pdf"
            pdf.write_bytes(b"%PDF-1.4\nfixture bytes\n%%EOF\n")
            base_url = f"http://127.0.0.1:{server.server_port}"
            progress = io.StringIO()
            with redirect_stdout(progress):
                document_id, token = seed_document(
                    base_url,
                    "test-user",
                    "test-password",
                    pdf,
                    timeout=5,
                )

        self.assertEqual(document_id, 418)
        self.assertEqual(token, "test-token")
        self.assertEqual(
            server.credentials,
            {"username": "test-user", "password": "test-password"},
        )
        self.assertEqual(server.authorization, "Token test-token")
        self.assertIn(b"fixture bytes", server.upload)
        self.assertIn(
            server.upload_title.encode(),
            server.upload,
        )
        self.assertTrue(server.upload_title.startswith("paperlessngx-e2e-"))
        self.assertIn("Waiting for Paperless API", progress.getvalue())
        self.assertIn("Paperless document processing completed.", progress.getvalue())
        self.assertIn("Found Paperless document ID 418.", progress.getvalue())


if __name__ == "__main__":
    unittest.main()
