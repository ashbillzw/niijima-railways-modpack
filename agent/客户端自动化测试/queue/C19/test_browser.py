"""Run the real opening player in two isolated, muted, headless Chrome launches on Windows."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import time


HERE = Path(__file__).resolve().parent
PLAYER = HERE.parents[2] / "web/niijima/dist/opening.html"
DEBUT = "bg-video-56-zenzenzense.mp4"
CLIPS = ["a.mp4", "b.mp4", "c.mp4", DEBUT]
ALBUM = "/bg-video-album/"
CSP = ("default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'; "
       "script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-src 'self'; "
       "connect-src 'self'; media-src 'self'; img-src 'self'")


class Fixture(BaseHTTPRequestHandler):
    """No filesystem mapping or outbound transport. Reject nonlocal hosts and proxy traffic."""

    def log_message(self, *args):
        pass

    def reply(self, status, data=b"", mime="text/plain", **headers):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()
        if data:
            self.wfile.write(data)

    def local(self):
        return self.headers.get("Host") == self.server.address and self.path.startswith("/")

    def do_CONNECT(self):
        self.reply(403)

    def do_GET(self):
        site = self.server
        if not self.local():
            return self.reply(403)
        if self.path == "/":
            # Keep the load event pending while the async probe runs. Chrome exits on --dump-dom.
            body = (f'<!doctype html><body data-phase="{site.phase}" data-marks="{site.marks}">'
                    '<img src="/hold" width="1" height="1"><script src="/probe.js"></script></body>')
            return self.reply(200, body.encode(), "text/html; charset=utf-8")
        if self.path == "/hold":
            site.done.wait(35)
            return self.reply(204)
        if self.path == "/probe.js":
            return self.reply(200, site.probe, "application/javascript; charset=utf-8")
        if self.path == "/v3/opening.html?in_game=1":
            return self.reply(200, site.page, "text/html; charset=utf-8")
        if self.path == ALBUM:
            mode = site.mode
            site.trace.append("listing:" + mode)
            if mode == "disconnected":
                # Simulate a real transport failure for the listing only, never system-wide.
                self.close_connection = True
                return
            links = CLIPS + ["a.mp4", "../other.mp4", "bad.mp4?redirect", "index.html"]
            html = "".join(f'<a href="{name}">{name}</a>' for name in links)
            return self.reply(200, html.encode(), "text/html")
        name = self.path.removeprefix(ALBUM)
        if self.path.startswith(ALBUM) and name in CLIPS:
            site.trace.append("media:" + name)
            if name == DEBUT and site.mode == "broken":
                return self.reply(404)
            data = site.video
            if "Range" not in self.headers:
                return self.reply(200, data, "video/mp4", **{"Accept-Ranges": "bytes"})
            match = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers["Range"])
            if not match:
                return self.reply(416)
            start = int(match[1])
            end = min(int(match[2] or len(data) - 1), len(data) - 1)
            if start > end:
                return self.reply(416)
            return self.reply(206, data[start:end + 1], "video/mp4", **{
                "Accept-Ranges": "bytes", "Content-Range": f"bytes {start}-{end}/{len(data)}"})
        # Static images and fonts are irrelevant. Do not follow the player's original URLs.
        self.reply(204)

    def do_POST(self):
        site = self.server
        if not self.local() or self.headers.get("Origin") != "http://" + site.address:
            return self.reply(403)
        size = int(self.headers.get("Content-Length", 0))
        if not 0 < size <= 16384:
            return self.reply(400)
        body = json.loads(self.rfile.read(size))
        if self.path in ("/mode/online", "/mode/disconnected", "/mode/broken"):
            site.mode = self.path.rsplit("/", 1)[1]
        elif self.path == "/complete" and body.get("phase") == site.phase and site.result is None:
            site.result = body
            site.done.set()
        else:
            return self.reply(400)
        self.reply(204)


def chrome(args):
    """Assign suspended Chrome to a private Windows job before it can create children."""
    import _winapi
    import ctypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = ctypes.c_void_p
    kernel.CreateJobObjectW.restype = handle
    kernel.ResumeThread.restype = ctypes.c_uint32
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    process = thread = None
    try:
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = subprocess.SW_HIDE
        flags = subprocess.CREATE_NO_WINDOW | 0x00000004  # CREATE_SUSPENDED
        process, thread, _, _ = _winapi.CreateProcess(
            str(args[0]), subprocess.list2cmdline(args), None, None, False, flags, None, None, info)
        if not kernel.AssignProcessToJobObject(handle(job), handle(process)):
            error = ctypes.get_last_error()
            _winapi.TerminateProcess(process, 1)
            raise ctypes.WinError(error)
        if kernel.ResumeThread(handle(thread)) == 0xFFFFFFFF:
            raise ctypes.WinError(ctypes.get_last_error())
        if _winapi.WaitForSingleObject(process, 40000) == _winapi.WAIT_TIMEOUT:
            raise TimeoutError("Chrome did not finish within 40 seconds")
        status = _winapi.GetExitCodeProcess(process)
        if status:
            raise RuntimeError(f"Chrome exited with code {status}")
    finally:
        # Never look up or terminate anything by program name, profile or PID.
        kernel.TerminateJobObject(handle(job), 1)
        if process:
            _winapi.WaitForSingleObject(process, 2000)
        for value in (thread, process, job):
            if value:
                _winapi.CloseHandle(value)


def run_phase(browser, profile, site, phase, results):
    site.phase, site.mode, site.result = phase, "disconnected", None
    site.done, site.trace = threading.Event(), []
    row = {"phase": phase, "http": site.trace}
    results.append(row)
    origin = "http://" + site.address
    start = time.monotonic()
    try:
        chrome([browser, "--headless=new", "--dump-dom", "--mute-audio", "--disable-gpu",
                f"--user-data-dir={profile}", "--profile-directory=C19", "--no-first-run",
                "--no-default-browser-check", "--disable-default-apps", "--disable-extensions",
                "--disable-background-networking", "--disable-component-update", "--disable-sync",
                "--disable-quic", "--disable-breakpad", "--disable-features=MediaRouter,OptimizationHints",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                "--proxy-server=" + origin, "--proxy-bypass-list=127.0.0.1",
                "--disable-background-timer-throttling", "--disable-renderer-backgrounding", origin + "/"])
    finally:
        row.update(seconds=round(time.monotonic() - start, 3), browser=site.result)
    if not site.result or site.result.get("ok") is not True or site.result.get("marks") != 1:
        raise RuntimeError(f"{phase} failed or did not return its report")
    if "listing:disconnected" not in site.trace or "listing:online" not in site.trace:
        raise RuntimeError(f"{phase} did not exercise the playlist failure and recovery")
    site.marks = site.result["marks"]


def exercise(options, temp, report):
    source = PLAYER.read_bytes()
    if source.count(b"<head>") != 1:
        raise ValueError("opening.html must have a single head element")
    report["openingHtmlSha256"] = hashlib.sha256(source).hexdigest()
    clip = temp / "silent.mp4"
    subprocess.run([options.ffmpeg, "-nostdin", "-loglevel", "error", "-f", "lavfi",
                    "-i", "color=c=blue:s=128x72:r=12:d=3", "-an", "-threads", "1", "-c:v", "libx264",
                    "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", clip],
                   stdin=subprocess.DEVNULL, check=True, timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as site:
        site.address = f"127.0.0.1:{site.server_port}"
        site.video = clip.read_bytes()
        site.probe = (HERE / "browser-probe.js").read_bytes()
        site.page = source.replace(b"<head>", b'<head><script src="/probe.js"></script>', 1)
        site.marks = 0
        worker = threading.Thread(target=site.serve_forever, daemon=True)
        worker.start()
        try:
            for phase in ("fresh", "restart"):
                run_phase(options.chrome, temp / "profile", site, phase, report["runs"])
        finally:
            site.shutdown()
            worker.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome", type=Path, required=True)
    parser.add_argument("--ffmpeg", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    options = parser.parse_args()
    for path in (options.chrome, options.ffmpeg, options.results):
        if not path.is_absolute() or path.drive.startswith("\\\\"):
            parser.error("Supply absolute paths on a local Windows drive")
    if options.results.resolve().is_relative_to(HERE.parents[3]):
        parser.error("Keep results outside the modpack repository")
    options.results.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="c19-browser-", dir=options.results))
    report = {"ok": False, "runs": []}
    try:
        with tempfile.TemporaryDirectory(dir=output) as temp:
            exercise(options, Path(temp), report)
        report["ok"] = True
    except Exception as exc:
        report["error"] = str(exc)
    finally:
        result = output / "report.json"
        result.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(result)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
