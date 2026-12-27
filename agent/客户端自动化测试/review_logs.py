"""Index Forge ERROR/FATAL events and Java traces without copying log messages."""
import argparse
import gzip
import hashlib
import re
from collections import Counter
from pathlib import Path

HEADER = re.compile(r"\[(?:[^\]]+/)?(TRACE|DEBUG|INFO|WARN|ERROR|FATAL)\](?: \[([^\]]+)\])?:?\s*")
TRACE = re.compile(r"^\s*(?:Caused by:|Suppressed:|Exception in thread |at [\w.$/<>]+\(|"
                   r"(?:[\w$]+\.)*[\w$]*(?:Exception|Throwable|Error)(?:$|:))")
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def events(lines):
    # A Forge record may contain missing IDs, a trace and several nested causes.
    level, origin, start, body = "", "", 1, []
    for number, line in enumerate(lines, 1):
        line = ANSI.sub("", line.rstrip())
        header = HEADER.search(line) if line.startswith("[") else None
        if header:
            if body:
                yield level, origin, start, body
            level, origin = header.groups()
            start, body = number, [line[header.end():]]
        elif line:
            body.append(line)
    if body:
        yield level, origin, start, body


def scan(path):
    groups = {}
    counts = Counter()
    opened = gzip.open if path.suffix == ".gz" else open
    with opened(path, "rt", encoding="utf-8-sig", errors="replace") as stream:
        for level, origin, line, body in events(stream):
            if level:
                counts["headers"] += 1
            if level in ("ERROR", "FATAL"):
                kind = level
            elif any(TRACE.match(s) for s in body):
                kind = "TRACEBACK"
            else:
                continue
            counts[kind] += 1
            # Retain different IDs and causes. Never merge solely by mod or severity.
            key = "\n".join([kind, origin or "", *body])
            digest = hashlib.sha256(key.encode()).hexdigest()[:16]
            groups.setdefault((kind, digest), []).append(line)
    return counts, groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path)
    args = parser.parse_args()
    for index, path in enumerate(args.logs, 1):
        try:
            counts, groups = scan(path)
        except (OSError, EOFError) as exc:
            parser.error(f"log {index}: {type(exc).__name__}")
        if not counts["headers"] and not groups:
            parser.error(f"log {index}: empty or unrecognized log format")
        print(f"log {index}  ERROR={counts['ERROR']}  FATAL={counts['FATAL']}  "
              f"TRACEBACK={counts['TRACEBACK']}  groups={len(groups)}")
        for (kind, digest), lines in groups.items():
            print(f"  {kind} {digest}  count={len(lines)}  lines={','.join(map(str, lines))}")


if __name__ == "__main__":
    main()
