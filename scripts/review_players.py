"""Pre-1.6 private audit only. Read stopped copies, never install clocks or grant access."""
import argparse
import calendar
import gzip
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
import re
import sys

from nbt import nbt

ZONE = timezone(timedelta(hours=8))
MODE = re.compile(r"(?:\[[^]]+: )?Set (\w+)'s game mode to (Survival|Adventure|Spectator|Creative) Mode\]?$")


def veteran(first, ticks, cutoff):
    if ticks <= 72000 or not first:
        return False
    dt = datetime.fromtimestamp(first / 1000, ZONE)
    month = dt.month % 12 + 1
    year = dt.year + (month == 1)
    return dt.replace(year=year, month=month, day=min(dt.day, calendar.monthrange(year, month)[1])) < cutoff


def read_history(tool, logs):
    history, changes = {}, {}
    for path in sorted(logs.iterdir()):
        if not path.name.endswith((".log", ".log.gz")) or path.name.startswith("debug"):
            continue
        tool.scan(path, history, ZONE)
        # Only vanilla server feedback, never chat. Hints by name are not proof of access.
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf8", errors="replace") as stream:
            for line in stream:
                if "'s game mode to " not in line:
                    continue
                head = tool.HEADER.fullmatch(line.rstrip("\r\n"))
                if head and head[2] == "Server thread" and (match := MODE.fullmatch(head[4])):
                    changes.setdefault(match[1], set()).add((head[1], match[2]))
    return history, changes


def audit(tool, base, sid, cutoff, shared):
    main = sid == "create-cn"
    world = base / sid / (sid + "_world")
    if not (world / "level.dat").is_file():
        raise ValueError(f"Missing world: {world}")
    history, changes = read_history(tool, base / sid / "logs")
    path = world / "data/trainresync_sponsorship.dat"
    clocks = nbt.NBTFile(str(path))["data"]["players"] if path.exists() else {}
    saves = tool.player_files(world, "playerdata", ".dat")
    stats = tool.player_files(world, "stats", ".json")
    progress = tool.player_files(world, "advancements", ".json")
    rows, letters = {}, {}
    for uid in sorted(set(clocks.keys()) | saves.keys() | stats.keys() | history.keys() | progress.keys()):
        saved = nbt.NBTFile(str(saves[uid])) if uid in saves else {}
        mode = saved["playerGameType"].value if "playerGameType" in saved else None
        legacy = saved.get("ForgeData", {}).get("PlayerPersisted", {}).get("trainresync:sponsorship", {})
        spectator = legacy["spectatorTicks"].value if "spectatorTicks" in legacy else 0
        vanilla = 0
        if uid in stats:
            vanilla = json.loads(stats[uid].read_bytes()).get("stats", {}).get("minecraft:custom", {}).get("minecraft:play_time", 0)
        entry = history.get(uid, {})
        online = tool.active_ticks(entry.get("intervals", []))
        record = clocks[uid] if uid in clocks else nbt.TAG_Compound()
        reasons = []
        if any(k in record for k in ("pre16Profile", "welcomeSent", "welcomePending")):
            reasons.append("legacy-mail-format")
        if uid in clocks:
            first, ticks = record["firstSeen"].value, record["playedTicks"].value
            if first <= 0 or ticks < 0:
                raise ValueError(f"Invalid clock: {sid}/{uid}")
        else:
            seen = [entry.get("firstSeen")]
            if "firstSeen" in legacy:
                seen.append(legacy["firstSeen"].value)
            if uid in progress:
                seen.append(tool.advancement_time(progress[uid]))
            first = min((t for t in seen if t and t > 0), default=None)
            ticks = max(0, vanilla - spectator)
            if vanilla <= 0 and online:
                reasons.append("online-only")
            # Reproduce the old letter evidence, without crediting these ticks for access.
            record["playedTicks"] = nbt.TAG_Long(max(0, (vanilla if vanilla > 0 else online) - spectator))
        if mode == (0 if main else 1):
            record["pre16Released"] = nbt.TAG_Byte(1)
        released = any(k in record and record[k].value for k in ("adminReleased", "pre16Released"))
        sponsored = "sponsoredOnce" in record and record["sponsoredOnce"].value
        rank = 2 if veteran(first, ticks, cutoff) else int(released or (ticks >= 36000 if main else bool(sponsored)))
        if mode == (3 if main else 2) and ticks >= 36000:
            reasons.append("waiting-mode-with-time")
        if mode is None and (rank or online):
            reasons.append("missing-player-mode")
        if main:
            tool.classify_welcome(uid, record, mode, vanilla, spectator, entry, letters)
            if uid in letters:
                reasons.append("letter")
        name = entry.get("name")
        rows[uid] = dict(name=name, mode=mode, modeHints=sorted(changes.get(name, ())),
                         clockTicks=ticks if uid in clocks else None, vanillaTicks=vanilla,
                         spectatorTicks=spectator, onlineTicks=online, firstSeen=first,
                         localRank=rank, effectiveRank=max(rank, shared.get(uid, 0)), review=reasons)
    return rows, {k: dict(v, letter=None) for k, v in letters.items()}


def run(tool, base, out, cutoff):
    if out.resolve().is_relative_to(base.resolve()) or cutoff.tzinfo is None:
        raise ValueError("Use a separate report directory and a timestamp with UTC offset")
    reports, shared = {}, {}
    for sid in ("create-cn", "train-cn"):
        rows, letters = audit(tool, base, sid, cutoff, shared)
        reports[sid + "-audit"] = rows
        reports[sid + "-review"] = {k: v for k, v in rows.items() if v["review"]}
        if sid == "create-cn":
            shared = {k: v["localRank"] for k, v in rows.items()}
            reports["welcome-review"] = letters
        print(sid, len(rows), "records,", len(reports[sid + "-review"]), "review")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, body in reports.items():
        (out / (name + ".json")).write_text(json.dumps(body, indent=2, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tools", type=Path, required=True, help="Trusted legacy tools directory containing prepare_sponsorship.py")
    parser.add_argument("--as-of", type=datetime.fromisoformat, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.tools.resolve()))
    import prepare_sponsorship
    run(prepare_sponsorship, args.snapshot, args.output, args.as_of)
