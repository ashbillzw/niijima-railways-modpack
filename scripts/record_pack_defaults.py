"""Record the shipped options for the NEXT build, after registration, never before."""
import argparse
import json
from pathlib import Path
import re
from zipfile import ZipFile

from pack_checksum import check_checksum

OVERRIDES = Path(__file__).resolve().parents[1] / "pack/overrides"


def includes(group, key):
    if group.startswith("@"):
        lo, hi = map(int, group[1:].split("-"))
        return lo <= int(key) <= hi
    return key == group


def record(packs, archives, root=OVERRIDES):
    registry = json.loads((packs / "latest.json").read_bytes())["channels"]
    template = root / "niijima-pack.json"
    original = template.read_bytes()
    meta = json.loads(original)
    settings, = [f for f in meta["migration"]["files"] if f["path"] == "options.txt"
                 and f["mode"] == "mergeChangedKeys"]
    rules = settings["defaults"]
    additions = {}
    for file in archives:
        with ZipFile(file) as z:
            info = json.loads(z.read("modrinth.index.json"))
            marker = json.loads(z.read("overrides/niijima-pack.json"))
            data = z.read("overrides/options.txt").replace(b"\r\n", b"\n")
        channel = marker.get("channel", "master")
        key = str(marker["pack-id"])
        if (channel not in ("master", "admin") or not re.fullmatch("[1-9][0-9]*", key)
                or info["files"] or not data or file.resolve() != (packs / file.name).resolve()
                or not {"version": info["versionId"], "file": file.name}.items() <= registry[channel][key].items()):
            raise ValueError(f"Not a registered full pack: {file.name}")
        check_checksum(channel, key, registry[channel][key], path=file)
        selected = None
        for rule in rules:
            if rule.get("channel", "master") != channel or not rule.get("fromPackIds"):
                continue
            name = rule["file"]
            if not re.fullmatch(r"ashbill/migration/options\.txt\.(?:defaults|effective)\.(?:admin\.)?\d+", name):
                raise ValueError(name)
            contents = additions[name] if name in additions else (root / name).read_bytes()
            same = contents.replace(b"\r\n", b"\n") == data
            if any(includes(g, key) for g in rule["fromPackIds"]):
                if not same:
                    raise ValueError(f"Baseline conflict: {channel}/{key}")
                break
            if same:
                selected = rule
        else:
            if selected is None:
                suffix = ("admin." if channel == "admin" else "") + key
                name = "ashbill/migration/options.txt.defaults." + suffix
                if (root / name).exists():
                    raise ValueError(f"Unreferenced baseline already exists: {name}")
                additions[name] = data
                selected = {"fromPackIds": [], "file": name}
                if channel != "master":
                    selected["channel"] = channel
                rules.append(selected)
            selected["fromPackIds"].append(key)
        print(channel, key, info["versionId"])
    if original != template.read_bytes():
        raise ValueError("Migration template changed, retry")
    if meta != json.loads(original):
        for name, content in additions.items():
            with (root / name).open("xb") as out:
                out.write(content)
        text = json.dumps(meta, ensure_ascii=False, indent=2) + "\n"
        template.write_bytes(text.replace("\n", "\r\n" if b"\r\n" in original else "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packs", type=Path, help="Registered ZIP directory with latest.json")
    parser.add_argument("archives", type=Path, nargs="+")
    args = parser.parse_args()
    record(args.packs, args.archives)
