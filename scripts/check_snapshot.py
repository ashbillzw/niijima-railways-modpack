"""Compare two unpacked, stopped dual-server trees without starting or modifying them."""
import argparse
from collections import Counter
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "updater"))
from update import SERVERS, digest, verify


def inventory(root):
    result = {}
    def walk(path):
        info = path.lstat()
        rel = path.relative_to(root).as_posix()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Link in snapshot: {rel}")
        if stat.S_ISDIR(info.st_mode):
            result[rel] = None
            for child in path.iterdir():
                walk(child)
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            result[rel] = digest(path)
        else:
            raise ValueError(f"Unsupported or shared file: {rel}")
    for server in SERVERS:
        walk(root / server)
        for entry in ("server.properties", server + "_world/level.dat"):
            path = root / server / entry
            if not path.is_file() or path.stat().st_size == 0:
                raise ValueError(f"Incomplete copy: {server}/{entry}")
    return result


def compare(snapshot, restored):
    if (snapshot == restored or snapshot in restored.parents or restored in snapshot.parents
            or snapshot.samefile(restored)):
        raise ValueError("Expected independent directories")
    original = inventory(snapshot)
    copy = inventory(restored)
    missing = original.keys() - copy.keys()
    added = copy.keys() - original.keys()
    changed = [name for name in original.keys() & copy.keys() if original[name] != copy[name]]
    if missing or added or changed:
        raise ValueError(f"Restoration differs: {len(missing)} missing, {len(added)} extra, {len(changed)} changed")
    print("MATCH", len(original), "entries including directories")
    return original


def review_files(original, release, sha):
    meta = verify(release, sha)
    for server in SERVERS:
        entries = {}
        for layer in ("shared", server):
            entries.update({key.split("/", 1)[1]: spec["sha256"] for key, spec in meta["files"].items()
                            if key.startswith(layer + "/")})
        previous = {key.split("/", 1)[1]: value for key, value in original.items()
                    if value is not None and key.startswith(server + "/")}
        resets = tuple(d + "/" for d in meta["delete"]["shared"] + meta["delete"][server])
        counts = Counter()
        for name in sorted(previous.keys() | entries.keys()):
            if name not in entries:
                if name.startswith(resets):
                    counts["remove"] += 1
                    print(server, "REMOVE", name)
                continue
            status = "add" if name not in previous else "same" if previous[name] == entries[name] else "changed"
            counts[status] += 1
            if status == "changed" and not name.startswith(resets):
                # Compare source bytes, before the updater merges the on-site exceptions.
                print(server, "CHECK", name)
        print(server, dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("restored", type=Path)
    parser.add_argument("--release", type=Path)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if bool(args.release) != bool(args.sha256):
        parser.error("Specify --release and --sha256 together")
    original = compare(args.snapshot.resolve(), args.restored.resolve())
    if args.release:
        review_files(original, args.release, args.sha256)
