"""Inspect completed, dedicated test installations. Never touches browser settings or contacts servers."""
import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def scripts(page):
    return [body.replace(b"\r\n", b"\n").strip()
            for body in re.findall(rb"<script(?:\s[^>]*)?>(.*?)</script>", page, re.S)
            if b"firstOpening" in body]


def response(cache, address, size):
    # Chromium blockfile entries store a small body inline in a data_N block or a separate f_NNNNNN.
    kind = (address >> 28) & 7
    if not address & 0x80000000 or not 0 < size <= 1024 * 1024:
        return b""
    if kind == 0:
        file, start = cache / f"f_{address & 0x0fffffff:06x}", 0
    elif kind in (2, 3, 4):
        block = {2: 256, 3: 1024, 4: 4096}[kind]
        file = cache / f"data_{(address >> 16) & 255}"
        start = 8192 + (address & 65535) * block
    else:
        return b""
    with file.open("rb") as stream:
        stream.seek(start)
        data = stream.read(size)
    return gzip.decompress(data) if data.startswith(b"\x1f\x8b") else data


def observed(data_dir, receipt, expected):
    installed = read(receipt / "installed.json")
    game = Path(installed["gameRoot"]).resolve()
    plan = read(receipt / "plan.json")
    source = game / ".niijima-test" / plan["run"] / "plan.json"
    if (not game.is_relative_to((data_dir / "instances").resolve())
            or not (receipt / "stopped").is_file()
            or plan["run"] != receipt.name
            or "iconKey=niijima-auto-test" not in (game.parent / "instance.cfg").read_text(encoding="utf-8-sig").splitlines()
            or read(source) != plan):
        raise ValueError("Require a stopped, dedicated test installation with matching receipts")
    start = source.stat().st_mtime_ns // 1000
    stop = (receipt / "stopped").stat().st_mtime_ns // 1000
    cache = game / "mods/mcef-cache/Cache/Cache_Data"
    entries = (cache / "data_1").read_bytes()
    openings, videos = [], []
    for off in range(8192, len(entries) - 255, 256):
        state = struct.unpack_from("<I", entries, off + 20)[0]
        stamp, key_len, long_key, headers, size = struct.unpack_from("<qIIII", entries, off + 24)
        stamp -= 11644473600000000  # Chromium microseconds since 1601, converted to Unix microseconds.
        if state or long_key or not headers or not 0 < key_len <= 160 or not start <= stamp <= stop:
            continue
        key = entries[off + 96:off + 96 + key_len]
        if b"/v3/opening.html" in key:
            address = struct.unpack_from("<I", entries, off + 60)[0]
            openings.append((stamp, scripts(response(cache, address, size)) == [expected]))
        match = re.search(rb"/bg-video-album/bg-video-(\d+)[-\w.]*\.mp4(?:$|\?)", key)
        if match:
            videos.append((stamp, int(match[1])))
    marker = game / ".niijima-opening-1.6"
    written = marker.stat().st_mtime_ns // 1000 if marker.is_file() else 0
    videos.sort()
    openings.sort()

    def utc(microseconds):
        return datetime.fromtimestamp(microseconds / 1_000_000, timezone.utc).isoformat()

    return game, {
        "run": plan["run"], "version": installed["version"],
        "openingScriptMatch": openings[0][1] if openings else None,
        "firstRequest": videos[0][1] if videos else None,
        "requests": [{"time": utc(stamp), "number": n} for stamp, n in videos],
        "markerDuringRun": start <= written <= stop,
        "markerTime": utc(written) if start <= written <= stop else None,
        "firstRequestBeforeMarker": videos[0][0] <= written <= stop if videos else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("results", type=Path, nargs="+")
    args = parser.parse_args()
    page = Path(__file__).resolve().parents[3] / "web/niijima/dist/opening.html"
    expected, = scripts(page.read_bytes())
    rows, seen = [], set()
    for directory in args.results:
        game, row = observed(args.data_dir, directory, expected)
        if game in seen:
            raise ValueError("Each result must come from a different installation")
        seen.add(game)
        rows.append(row)
    ok = all(row["openingScriptMatch"] and row["firstRequest"] == 56
             and row["markerDuringRun"] and row["firstRequestBeforeMarker"] for row in rows)
    print(json.dumps({"expectedScriptSha256": hashlib.sha256(expected).hexdigest(),
                      "instances": len(seen), "firstPlayEvidence": ok, "observations": rows}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
