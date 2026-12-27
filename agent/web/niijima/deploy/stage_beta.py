"""Stage the two v3 files needed for launcher-only beta access. Never upload."""
import argparse
import hashlib
from html import escape
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parents[1] / "dist"


def verify_setup(setup, release):
    payload = subprocess.check_output(["7z", "x", "-so", str(setup.resolve()), "niijima-launcher.exe"])
    if not payload.startswith(b"MZ") or payload != release.read_bytes():
        raise ValueError("Setup does not contain the selected launcher Release")
    print("Installer SHA256", hashlib.sha256(setup.read_bytes()).hexdigest())
    print("Launcher SHA256", hashlib.sha256(payload).hexdigest())


def stage(output, url):
    link = urlsplit(url)
    if (link.scheme != "https" or not link.hostname or link.username is not None or link.fragment
            or any(c.isspace() or c == "\\" for c in url) or not link.path.lower().endswith(".exe")):
        raise ValueError("An HTTPS installer URL is required")
    page = (SITE / "download/index.html").read_text(encoding="utf8")
    target = 'class="action card-download primary" role="link" aria-disabled="true" aria-label="下载新岛启动器"'
    opening = (SITE / "opening.html").read_bytes()
    if page.count(target) != 1 or b"openingHistory" not in opening:
        raise ValueError("Review the changed download page or missing history support")
    anchor = f'class="action card-download primary" href="{escape(url, quote=True)}" aria-label="下载新岛启动器"'
    if output.resolve().is_relative_to(SITE.resolve()):
        raise ValueError("Use an independent staging folder")
    output.mkdir(parents=True, exist_ok=False)
    (output / "download").mkdir()
    (output / "download/index.html").write_bytes(page.replace(target, anchor).encode())
    (output / "opening.html").write_bytes(opening)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("setup", type=Path)
    parser.add_argument("release", type=Path)
    parser.add_argument("url")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    verify_setup(args.setup, args.release)
    stage(args.output, args.url)
