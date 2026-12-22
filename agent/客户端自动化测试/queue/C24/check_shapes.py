"""Check a completed ten-walk C24 artifact. No game launch, desktop, network or audio."""
import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify(directory):
    report = read(directory / "C24.json")
    walks = report["walks"]
    if len(walks) != 10 or not (directory / "stopped").is_file():
        raise ValueError("Require a stopped ten-walk run. Earlier seven-walk results lack shape data.")
    issues = []
    counts = {"visible": 0, "clipped": 0}

    def check(ok, message):
        if not ok:
            issues.append(message)

    for flag in ("playerEnteredNether", "playerReturned", "crossed", "returned"):
        check(report.get(flag) is True, f"missing round trip: {flag}")
    for flag in ("wholeClosedLeak", "overworldSplitClosedLeak", "netherSplitClosedLeak", "splitClosedLeak"):
        check(report.get(flag) is False, f"leak or missing measurement: {flag}")
    check(not report.get("error") and read(directory / "result.json").get("passed") is True,
          "gameplay assertions did not pass")

    for i, walk in enumerate(walks):
        split, opened = i >= 4, i in (1, 3, 5, 8)
        dimension = "minecraft:the_nether" if i >= 7 else "minecraft:overworld"
        check(walk.get("pass") == i and walk.get("split") is split and walk.get("open") is opened
              and walk.get("moving") is (i >= 2), f"{i}: wrong control sequence")
        check(walk.get("dimension") == walk.get("clientDimension") == dimension, f"{i}: dimension mismatch")
        kind = "split-nether" if i >= 7 else "split" if split else "whole"
        name = f"C24-{i}-{kind}-{'open' if opened else 'closed'}.png"
        shot = directory / "screenshots" / name
        check(shot.is_file() and shot.stat().st_size > 0, f"{i}: missing {name}")
        if not split:
            continue

        for field, side, clipped in (
            ("clientDoorShapesAtStart", "client", False), ("clientClippedDoorShapesAtStart", "client", True),
            ("doorShapes", "server", False), ("clippedDoorShapes", "server", True),
        ):
            shape = walk.get(field) or {}
            label = f"{i} {field}"
            if shape.get("diagnosticError") or not shape:
                issues.append(f"{label}: {shape.get('diagnosticError', 'missing snapshot')}")
                continue
            check(shape.get("side") == side and shape.get("simplifiedAvailable") is False,
                  f"{label}: wrong side or missing portal fallback")
            position = walk.get("clippedDoor" if clipped else "selectedDoor")
            check(position and shape.get("lower", {}).get("local") == position, f"{label}: wrong door")
            for half in ("lower", "upper"):
                data = shape.get(half, {})
                key = f"{label} {half}"
                counts["clipped" if clipped else "visible"] += 1
                check(data.get("clipped") is clipped, f"{key}: unexpected portal clipping")
                check(data.get("local") and data["local"] == data.get("stored"), f"{key}: offset mismatch")
                if not clipped:
                    check(data.get("open") is opened, f"{key}: door state mismatch")
                    check(data.get("contraptionWorld", {}).get("blocksPath") is (not opened),
                          f"{key}: whole-car reference shape disagrees")
                # Hidden cells must remain empty even if the corresponding door is shut.
                check(data.get("queryBlocksPath") is (not clipped and not opened),
                      f"{key}: portal query missing or unexpected obstruction")

    return {"ok": not issues, "halves": counts, "issues": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Dedicated C24 run directory, after exit")
    args = parser.parse_args()
    try:
        result = verify(args.directory)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result = {"ok": False, "issues": [f"invalid evidence: {exc}"]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
