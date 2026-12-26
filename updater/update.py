#!/usr/bin/env python3
"""校验、预览并离线应用新岛两服的指定更新包。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parent
SERVERS = ("create-cn", "train-cn")
LAYERS = ("shared", *SERVERS)
RESET = {"mods", "kubejs", "config/yes_steve_model/custom"}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(data)
    return h.hexdigest()


def parts(name):
    if not isinstance(name, str) or re.search(r'[\\:\x00-\x1f<>|"?*]', name):
        raise ValueError(f"无效路径 {name!r}")
    result = name.split("/")
    for part in result:
        if not part or part.endswith((" ", ".")) or re.fullmatch(
                r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", part):
            raise ValueError(f"无效路径 {name!r}")
    return result


def checked(root, relative):
    path = root
    for part in ["", *parts(relative)]:
        path = path / part
        try:
            info = path.lstat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"拒绝链接 {path}")
        if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            raise ValueError(f"不支持特殊文件 {path}")
    return path


def managed(layer, name):
    path = parts(name)
    if layer not in LAYERS or name.endswith(".ablink"):
        raise ValueError(f"非法分发路径 {layer}/{name}")
    if len(path) >= 2 and path[0] in {"mods", "config", "kubejs", "defaultconfigs"}:
        return
    if layer in SERVERS and (name == "server.properties" or
                             (len(path) >= 3 and path[:2] == [layer + "_world", "serverconfig"])):
        return
    raise ValueError(f"未托管路径 {layer}/{name}")


def validate_rules(rules):
    if not isinstance(rules, dict) or set(rules) != set(LAYERS):
        raise ValueError("删除表必须包含 shared 和两服")
    for layer, paths in rules.items():
        if not isinstance(paths, list) or any(p not in RESET for p in paths):
            raise ValueError(f"超出重建范围 {layer}")
    for server in SERVERS:
        paths = rules["shared"] + rules[server]
        if len(set(paths)) != len(paths):
            raise ValueError(f"重复重建路径 {server}")


def validate_files(files):
    if not isinstance(files, dict):
        raise ValueError("缺少文件清单")
    seen = set()
    for name, spec in files.items():
        layer, rel = name.split("/", 1)
        managed(layer, rel)
        if name.casefold() in seen:
            raise ValueError(f"重复文件 {name}")
        seen.add(name.casefold())
        if (not isinstance(spec, dict) or not re.fullmatch("[0-9a-f]{64}", spec.get("sha256", ""))
                or not isinstance(spec.get("size"), int) or spec["size"] < 0):
            raise ValueError(f"文件清单无效 {name}")
    for server in SERVERS:
        if f"{server}/server.properties" not in files:
            raise ValueError(f"缺少 {server}/server.properties")


def verify(folder, expected):
    manifest = checked(folder, "manifest.json")
    archive = checked(folder, "server.zip")
    raw = manifest.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("发行清单摘要与指定值不符")
    meta = json.loads(raw)
    if (meta.get("schema") != 1 or type(meta.get("local")) is not bool
            or digest(archive) != meta.get("zipSha256")):
        raise ValueError("不支持的清单版本或 ZIP 摘要不符")
    validate_rules(meta["delete"])
    validate_files(meta["files"])
    return meta


def prefetch(source, expected, local):
    if local.exists():
        verify(local, expected)
        return
    local.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=local.parent) as temp:
        stage = Path(temp) / "ready"
        stage.mkdir()
        for name in ("manifest.json", "server.zip"):
            shutil.copyfile(checked(source, name), stage / name)
        verify(stage, expected)
        stage.rename(local)


def extract(archive, files, selected, workspace):
    with ZipFile(archive) as z:
        if len(z.infolist()) != len(files) or set(z.namelist()) != set(files):
            raise ValueError("ZIP 文件与清单不一致")
        for info in z.infolist():
            spec = files[info.filename]
            if (info.file_size != spec["size"] or info.is_dir()
                    or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG)):
                raise ValueError(f"非法 ZIP 条目 {info.filename}")
            layer, rel = info.filename.split("/", 1)
            if layer != "shared" and layer not in selected:
                continue
            dest = workspace / layer / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, dest.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            if digest(dest) != spec["sha256"]:
                raise ValueError(f"文件摘要不符 {info.filename}")


def local_properties(path, *, template=False):
    # Keep the Java properties value escaped, including escaped spaces, colons and Unicode.
    def unescape_key(match):
        if match[1]:
            return chr(int(match[1], 16))
        return {"t": "\t", "r": "\r", "n": "\n", "f": "\f"}.get(match[2], match[2])

    values = {}
    lines = iter(re.split(rb"\r\n|\r|\n", path.read_bytes()))
    for line in lines:
        line = line.lstrip(b" \t\f")
        if line.startswith((b"#", b"!")):
            continue
        while (len(line) - len(line.rstrip(b"\\"))) % 2:
            line = line[:-1] + next(lines, b"").lstrip(b" \t\f")
        key, value = re.fullmatch(rb"((?:\\.|[^\\ \t\f=:])*)[ \t\f]*[=:]?[ \t\f]*(.*)", line).groups()
        key = re.sub(r"\\(?:u([0-9a-fA-F]{4})|(.))", unescape_key, key.decode("latin-1"))
        if template and key in ("white-list", "enforce-whitelist", "rcon.password"):
            if key in values or (key == "rcon.password" and value):
                raise ValueError(f"分发模板中 {key} 重复或含口令")
        values[key] = value
    return values


def preserve_settings(target, staged):
    settings = staged.read_bytes()
    if settings.splitlines().count(b"rcon.password=") != 1:
        raise ValueError("分发模板必须保留一行空的 rcon.password=")
    current = checked(target, "server.properties")
    defaults = local_properties(staged, template=True)
    values = local_properties(current)
    if values.get("level-name") != defaults.get("level-name") or defaults.get("level-name") != (target.name + "_world").encode():
        raise ValueError(f"{target.name}：本机世界目录与更新包不一致")
    for key in ("rcon.password", "white-list", "enforce-whitelist"):
        value = values.get(key, b"")
        if key != "rcon.password" and value not in (b"true", b"false"):
            raise ValueError(f"{target.name}：请明确本机 {key}")
        if key == "rcon.password" and not value and defaults.get("enable-rcon") == b"true":
            raise ValueError(f"{target.name}：本机缺少 RCON 口令")
        pattern = rb"(?m)^" + re.escape(key.encode()) + rb"=[^\r\n]*"
        settings, count = re.subn(pattern, lambda m: key.encode() + b"=" + value, settings)
        if count != 1:
            raise ValueError(f"模板应仅含一行 {key}")
    staged.write_bytes(settings)
    config = "config/trainresync/trainresync.json"
    local = checked(target, config)
    template = staged.parent / config
    if not local.exists():
        local = checked(target, "config/trainresync.json")
    if local.is_file() and template.is_file():
        current = json.loads(local.read_text(encoding="utf-8-sig"))
        if "maintenanceReason" in current:
            incoming = json.loads(template.read_text(encoding="utf-8-sig"))
            incoming["maintenanceReason"] = current["maintenanceReason"]
            template.write_text(json.dumps(incoming, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def prepare(meta, server, workspace):
    target = checked(ROOT, server)
    if not target.is_dir():
        raise ValueError(f"缺少服务器副本 {server}")
    resets = meta["delete"]["shared"] + meta["delete"][server]
    items = {}
    for layer in ("shared", server):
        for name in meta["files"]:
            group, rel = name.split("/", 1)
            if group == layer:
                items[rel] = workspace / name
    for prefix in resets:
        if not any(k.startswith(prefix + "/") for k in items):
            raise ValueError(f"拒绝清空无替代内容的目录 {prefix}")
    for new, old in [("yukisaki", "trainresync"), ("meituan", "meituan")]:
        higher = f"config/yukisaki/{new}.json"
        if (f"config/trainresync/{old}.json" in items and higher not in items
                and checked(target, higher).exists()):
            raise ValueError(f"请先核对会覆盖旧配置的 {server}/{higher}")
    settings = items["server.properties"]
    preserve_settings(target, settings)
    for rel in items:
        dest = checked(target, rel)
        if dest.exists() and dest.stat().st_nlink > 1:
            raise ValueError(f"拒绝覆盖硬链接 {dest}")
        if dest.is_dir() or any(p.is_file() for p in dest.parents if p != target and target in p.parents):
            raise ValueError(f"文件与目录冲突 {server}/{rel}")
    return target, resets, items


def inventory(target, resets, items):
    old = {}

    def walk(rel):
        path = checked(target, rel)
        if path.is_dir():
            old[rel] = "dir"
            for child in sorted(path.iterdir()):
                walk(rel + "/" + child.name)
        elif path.is_file():
            old[rel] = digest(path)

    for rel in resets:
        if checked(target, rel).is_file():
            raise ValueError(f"重建目录被普通文件占用 {rel}")
        walk(rel)
    for rel in items:
        if rel not in old:
            walk(rel)
    return old


def plan_id(expected, plans, show=False):
    plan = [expected]
    for target, resets, items in plans:
        old = inventory(target, resets, items)
        # Non-target files can change the effective settings too.
        settings = {}
        for name in ("config/trainresync.json", "config/yukisaki/yukisaki.json", "config/yukisaki/meituan.json"):
            path = checked(target, name)
            if path.exists():
                settings[name] = digest(path)
        plan.append((target.name, old, settings))
        if not show:
            continue
        for rel in resets:
            if rel in old:
                print(f"RESET {target.name}/{rel}")
        for rel, value in old.items():
            if value != "dir" and rel not in items:
                print(f"REMOVE {target.name}/{rel}")
        for rel in sorted(items):
            print("OVERWRITE" if rel in old else "ADD", f"{target.name}/{rel}")
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()


def apply(plans, expected, approved):
    # Get every answer before changing the first instance.
    for target, resets, items in plans:
        for rel in resets:
            path = checked(target, rel)
            if path.exists():
                answer = ""
                while answer not in ("y", "n"):
                    answer = input(f"删除 {path}？[y/n] ").strip().lower()
                if answer == "n":
                    raise SystemExit("取消，未写入实例")
    if plan_id(expected, plans) != approved:
        raise ValueError("确认期间实例发生变化，重新预览")
    for target, resets, items in plans:
        for rel in resets:
            path = checked(ROOT, target.name + "/" + rel)
            if path.is_dir():
                shutil.rmtree(path)
            elif path.exists():
                path.unlink()
        for rel, item in items.items():
            dest = checked(ROOT, target.name + "/" + rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists() and (not dest.is_file() or dest.stat().st_nlink > 1):
                raise ValueError(f"拒绝覆盖目录或硬链接 {dest}")
            shutil.copyfile(item, dest)
            if digest(dest) != digest(item):
                raise OSError(f"写入后校验失败 {target.name}/{rel}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", choices=(*SERVERS, "all"), default="all")
    parser.add_argument("--sha256", required=True, help="构建端输出的 manifest.json SHA-256")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prefetch", type=Path, metavar="DIR", help="预取指定目录中的更新包到本机")
    mode.add_argument("--dry-run", action="store_true", help="离线预览两服或指定实例")
    mode.add_argument("--apply", metavar="PLAN", help="输入已批准的预览摘要，停服并完成快照后执行")
    parser.add_argument("--test-copy", action="store_true", help="仅在隔离副本上放行本地试包")
    args = parser.parse_args()
    if not re.fullmatch("[0-9a-f]{64}", args.sha256):
        parser.error("请提供完整的小写 SHA-256")
    selected = SERVERS if args.server == "all" else (args.server,)
    try:
        local = checked(ROOT, "releases/" + args.sha256)
        if args.prefetch:
            prefetch(args.prefetch, args.sha256, local)
            print(f"已校验并暂存 {local}")
            return
        meta = verify(local, args.sha256)
        if args.apply and meta["local"] and not args.test_copy:
            raise ValueError("本地试包只能用于隔离副本")
        print("Release", meta["release"], "SHA256", args.sha256)
        with tempfile.TemporaryDirectory(prefix="stage-", dir=ROOT) as temp:
            workspace = Path(temp)
            extract(local / "server.zip", meta["files"], selected, workspace)
            plans = [prepare(meta, server, workspace) for server in selected]
            actual = plan_id(args.sha256, plans, show=True)
            if args.dry_run:
                print("PLAN", actual)
                return
            if args.apply != actual:
                raise ValueError("目标、发行文件或实例与已批准的预览不一致")
            apply(plans, args.sha256, actual)
            print("更新完成，仍须核对白名单和启动状态。")
    except (OSError, ValueError, KeyError, TypeError, EOFError, BadZipFile) as exc:
        parser.exit(1, f"错误：{exc}\n")


if __name__ == "__main__":
    main()
