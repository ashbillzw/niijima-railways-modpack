"""Make an offline candidate index from the last public index and one registered beta pair."""
import argparse
import json
from pathlib import Path
import re
from zipfile import ZipFile

from build_server import client_info
from pack_checksum import check_checksum
from stage_downloads import stage_index
from update import verify


def shared_contents(pack, admin):
    # Exclude only branding, registration and the declared administrator overlay.
    fm = "overrides/config/fancymenu/"
    different = {"modrinth.index.json", "overrides/niijima-pack.json", fm + "options.txt",
                 fm + "assets/copyright.txt", fm + "custom_gui_screens.txt", fm + "customizablemenus.txt"}
    source = Path(__file__).resolve().parents[1] / "pack-admin"
    extra = {"overrides/" + item["path"] for item in json.loads((source / "modrinth.files.json").read_bytes())["files"]}
    extra.update(f.relative_to(source).as_posix() for f in (source / "overrides").rglob("*") if f.is_file())
    with ZipFile(pack) as z:
        files = {item.filename: (item.CRC, item.file_size) for item in z.infolist() if not item.is_dir()}
        if files.keys() & extra != (extra if admin else set()) or "overrides/mods/niijima-client-test.jar" in files:
            raise ValueError(f"Wrong pack contents: {pack.name}")
        if admin:
            key = (source.parent / "build/admin-guide.path").read_text(encoding="ascii").strip()
            url = z.read(fm + "customization/niijima_admin.txt").decode()
            if not re.fullmatch("[0-9a-f]{32}", key) or f"/tools/{key}/?lang=" not in url:
                raise ValueError("Admin pack does not point to the configured guide")
    return {k: v for k, v in files.items() if k not in extra and k not in different}


def stage(registry, packs, previous, release, sha, preview):
    meta = verify(release, sha)
    version = meta["version"]
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?\.beta\d{2,4}", version) or not meta["client"]:
        raise ValueError("Expected a server release linked to a beta client")
    if not preview and (meta["local"] or meta["dirty"]):
        raise ValueError("Local builds are only for --preview")
    source = json.loads(registry.read_bytes())
    public = json.loads(previous.read_bytes()) if previous else {}
    if "channels" not in public:
        flat = {k: v for k, v in public.items() if k.isdecimal()}
        public = {k: v for k, v in public.items() if k not in flat}
        public["channels"] = {"master": flat}
    channels = public["channels"]
    ordinary = None
    for channel, suffix in (("master", ""), ("admin", ".a")):
        matches = [(k, rec) for k, rec in source["channels"][channel].items()
                   if rec["version"] == version + suffix]
        if len(matches) != 1:
            raise ValueError(f"Expected one registration for {channel} {version}")
        key, record = matches[0]
        if (not re.fullmatch("[1-9][0-9]*", key) or int(key) >= 2**64
                or Path(record["file"]).name != record["file"]):
            raise ValueError(f"Missing registration for {channel} {version}")
        file = packs / record["file"]
        info = client_info(file, meta["files"])
        if (info["channel"], info["packId"], info["version"]) != (channel, key, record["version"]):
            raise ValueError(f"Mismatched ZIP: {channel}")
        check_checksum(channel, key, record, digest=info["sha256"])
        if channel == "master" and info != meta["client"]:
            raise ValueError("The server was linked to a different ordinary ZIP")
        common = shared_contents(file, channel == "admin")
        if channel == "master":
            ordinary = common
        elif common != ordinary:
            raise ValueError("Ordinary and administrator packs differ outside the overlay")
        old = channels.setdefault(channel, {})
        if int(key) <= max(map(int, old), default=0) or any(rec["file"] == file.name for rec in old.values()):
            raise ValueError(f"Would reuse a published file or regress {channel}")
        old[key] = {**record, "sha256": info["sha256"]}
        print(channel, key, file.name, info["sha256"])
    if any(".test" in item["version"] for group in channels.values() for item in group.values()):
        raise ValueError("Internal test entries found in public input")
    # The current registry owns the two administrator mappings. Never restore retired codes.
    public["cdks"] = source["cdks"]
    if not preview and "admin" not in public["cdks"].values():
        raise ValueError("Administrator channel would be unreachable")
    return public


def stage_standard_a(result, output, pcl):
    # stage() adds exactly one strictly increasing master ID. PCL uses that same ID.
    key = max(result["channels"]["master"], key=int)
    stage_index(result, output, {"pcl": (key, pcl)})
    record = result["channels"]["pcl"][key]
    print("pcl", key, record["file"], record["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("registry", "packs", "release"):
        parser.add_argument(name, type=Path)
    parser.add_argument("output", type=Path, help="Index file, or a new directory for --standard-a-pcl")
    parser.add_argument("--standard-a-pcl", type=Path, metavar="ZIP",
                        help="Stage the matching PCL ZIP in download/ and write one combined candidate.json")
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--preview", action="store_true")
    base = parser.add_mutually_exclusive_group(required=True)
    base.add_argument("--previous", type=Path)
    base.add_argument("--first", action="store_true")
    args = parser.parse_args()
    result = stage(args.registry, args.packs, args.previous, args.release, args.sha256, args.preview)
    if args.standard_a_pcl:
        stage_standard_a(result, args.output, args.standard_a_pcl)
    elif args.preview and args.output.name == "latest.json":
        parser.error("Do not use the live filename for previews")
    else:
        with args.output.open("x", encoding="utf8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
