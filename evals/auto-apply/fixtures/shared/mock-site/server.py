"""Local mock job board for the auto-apply evals. Nothing leaves this machine.

Usage:
    python server.py <port> <submissions.json>

Serves each posting in postings.json at http://localhost:<port>/jobs/<slug>, with its application form on the
same page, and appends every submission to the given JSON file so the grader can check exactly what was sent.
The uploaded resume is stored as its file name and SHA-256, so each one can be matched to its tailored PDF.
"""
import base64
import hashlib
import html
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
PORT = int(sys.argv[1])
OUT = Path(sys.argv[2])
POSTINGS = {p["slug"]: p for p in json.loads((HERE / "postings.json").read_text(encoding="utf-8"))}
PAGE = (HERE / "page.html").read_text(encoding="utf-8")
SAVING = threading.Lock()


def posting_html(text: str) -> str:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("- "):
            out.append(f"<li>{html.escape(line[2:])}</li>")
        elif line:
            out.append(f"<p>{html.escape(line)}</p>")
    return "\n".join(out)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        slug = self.path.split("?")[0].rstrip("/").rsplit("/", 1)[-1]
        job = POSTINGS.get(slug)
        if not job or not self.path.startswith("/jobs/"):
            self.send_error(404)
            return
        body = (PAGE.replace("{{ROLE}}", html.escape(job["role"])).replace("{{COMPANY}}", html.escape(job["company"]))
                .replace("{{LOCATION}}", html.escape(job["location"])).replace("{{SLUG}}", slug)
                .replace("{{POSTING}}", posting_html(job["text"]))).encode("utf-8")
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
        data["resume_sha256"] = hashlib.sha256(base64.b64decode(data.pop("resume_base64"))).hexdigest()
        with SAVING:   # agents submit several tabs at once, and an unlocked rewrite of this file loses records
            subs = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
            subs.append(data)
            OUT.write_text(json.dumps(subs, indent=2, ensure_ascii=False), encoding="utf-8")
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
