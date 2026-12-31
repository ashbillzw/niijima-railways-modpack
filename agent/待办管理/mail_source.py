"""只读列出官网收件，按接收顺序传回尚未导入的 ZIP。也可在本机目录运行。"""
import json
from pathlib import Path
import re
import sys


MAX_ARCHIVE = 11 * 1024 * 1024  # 官网 maxArchiveBytes
FILENAME = re.compile(r"(feedback|journal)-\d{13}-[0-9a-f]{32}\.zip", re.ASCII)


def unseen(root, known):
    pending = []
    for prefix in ("feedback", "journal"):
        for path in (Path(root) / (prefix + "-inbox")).iterdir():
            match = FILENAME.fullmatch(path.name)
            if (not match or match[1] != prefix or path.name in known
                    or path.is_symlink() or not path.is_file()):
                continue
            stat = path.stat()
            if 0 < stat.st_size <= MAX_ARCHIVE:
                pending.append((stat.st_mtime_ns, path))
    for _, path in sorted(pending):
        with path.open("rb") as stream:
            content = stream.read(MAX_ARCHIVE + 1)
        if 0 < len(content) <= MAX_ARCHIVE:
            yield path.name, content


def send(root, known):
    out = sys.stdout.buffer
    for name, content in unseen(root, set(known)):
        out.write(json.dumps([name, len(content)]).encode("ascii") + b"\n")
        out.write(content)
