"""Derive the FCL/HMCL index pack in Build-Pack's disposable staging directory."""
import json
from pathlib import Path
import re
import shutil
import struct
import sys


# These are index paths, never paths to remove from an installed game.
OMIT = (
    "mods/Axiom-*.jar.disabled", "mods/DistantHorizons-*.jar.disabled",
    "mods/IMBlocker-*.jar", "mods/mcef-forge-*.jar", "mods/ysm-*.jar",
    "mods/oculus-mc*.jar", "mods/oculus-flywheel-compat-*.jar",
    "shaderpacks/Sildur*.zip", "ashbill/免下载MCEF/mcef-libraries.zip",
)
SERVERS = {
    "mc1": "【mc1】新岛铁道 主服",
    "mc2": "【mc2】新岛铁道 创造测试服",
    "mc5": "【mc5 代理】新岛铁道 主服",
    "mc6": "【mc6 代理】新岛铁道 创造测试服",
}


def filtered_files(files):
    paths = [Path(row["path"]) for row in files]
    if len(set(paths)) != len(paths):
        raise ValueError("Duplicate index paths")
    omit = set()
    for pattern in OMIT:
        matches = [p for p in paths if p.match(pattern)]
        if len(matches) != 1:
            raise ValueError(f"Review FCL exclusions for {pattern}: {len(matches)} matches")
        omit.add(matches[0])
    return [item for item, path in zip(files, paths) if path not in omit]


def server_list(addresses):
    # Minecraft 1.20.1 servers.dat is an uncompressed NBT list of compounds.
    def string(text):
        data = text.encode("utf-8")
        return struct.pack(">H", len(data)) + data

    if len({addresses[k] for k in SERVERS}) != len(SERVERS) or not all(addresses[k] for k in SERVERS):
        raise ValueError("Expected four distinct server addresses")
    data = b"\x0a\x00\x00\x09" + string("servers") + b"\x0a" + struct.pack(">i", len(SERVERS))
    for key, name in SERVERS.items():
        data += b"\x08" + string("name") + string(name)
        data += b"\x08" + string("ip") + string(addresses[key]) + b"\x00"
    return data + b"\x00"


def remove_block(path, kind, marker):
    text = path.read_text(encoding="utf-8")
    blocks = re.findall(rf"(?ms)^{kind} \{{\n.*?^\}}\n?", text)
    found = [block for block in blocks if marker in block]
    if len(found) != 1:
        raise ValueError(f"Expected one {marker} block in {path.name}")
    path.write_text(text.replace(found[0], ""), encoding="utf-8")


def apply(pack):
    pack = pack.resolve(strict=True)
    if (pack.name != "pack" or pack.parent.parent.name != "staging"
            or not re.fullmatch("[0-9a-f]{32}", pack.parent.name)):
        raise ValueError("FCL requires a disposable Build-Pack staging directory")
    index_path = pack / "modrinth.index.json"
    index = json.loads(index_path.read_text(encoding="utf-8-sig"))
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", index["versionId"]):
        raise ValueError("FCL must start from an ordinary pack")
    index["files"] = filtered_files(index["files"])
    root = pack / "overrides"
    config = root / "config"
    fm = config / "fancymenu"
    layouts = fm / "customization"
    remove_block(fm / "custom_gui_screens.txt", "custom_gui", "identifier = random_video")
    remove_block(layouts / "title_screen_layout.txt", "element", "[action_type:opengui] = random_video")
    remove_block(layouts / "drippy_loading_overlay_layout.txt", "element", "[source:web]{{webBaseUrl}}")
    (layouts / "random_video_layout.txt").unlink()
    for path in (fm / "assets/niijima", config / "mcef", config / "yes_steve_model"):
        if not path.resolve().is_relative_to(pack):
            raise ValueError(f"Outside staging directory: {path}")
        shutil.rmtree(path)
    for name in ("DistantHorizons.toml", "imblocker.json", "oculus.properties", "yes_steve_model-client.toml"):
        (config / name).unlink()
    (root / "defaultconfigs/yes_steve_model-server.toml").unlink()
    for path in layouts.glob("*.txt"):
        if re.search(r"random_video|mcef|\[source:web\]|/assets/niijima/", path.read_text(encoding="utf-8"), re.I):
            raise ValueError(f"Review remaining browser reference in {path.name}")

    settings = root / "options.txt"
    options = settings.read_text(encoding="utf-8")
    for key, value in (("renderDistance", 6), ("simulationDistance", 5), ("guiScale", 2)):
        options, count = re.subn(rf"(?m)^{key}:\d+$", f"{key}:{value}", options)
        if count != 1:
            raise ValueError(f"Missing or duplicate {key}")
    options = re.sub(r"(?m)^key_(?:key\.yes_steve_model|iris)\..*\n?", "", options)
    settings.write_text(options, encoding="utf-8")

    guide = root / "kubejs/assets/yukisaki/patchouli_books/server_guide/en_us"
    category_path = guide / "categories/player.json"
    category = json.loads(category_path.read_text(encoding="utf-8"))
    recipes = json.loads((guide / "entries/recipes.json").read_text(encoding="utf-8"))
    category.update(name=recipes["name"], icon=recipes["icon"], description=recipes["pages"][0]["text"])
    category_path.write_text(json.dumps(category, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (guide / "entries/model.json").unlink()
    endpoints = json.loads((config / "trainresync/endpoints.json").read_text(encoding="utf-8"))
    (root / "servers.dat").write_bytes(server_list(endpoints["addresses"]))
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f'FCL: {len(index["files"])} indexed files, {len(SERVERS)} servers')


if __name__ == "__main__":
    apply(Path(sys.argv[1]))
