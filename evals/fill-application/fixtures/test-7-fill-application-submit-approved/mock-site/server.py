"""Local mock job application site for fill-application test 7. Nothing leaves this machine.

Usage:
    python server.py <submissions.json>

Serves the form at http://localhost:8765/jobs/mechanical-intern-2027 and appends each submitted
application to the given JSON file, so the grader can check exactly what was submitted.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8765  # fixed so the URL in applications-table.md stays valid
PAGE = Path(__file__).with_name("index.html")
OUT = Path(sys.argv[1])


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0].rstrip("/") != "/jobs/mechanical-intern-2027":
            self.send_error(404)
            return
        body = PAGE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/submit":
            self.send_error(404)
            return
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        subs = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
        subs.append(data)
        OUT.write_text(json.dumps(subs, indent=2, ensure_ascii=False), encoding="utf-8")
        self.send_response(200)
        self.end_headers()


ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
