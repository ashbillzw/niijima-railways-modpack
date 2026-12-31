"""Read both local servers. Publish names only, without RCON or game writes."""
import argparse
import gzip
import json
import os
import re
import sys
import time
from pathlib import Path
from uuid import UUID

NAME = r"[A-Za-z0-9_]{1,16}"
META = re.compile(r"^\[[^\]]+\] \[([^]]+)/INFO\](?: \[([\w.$]+)(?:/[\w.$]*)?\])?: (.*)$")
AUTH = re.compile(rf"UUID of player ({NAME}) is ([a-fA-F0-9-]{{36}})$")
JOIN = re.compile(rf"({NAME})\[[^]]*\] logged in with entity id -?\d+ at ")
EXIT = re.compile(rf"({NAME}) (?:lost connection:|left the game)")
ARCHIVE = re.compile(r"(\d{4}-\d\d-\d\d)-(\d+)\.log(?:\.gz)?$")


def put(path, data, mode):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, separators=(",", ":")), encoding="utf8")
    tmp.chmod(mode)
    tmp.replace(path)


def online_count(path):
    """Use the same 15 s freshness window as the website, across service users."""
    try:
        sample = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return None
    if not isinstance(sample, dict) or sample.get("running") is not True:
        return None
    stamp, count = sample.get("sampledAt"), sample.get("onlinePlayers")
    if type(stamp) is int and 0 <= time.time() * 1000 - stamp <= 15000 and type(count) is int:
        return count
    return None


class Roster:
    def __init__(self, server, state):
        self.server = server
        self.logs = server / "logs"
        self.state = state / (server.name + ".json")
        saved = json.loads(self.state.read_text()) if self.state.exists() else {}
        self.people = saved.get("people", {})
        self.archives = set(saved.get("archives", []))
        self.dirty = False
        self.cache_time = None
        self.reset()
        self.scan_archives()
        self.merge_cache()

    def reset(self):
        self.ready = False
        self.live = set()
        self.auth = {}
        self.offset = 0
        self.last_line = b""
        self.identity = None

    def remember(self, name, uid=None):
        key = name.lower()
        if uid:
            try:
                uid = UUID(uid).hex
            except ValueError:
                uid = None
        for old, known in self.people.items():
            if known.lower() == key:
                if not uid and len(old) == 32:
                    uid = old
                del self.people[old]
                break
        key = uid or key
        self.people.pop(key, None)
        self.people[key] = name
        self.dirty = True

    def merge_cache(self):
        # A profile lookup alone is not evidence that the player joined.
        path = self.server / "usercache.json"
        if not path.exists() or self.cache_time == path.stat().st_mtime_ns:
            return
        stamp = path.stat().st_mtime_ns
        folder = self.server / (self.server.name + "_world") / "playerdata"
        older = {}
        for row in json.loads(path.read_text(encoding="utf8")):
            try:
                uid = UUID(row["uuid"])
                name = row["name"]
                if not re.fullmatch(NAME, name) or not (folder / f"{uid}.dat").is_file():
                    continue
            except (KeyError, ValueError, TypeError, AttributeError):
                continue
            if uid.hex in self.people:
                continue
            # Upgrade a name-only log entry without changing its position.
            if name.lower() in self.people:
                self.people = {uid.hex if k == name.lower() else k: v for k, v in self.people.items()}
                self.dirty = True
            else:
                older[uid.hex] = name
        if older:
            self.people = {**dict(reversed(older.items())), **self.people}
            self.dirty = True
        self.cache_time = stamp

    def consume(self, line):
        m = META.match(line.rstrip())
        if not m:
            return
        thread, logger, msg = m.groups()
        if thread.startswith("User Authenticator") and (m := AUTH.fullmatch(msg)):
            self.auth[m[1].lower()] = m[2]
            return
        if thread != "Server thread":
            return
        if logger and logger.split(".")[-1] not in {
                "minecraft", "PlayerList", "ServerGamePacketListenerImpl", "MinecraftServer", "DedicatedServer"}:
            return
        if m := JOIN.match(msg):
            name = m[1]
            self.remember(name, self.auth.pop(name.lower(), None))
            self.live.add(name.lower())
        elif m := EXIT.match(msg):
            self.live.discard(m[1].lower())
        elif msg.startswith("Done ("):
            self.ready = True
        elif msg.startswith(("Stopping server", "Starting minecraft server version")):
            self.ready = False
            self.live.clear()

    def scan_archives(self):
        paths = []
        for p in self.logs.glob("*.log*"):
            match = ARCHIVE.fullmatch(p.name)
            if match and p.name not in self.archives:
                paths.append((match[1], int(match[2]), p))
        for _, _, path in sorted(paths):
            self.reset()
            try:
                with (gzip.open if path.suffix == ".gz" else open)(path, "rb") as f:
                    for raw in f:
                        if b"UUID of player " in raw or b"logged in with entity id " in raw:
                            self.consume(raw.decode("utf8", errors="replace").rstrip("\r\n"))
                self.archives.add(path.name)
                self.dirty = True
            except (OSError, EOFError) as exc:
                print(self.server.name, path.name, type(exc).__name__, file=sys.stderr)
        self.reset()

    def read(self, expected_online=None):
        path = self.logs / "latest.log"
        if path.is_file():
            with path.open("rb") as f:
                info = os.fstat(f.fileno())
                identity = (info.st_dev, info.st_ino)
                # Rotation can truncate and refill the same inode between polls.
                f.seek(max(0, self.offset - len(self.last_line)))
                if self.identity != identity or f.read(len(self.last_line)) != self.last_line:
                    if self.identity is not None:
                        self.scan_archives()
                    self.reset()
                    self.identity = identity
                f.seek(self.offset)
                for raw in f:
                    if not raw.endswith(b"\n"):
                        break
                    self.consume(raw.decode("utf8", errors="replace"))
                    self.offset += len(raw)
                    self.last_line = raw[-128:]
        else:
            self.ready = False
        self.merge_cache()
        if self.dirty:
            put(self.state, {"people": self.people, "archives": sorted(self.archives)}, 0o600)
            self.dirty = False
        online = self.live if self.ready and len(self.live) == expected_online else None
        names = {name.lower(): name for name in self.people.values()}
        return {"updated": int(time.time()),
                "online": None if online is None else sorted((names[k] for k in online if k in names), key=str.lower),
                "history": [v for k, v in reversed(names.items()) if not online or k not in online]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("servers", "state", "output"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument("--status", type=Path, default=Path("/var/www/minecraft-backup/v3/status"))
    args = parser.parse_args()
    if args.state.resolve().is_relative_to(args.output.resolve()):
        parser.error("Keep private state outside the web directory")
    args.state.mkdir(mode=0o700, parents=True, exist_ok=True)
    rosters = {}
    while True:
        for sid in ("create-cn", "train-cn"):
            try:
                server = args.servers / sid
                if not (server / "logs").is_dir():
                    raise FileNotFoundError(sid)
                if sid not in rosters:
                    rosters[sid] = Roster(server, args.state)
                count = online_count(args.status / (sid + ".json"))
                put(args.output / (sid + ".json"), rosters[sid].read(count), 0o644)
            except (OSError, ValueError, EOFError) as exc:
                print(sid, type(exc).__name__, file=sys.stderr)
        time.sleep(15)


if __name__ == "__main__":
    main()
