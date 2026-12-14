"""Local-only autosave for 新岛礼盒规划.html. Run with --exports DIR."""
import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

PAGE = Path(__file__).with_name("新岛礼盒规划.html")
TIERS = ("", "R", "SR", "SSR", "UR", "暂时排除")


def read(path, default):
    return json.loads(path.read_text("utf-8-sig")) if path.exists() else default


def write(path, data):
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if path.exists():
        previous = path.with_name(path.stem + "-上一版.json")
        backup = previous.with_suffix(".tmp")
        backup.write_bytes(path.read_bytes())
        backup.replace(previous)
    temp = path.with_suffix(".tmp")
    temp.write_bytes(raw)
    temp.replace(path)


class Planner:
    def __init__(self, root):
        root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.html = PAGE.read_text("utf-8")
        if self.html.count("const workspace = null;") != 1:
            raise ValueError("Unexpected workspace template")

        def rows(name):
            return json.JSONDecoder().raw_decode(self.html.split("const " + name + " = ", 1)[1])[0]

        self.paths = {"plan": root / "新岛礼盒-类别规划.json"}
        self.keys = {}
        self.data = {}
        for num, name in enumerate(("second", "third", "fourth", "fifth", "sixth"), 2):
            scope = str(num)
            self.paths[scope] = root / f"新岛礼盒-UR审核-{num}.json"
            self.data[scope] = read(self.paths[scope], {})
            keys = self.keys[scope] = set()
            for row in rows(name):
                index = 5 if num == 2 else 7
                suffix = row[index] if len(row) > index else None
                keys.add(row[0] + ("/" + suffix if suffix else ""))

        original = read(self.paths["plan"], [])
        labels = {}
        plan = {}
        cards = rows("ideas") + [[k, name, "暂时排除"] for k, name, *_ in rows("third")] + rows("moreIdeas")
        for key, label, tier, *_ in cards:
            labels[key] = label
            plan[key] = tier
        for row in original:
            key, tier = row["id"], row["稀有度"]
            if key not in plan or tier not in (*TIERS, "候选"):
                raise ValueError(f"Unrecognized saved category or tier for {key}")
            plan[key] = "" if tier == "候选" else tier
        self.labels = labels
        self.data["plan"] = plan
        if original != self.export(plan):
            write(self.paths["plan"], self.export(plan))

    def export(self, plan):
        return [{"id": k, "类别": self.labels[k], "稀有度": v or "候选"} for k, v in plan.items()]

    def page(self):
        with self.lock:
            state = json.dumps(self.data, ensure_ascii=False).replace("<", "\\u003c")
        return self.html.replace("const workspace = null;", f"const workspace = {state};").encode()

    def change(self, scope, key, value):
        if scope == "plan":
            if key not in self.labels or value not in TIERS:
                raise ValueError
        elif (key not in self.keys[scope] or not isinstance(value, dict)
              or set(value) != {"quantity", "state"} or value["state"] not in ("in", "out", "pending")
              or type(value["quantity"]) is not int or not 1 <= value["quantity"] <= 2**53 - 1):
            raise ValueError
        with self.lock:
            if self.data[scope].get(key) == value:
                return
            updated = {**self.data[scope], key: value}
            write(self.paths[scope], self.export(updated) if scope == "plan" else updated)
            self.data[scope] = updated


class Handler(BaseHTTPRequestHandler):
    def allowed(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if not self.allowed() or urlsplit(self.path).path != "/":
            return self.send_error(404)
        page = self.server.planner.page()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def do_POST(self):
        if (not self.allowed() or self.path != "/save"
                or self.headers.get("Origin") != "http://" + self.headers["Host"]
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                return self.send_error(413)
            data = json.loads(self.rfile.read(size))
            self.server.planner.change(data["scope"], data["key"], data["value"])
        except (KeyError, TypeError, ValueError):
            return self.send_error(400)
        except OSError:
            return self.send_error(503)
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--exports", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18771)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.planner = Planner(args.exports)
        server.serve_forever()
