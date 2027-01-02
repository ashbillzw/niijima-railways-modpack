"""Write the public maintenance notice independently of the game processes."""
import argparse
import json
import os
import time
from datetime import datetime
from pathlib import Path

SERVERS = ("create-cn", "train-cn")
MAX_INTEGER = 2**53 - 1  # JavaScript Number.isSafeInteger


def valid_number(value):
    return type(value) is int and 0 <= value <= MAX_INTEGER


def validate(data):
    if (not isinstance(data, dict) or set(data) != {"rev", "servers"}
            or not valid_number(data["rev"]) or not isinstance(data["servers"], dict)):
        raise ValueError("Invalid maintenance snapshot or revision")
    for server, entry in data["servers"].items():
        if (server not in SERVERS or not isinstance(entry, dict)
                or set(entry) != {"reason", "until"} or (entry["until"] is not None and not valid_number(entry["until"]))
                or not isinstance(entry["reason"], str) or not entry["reason"].strip()):
            raise ValueError("Invalid maintenance notice")


def update(directory, action, server=None, reason=None, until=None):
    """A single writer owns the staging slot until the atomic replacement."""
    target = directory / "maintenance.json"
    staging = directory / ".maintenance.next"
    output = staging.open("x", encoding="utf-8", newline="\n")
    try:
        with output:
            if target.is_symlink():
                raise ValueError("Expected a regular maintenance.json file")
            if action == "init":
                if target.exists():
                    raise FileExistsError(target)
                data = {"rev": 0, "servers": {}}
            else:
                data = json.loads(target.read_text(encoding="utf-8"))
                validate(data)
                if server not in SERVERS:
                    raise ValueError("Unknown server")
                if action == "set":
                    expiry = None
                    if until is not None:
                        if until.utcoffset() is None:
                            raise ValueError("Include the time zone in --until")
                        expiry = int(until.timestamp() * 1000)
                        if expiry <= time.time_ns() // 1_000_000:
                            raise ValueError("--until must be in the future")
                    data["servers"][server] = {"reason": reason.strip(), "until": expiry}
                elif action == "clear":
                    data["servers"].pop(server, None)
                else:
                    raise ValueError("Unknown action")
            data["rev"] += 1
            validate(data)
            json.dump(data, output, ensure_ascii=False, separators=(",", ":"))
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(staging, target)
    except BaseException:
        staging.unlink(missing_ok=True)
        raise
    return data["rev"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Existing status directory")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("init", help="Create an empty file once")
    publish = sub.add_parser("set", help="Set one approved public notice")
    publish.add_argument("server", choices=SERVERS)
    publish.add_argument("--reason", required=True)
    publish.add_argument("--until", type=datetime.fromisoformat,
                         help="Optional (default: manual clear). ISO 8601 with offset, e.g. 2030-01-02T21:00:00+08:00")
    sub.add_parser("clear", help="Remove one notice").add_argument("server", choices=SERVERS)
    try:
        print("maintenance.json rev", update(**vars(parser.parse_args())))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
