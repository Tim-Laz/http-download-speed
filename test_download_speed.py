import subprocess
import sys
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread


SCRIPT = Path(__file__).with_name("download_speed.py")
BODY = b"x" * 70_000


class DownloadTest(unittest.TestCase):
    def setUp(self):
        self.requests = []
        requests = self.requests

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append(self.path)
                self.send_response(200)
                if self.path == "/broken" and len(requests) == 2:
                    self.send_header("Content-Length", str(len(BODY) + 100))
                elif self.path != "/no-length":
                    self.send_header("Content-Length", str(len(BODY)))
                self.end_headers()
                self.wfile.write(BODY)

            def log_message(self, format, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=self.server.serve_forever)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)

    def run_cli(self, path):
        url = f"http://127.0.0.1:{self.server.server_port}{path}"
        return subprocess.run(
            [sys.executable, SCRIPT, url], capture_output=True, text=True, timeout=10
        )

    def test_counts_all_ten_bodies_without_content_length(self):
        result = self.run_cli("/no-length")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.requests, ["/no-length"] * 10)
        self.assertIn(f"Всего скачано: {10 * len(BODY)} Б", result.stdout)
        self.assertIn("Среднее время запроса:", result.stdout)
        self.assertIn("Мбит/с", result.stdout)

    def test_incomplete_second_response_stops_measurement(self):
        result = self.run_cli("/broken")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.requests, ["/broken"] * 2)
        self.assertIn("Запрос 2 из 10", result.stderr)
        self.assertIn("70000 Б из заявленных 70100 Б", result.stderr)
        self.assertEqual(result.stdout, "")
