"""Add selected v3 downloads to a copy of the public index. Never publish or allocate IDs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from zipfile import ZipFile


def describe(index, kind, key, source, launcher_update_id=None):
    if not re.fullmatch(r"[1-9]\d{0,19}", key, re.ASCII) or int(key) >= 2**64:
        raise ValueError("Expected a positive numeric release ID")
    if kind in ("pcl", "fcl"):
        with ZipFile(source) as archive:
            manifest = json.loads(archive.read("modrinth.index.json"))
            version = manifest["versionId"]
            if not manifest["files"] or "overrides/mods/niijima-client-test.jar" in archive.namelist():
                raise ValueError("Expected an index ZIP without test tools")
        if kind == "pcl":
            parent = index["channels"]["master"].get(key)
            if not parent or version != parent["version"] or not re.fullmatch(r"\d+\.\d+(?:\.\d+)?(?:\.beta\d{2,4})?", version):
                raise ValueError("PCL package must match the published master ID and version")
            return version, f"新岛铁道 v{version}.p.zip"
        if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?(?:\.beta\d{2,4})?\.f", version):
            raise ValueError("Expected FCL package")
        return version, f"新岛铁道 v{version}.zip"

    if source.suffix.lower() != ".exe":
        raise ValueError("Expected an installer EXE")
    with source.open("rb") as stream:
        if stream.read(2) != b"MZ":
            raise ValueError("Missing Windows executable header")
    if kind == "launcherInstaller":
        update_id = key if launcher_update_id is None else launcher_update_id
        parent = index.get("launcher", {}).get("update", {}).get(update_id)
        if not parent or not re.fullmatch(r"\d+(?:\.\d+)+(?:\.beta[0-9]{2,4})?", parent["version"]):
            raise ValueError("Missing matching launcher release")
        version = parent["version"]
        return version, f"新岛启动器 v{version}-r{key}.exe"
    if kind == "pcl2Installer":
        return "1.0", f"新岛 PCL2 安装器 v1.0-r{key}.exe"
    raise ValueError("Unknown download")


def stage(previous, output, sources, *, launcher_update_id=None):
    index = json.loads(previous.read_text(encoding="utf-8-sig"))
    stage_index(index, output, sources, launcher_update_id=launcher_update_id)


def stage_index(index, output, sources, *, launcher_update_id=None):
    """Add downloads to an in-memory candidate and write only the combined index."""
    if launcher_update_id is not None and "launcherInstaller" not in sources:
        raise ValueError("Specify a launcher installer when selecting a launcher update")
    channels = index["channels"]
    if any(".test" in r["version"] or ".alpha" in r["version"]
           for group in channels.values() for r in group.values()):
        raise ValueError("Use a public snapshot, not the internal registry")
    files = []
    for kind, (key, path) in sources.items():
        source = Path(path)
        version, filename = describe(index, kind, key, source, launcher_update_id)
        if kind in ("pcl", "fcl"):
            records = channels.setdefault(kind, {})
        else:
            product = "launcher" if kind == "launcherInstaller" else "pcl2"
            records = index.setdefault(product, {}).setdefault("installer", {})
        if int(key) <= max(map(int, records), default=0) or any(r["file"] == filename for r in records.values()):
            raise ValueError(f"Would overwrite a download or reuse an ID: {kind}/{key}")
        files.append((source, filename, version, records, key))
    if not files:
        raise ValueError("Select at least one download")

    output.mkdir(parents=True, exist_ok=False)
    folder = output / "download"
    folder.mkdir()
    for source, name, version, records, key in files:
        target = folder / name
        shutil.copyfile(source, target)
        digest = hashlib.sha256()
        with target.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        records[key] = {"version": version, "file": name, "size": target.stat().st_size,
                        "sha256": digest.hexdigest()}
    with (output / "candidate.json").open("x", encoding="utf-8") as stream:
        json.dump(index, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path, help="Public latest.json snapshot or previously staged candidate")
    parser.add_argument("output", type=Path, help="New local directory")
    for option, kind in (("pcl", "pcl"), ("fcl", "fcl"), ("launcher-installer", "launcherInstaller"),
                         ("pcl2-installer", "pcl2Installer")):
        parser.add_argument("--" + option, dest=kind, nargs=2, metavar=("ID", "FILE"))
    parser.add_argument("--launcher-update-id", metavar="ID",
                        help="ID of the bundled launcher in launcher.update (default: installer ID)")
    args = vars(parser.parse_args())
    update_id = args.pop("launcher_update_id")
    previous, output = args.pop("previous"), args.pop("output")
    stage(previous, output, {kind: pair for kind, pair in args.items() if pair}, launcher_update_id=update_id)
