"""Build a versioned two-server payload from this checkout and the pack cache."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "updater"))
from update import (LAYERS, checked, digest, validate_files, validate_rules,
                    local_properties, parts)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def index(path):
    result = {}
    for entry in read(path)["files"]:
        name = entry["path"]
        if name in result:
            raise ValueError(f"重复索引 {name}")
        result[name] = entry
    return result


def walk(directory):
    for item in sorted(directory.iterdir()):
        checked(directory, item.name)
        if item.is_dir():
            yield from walk(item)
        else:
            yield item


def resolve(root):
    sources = {"@index": index(root / "pack/modrinth.index.json"),
               "@server": index(root / "server/server-mods.lock.json")}
    files, deps = {}, {}
    for layer in LAYERS:
        folder = checked(root, "server/" + layer)
        entries = list(walk(folder))
        # References first, explicit files in the same layer win.
        for item in entries:
            if item.suffix != ".ablink":
                continue
            dest = item.relative_to(folder).as_posix()[:-7]
            kind, _, source = item.read_text(encoding="utf-8-sig").strip().partition(" ")
            source = source or dest
            parts(dest)
            if kind == "@pack":
                src = checked(root, "pack/overrides/" + source)
                if not src.exists():
                    raise ValueError(f"缺少引用 {source}")
                for f in walk(src) if src.is_dir() else [src]:
                    suffix = "/" + f.relative_to(src).as_posix() if f != src else ""
                    name = layer + "/" + dest + suffix
                    if name in files or f.suffix == ".ablink":
                        raise ValueError(f"重复或嵌套引用 {name}")
                    files[name] = f
            else:
                if kind not in sources or source not in sources[kind]:
                    raise ValueError(f"无法解析 {item} -> {kind} {source}")
                entry = sources[kind][source]
                key = entry["hashes"]["sha512"].lower()
                if not re.fullmatch("[a-f0-9]{128}", key):
                    raise ValueError(f"无效依赖摘要 {source}")
                deps[key] = entry
                name = layer + "/" + dest
                if name in files:
                    raise ValueError(f"重复引用 {name}")
                files[name] = checked(root, "build/cache/" + key)
        for item in entries:
            if item.suffix != ".ablink":
                files[layer + "/" + item.relative_to(folder).as_posix()] = item
    return files, deps


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def source_state():
    return git("rev-parse", "HEAD"), bool(git("status", "--porcelain", "--", "server", "pack",
                                               "scripts", "updater/update.py"))


def client_info(path, files):
    with ZipFile(path) as z:
        marker = json.loads(z.read("overrides/niijima-pack.json"))
        info = json.loads(z.read("modrinth.index.json"))
        if info["files"]:
            raise ValueError("关联客户端应为已展开的启动器全量包")
        version = info["versionId"]
        mod, = [k for k in files if k.startswith("shared/mods/yukisaki-") and k.endswith(".jar")]
        if hashlib.sha256(z.read("overrides/" + mod[7:])).hexdigest() != files[mod]["sha256"]:
            raise ValueError("客户端与服务端的 Yukisaki 不同")
        pack_id = marker["pack-id"]
        if not re.fullmatch("[1-9][0-9]*", str(pack_id)):
            raise ValueError("无效 pack-id")
        return dict(channel=marker.get("channel", "master"), packId=str(pack_id),
                    version=version, sha256=digest(path))


def build(args):
    if not args.requirements:
        commit, dirty = source_state()
    paths, deps = resolve(ROOT)
    if args.requirements:
        print(json.dumps({"files": list(deps.values())}, ensure_ascii=True))
        return
    rules = read(ROOT / "server/delete.json")
    validate_rules(rules)
    version = read(ROOT / "pack/modrinth.index.json")["versionId"]
    if args.beta:
        version = re.sub(r"^(\d+\.\d+)\.0$", r"\1", version) + f".beta{args.beta:02d}"
    name = args.release or "local-" + version
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*[a-zA-Z0-9]", name):
        raise ValueError("无效的发行编号")
    if args.release and (dirty or not args.client):
        raise ValueError("正式发行要求已提交的源码和已登记的客户端 ZIP")
    base = checked(ROOT, "build/server-releases")
    if args.release:
        parts(name)
        if (base / name).exists():
            raise ValueError(f"发行目录已存在 {name}")
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as temp:
        ready = Path(temp) / "payload"
        ready.mkdir()
        files = {}
        with ZipFile(ready / "server.zip", "x", compression=ZIP_DEFLATED, compresslevel=1) as z:
            for key, file in sorted(paths.items()):
                if key.endswith("/server.properties"):
                    if local_properties(file, template=True).get("rcon.password") != b"":
                        raise ValueError("模板必须包含空 rcon.password")
                data = file.read_bytes()
                if file.parent == ROOT / "build/cache":
                    entry = deps[file.name]
                    if len(data) != entry["fileSize"] or any(
                            hashlib.new(h, data).hexdigest() != entry["hashes"][h].lower()
                            for h in ("sha1", "sha512")):
                        raise ValueError(f"缓存损坏 {entry['path']}")
                files[key] = dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())
                z.writestr(key, data)
        validate_files(files)
        for layer in LAYERS[1:]:
            for reset in rules["shared"] + rules[layer]:
                if not any(k.startswith(("shared/" + reset + "/", layer + "/" + reset + "/")) for k in files):
                    raise ValueError(f"缺少重建内容 {layer}/{reset}")
        client = client_info(args.client, files) if args.client else None
        if args.release and (client["version"] != version or client["channel"] != "master"):
            raise ValueError("正式发行需关联同版普通渠道的已登记客户端")
        if source_state() != (commit, dirty):
            raise ValueError("构建期间源码状态变化")
        mod, = [Path(k).name for k in files if k.startswith("shared/mods/yukisaki-") and k.endswith("-all.jar")]
        meta = dict(schema=1, release=name, local=not args.release, commit=commit, dirty=dirty,
                    yukisaki=mod[len("yukisaki-"):-len("-all.jar")],
                    version=version, client=client, delete=rules, files=files,
                    zipSha256=digest(ready / "server.zip"))
        manifest = ready / "manifest.json"
        manifest.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        sha = digest(manifest)
        output = base / (name if args.release else name + "-" + sha[:12])
        if output.exists():
            raise ValueError(f"已存在该发行目录 {output}")
        ready.rename(output)
        print(f"Built: {output}\nFiles: {len(files)}\nSHA256: {sha}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", type=Path)
    parser.add_argument("--release", help="不指定时生成本地试包")
    parser.add_argument("--beta", type=int, help="与客户端 -Beta 使用同一序号")
    parser.add_argument("--requirements", action="store_true")
    try:
        args = parser.parse_args()
        if args.beta is not None and not 1 <= args.beta <= 9999:
            parser.error("公测序号范围为 1 至 9999")
        build(args)
    except (ValueError, OSError, KeyError, BadZipFile, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"构建失败 {exc}\n")
