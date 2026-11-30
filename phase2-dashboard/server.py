"""Serve the read-only results dashboard and its referenced evidence."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import re

DASHBOARD = Path(__file__).resolve().parent
ROOT = DASHBOARD.parent
STATIC = {"/": "phase2-dashboard/index.html", **{"/" + name: "phase2-dashboard/" + name
          for name in ("index.html", "style.css", "diagram-data.js", "dashboard.js", "data.js", "presentation.pdf")}}
STATIC.update({"/diagrams/" + name: "phase2-dashboard/diagrams/" + name for name in
               [*(f"S{i:02d}.png" for i in range(1, 11)), "S01-fallback.png", "case-diagrams.pdf", "case-diagrams.zip"]})
EVIDENCE = re.compile(r"/runs/S(?:0[1-9]|10)/(?:original|ported)/sample-(?:[1-9]|10)/(?:trajectory\.jsonl|artifacts/[\w-]+/events\.jsonl)")


class DashboardHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        path = urlsplit(self.path).path
        target = STATIC.get(path)
        if target is None and (path in ("/report.md", "/traces/inspector-qa.json") or re.fullmatch(r"/traces/policy-logs/P[1-8]\.txt", path) or EVIDENCE.fullmatch(path)):
            target = path.lstrip("/")
        if target is None or not (ROOT / target).is_file():
            self.send_error(404)
            return None
        self.path = "/" + target
        return super().send_head()

    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".jsonl": "text/plain; charset=utf-8",
                      ".md": "text/plain; charset=utf-8"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8796)
    args = parser.parse_args()
    with ThreadingHTTPServer(("0.0.0.0",args.port), partial(DashboardHandler,directory=str(ROOT))) as server:
        server.serve_forever()
