"""Local editor for the guidebook. Python 3.10+, no external dependencies."""
import argparse
import hashlib
import json
import os
import re
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "服务器教程书初稿.md"
PLAN = ROOT / "方案.json"
ASSETS = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}
LIMIT = 2 * 1024 * 1024


def original():
    text = SOURCE.read_text(encoding="utf-8-sig")
    refs = dict(re.findall(r"^\[([^]]+)\]: (https?://\S+)$", text, re.M))
    text = re.sub(r"^\[([^]]+)\]: https?://\S+$", "", text, flags=re.M)
    nodes, stack = [], []
    parts = re.split(r"^(#{2,5}) (.+)$", text, flags=re.M)
    for depth, title, body in zip(parts[1::3], parts[2::3], parts[3::3]):
        if title == "目录":
            continue
        key = "s" + str(len(nodes) + 1)
        stack = stack[:len(depth) - 2]
        nodes.append(dict(id=key, parent=stack[-1] if stack else "", title=title, body=body.strip()))
        stack.append(key)
    return nodes, refs


def validate(rows):
    if not isinstance(rows, list) or len(rows) > 1500:
        raise ValueError
    ids = set()
    for row in rows:
        key = row["id"]
        if not re.fullmatch("[a-zA-Z0-9_-]{1,48}", key) or key in ids:
            raise ValueError
        ids.add(key)
        if not row["title"].strip() or len(row["title"]) > 100 or not isinstance(row["body"], str):
            raise ValueError
        if len(row["scores"]) != 3 or not all(type(v) is int and 1 <= v <= 5 for v in row["scores"]):
            raise ValueError
        if not isinstance(row.get("source", ""), str):
            raise ValueError
    parents = {row["id"]: row["parent"] for row in rows}
    for key in parents:
        for _ in range(12):
            key = parents[key]
            if key == "":
                break
        else:
            raise ValueError


def write_atomic(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        tmp.write(raw)
    try:
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def version(raw):
    return hashlib.sha256(raw).hexdigest()


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, raw=b"", mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.reply(403)
        if self.path == "/api/book":
            raw = PLAN.read_bytes()
            rows, refs = original()
            data = dict(original=rows, refs=refs, plan=json.loads(raw), revision=version(raw))
            return self.reply(200, json.dumps(data, ensure_ascii=False).encode())
        if self.path not in ASSETS:
            return self.reply(404)
        file, mime = ASSETS[self.path]
        self.reply(200, (ROOT / file).read_bytes(), mime)

    def do_POST(self):
        if (self.path != "/api/book" or self.headers.get("Host") != self.server.host
                or self.headers.get("Origin") != "http://" + self.server.host):
            return self.reply(403)
        if self.headers.get_content_type() != "application/json":
            return self.reply(415)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= LIMIT:
                return self.reply(413)
            data = json.loads(self.rfile.read(size))
            rows = data["plan"]
            validate(rows)
            old = PLAN.read_bytes()
            if data["revision"] != version(old):
                return self.reply(409)
            raw = (json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode()
            if len(raw) > LIMIT:
                return self.reply(413)
            if old != raw:
                store = self.server.store
                write_atomic(store / "上一版.json", old)
                write_atomic(store / "当前版.json", raw)
                write_atomic(PLAN, raw)
            self.reply(200, json.dumps(dict(revision=version(raw))).encode())
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            self.reply(400)
        except OSError:
            self.reply(500)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18769)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    args = parser.parse_args()
    validate(json.loads(PLAN.read_bytes()))
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.host = f"127.0.0.1:{server.server_port}"
        server.store = args.workspace.resolve() / "审核数据" / "服务器教程书"
        print("http://" + server.host, flush=True)
        server.serve_forever()
