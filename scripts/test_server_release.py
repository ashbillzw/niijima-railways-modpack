"""Exercise the actual updater CLI in a disposable two-server fixture. No network."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def sha(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode())


def exercise(root, release, updater):
    script = root / "update.py"
    shutil.copyfile(updater, script)
    servers = ("create-cn", "train-cn")
    legacy = "config/trainresync/trainresync.json"
    for server in servers:
        target = root / server
        for name in ("mods/stale.jar", "kubejs/stale", "config/yes_steve_model/custom/stale",
                     "whitelist.json", "ops.json", "config/unmanaged", server + "_world/level.dat"):
            put(target / name, server)
        put(target / (legacy if server == servers[0] else "config/trainresync.json"),
            json.dumps({"maintenanceReason": server}))
        put(target / "server.properties", "white-list=true\nenforce-whitelist=true\n"
            + "level-name=" + server + "_world\nrcon.password=fixture\\:only\n")
    manifest = release / "manifest.json"
    meta = json.loads(manifest.read_bytes())
    expected = sha(manifest)

    def run(*args, answers="", error=None, checksum=expected):
        result = subprocess.run([sys.executable, "-X", "utf8", "-B", str(script),
                                 "--sha256", checksum, *map(str, args)], cwd=root,
                                input=answers, capture_output=True, encoding="utf8")
        assert "fixture" not in result.stdout + result.stderr
        if error:
            assert result.returncode != 0 and error in result.stderr, result.stderr
            print("PASS rejected", error)
        else:
            assert result.returncode == 0, result.stderr
        return result.stdout

    def snapshot():
        return [(p, p.stat().st_mtime_ns, sha(p)) for s in servers
                for p in sorted((root / s).rglob("*")) if p.is_file()]

    original = snapshot()
    run("--prefetch", release, checksum="0" * 64, error="清单摘要")
    run("--prefetch", release)
    single = run("--dry-run", "--server", servers[1])
    assert "REMOVE train-cn/mods/stale.jar" in single and "create-cn/" not in single
    preview = run("--dry-run")
    plan = preview.split("PLAN ")[-1].strip()
    assert len(plan) == 64 and preview.count("RESET ") == 6
    assert "OVERWRITE create-cn/server.properties" in preview
    assert original == snapshot()
    print("PASS offline single and double preview", plan)
    if meta["local"]:
        run("--apply", plan, error="本地试包")
    apply = ["--apply", plan, "--test-copy"]
    run(*apply, answers="y\n"*5 + "n\n", error="取消")
    assert original == snapshot()
    late = root / "train-cn/mods/late"
    put(late, "late")
    run(*apply, answers="y\n"*6, error="预览不一致")
    late.unlink()
    assert original == snapshot()
    legacy_file = root / "train-cn/config/trainresync.json"
    put(legacy_file, '{"maintenanceReason":"changed"}')
    run(*apply, answers="y\n"*6, error="预览不一致")
    put(legacy_file, json.dumps({"maintenanceReason": "train-cn"}))
    shadow = root / "create-cn/config/yukisaki/yukisaki.json"
    put(shadow, "{}")
    run("--dry-run", error="覆盖旧配置")
    shadow.unlink()
    run(*apply, answers="y\n"*6)
    for server in servers:
        target = root / server
        for ref in ("mods/stale.jar", "kubejs/stale", "config/yes_steve_model/custom/stale"):
            assert not (target / ref).exists()
        for ref in ("whitelist.json", "ops.json", "config/unmanaged", server + "_world/level.dat"):
            assert (target / ref).read_text() == server
        values = (target / "server.properties").read_bytes().splitlines()
        assert {b"white-list=true", b"enforce-whitelist=true", b"rcon.password=fixture\\:only"} <= set(values)
        assert json.loads((target / legacy).read_bytes())["maintenanceReason"] == server
        files = {}
        for layer in ("shared", server):
            files.update({k.split("/", 1)[1]: v for k, v in meta["files"].items() if k.startswith(layer + "/")})
        for name, record in files.items():
            if name not in ("server.properties", legacy):
                assert sha(target / name) == record["sha256"], name
        print("PASS applied", server, len(files), "files, preserved local settings and unmanaged files")
    archive = root / "releases" / expected / "server.zip"
    with archive.open("ab") as stream:
        stream.write(b"!")
    run("--dry-run", error="ZIP 摘要")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="c49-") as temp:
        exercise(Path(temp), args.release.resolve(), Path(__file__).resolve().parents[1] / "updater/update.py")
