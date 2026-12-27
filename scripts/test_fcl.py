"""Offline regression for the FCL staging pass, using a small slice of the current pack."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from fcl import apply, filtered_files, SERVERS


SOURCE = Path(__file__).resolve().parents[1] / "pack"
GUIDE = Path("kubejs/assets/yukisaki/patchouli_books/server_guide/en_us")


class FclTest(unittest.TestCase):
    def test_reject_wrong_source(self):
        with tempfile.TemporaryDirectory() as scratch:
            with self.assertRaisesRegex(ValueError, "staging"):
                apply(Path(scratch))

    def test_stale_exclusions(self):
        files = json.loads((SOURCE / "modrinth.index.json").read_bytes())["files"]
        without_ysm = [f for f in files if not f["path"].startswith("mods/ysm-")]
        with self.assertRaisesRegex(ValueError, "ysm"):
            filtered_files(without_ysm)
        with self.assertRaisesRegex(ValueError, "2 matches"):
            filtered_files(files + [{"path": "mods/ysm-duplicate.jar"}])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            filtered_files(files + [files[0]])

    def test_derive_from_current_pack(self):
        with tempfile.TemporaryDirectory() as scratch:
            pack = Path(scratch) / "staging" / ("1" * 32) / "pack"
            root = pack / "overrides"
            fm = root / "config/fancymenu"
            for folder in (fm / "assets/niijima", root / "config/mcef", root / "config/yes_steve_model"):
                folder.mkdir(parents=True)
                (folder / "stub").write_bytes(b"fixture")
            paths = ["config/fancymenu/custom_gui_screens.txt", "config/trainresync/endpoints.json",
                     "options.txt", "config/oculus.properties", "config/DistantHorizons.toml",
                     "config/imblocker.json", "config/yes_steve_model-client.toml",
                     "defaultconfigs/yes_steve_model-server.toml", GUIDE / "categories/player.json",
                     GUIDE / "entries/model.json", GUIDE / "entries/recipes.json"]
            for item in paths:
                (root / item).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(SOURCE / "overrides" / item, root / item)
            shutil.copytree(SOURCE / "overrides/config/fancymenu/customization", fm / "customization")
            manifest = SOURCE / "modrinth.index.json"
            shutil.copyfile(manifest, pack / manifest.name)
            before = json.loads(manifest.read_bytes())
            apply(pack)
            after = json.loads((pack / manifest.name).read_bytes())
            kept = {f["path"] for f in after["files"]}
            self.assertEqual(len(before["files"]) - len(kept), 9)
            self.assertEqual(after["files"], [f for f in before["files"] if f["path"] in kept])
            self.assertEqual(after["dependencies"], before["dependencies"])
            self.assertTrue(any(p.startswith("mods/create-") for p in kept))
            self.assertFalse(any(p.endswith(".disabled") or p.startswith(("mods/ysm-", "mods/mcef-",
                             "mods/oculus-", "mods/IMBlocker-", "ashbill/免下载MCEF/")) for p in kept))
            self.assertFalse((fm / "assets/niijima").exists())
            title = (fm / "customization/title_screen_layout.txt").read_text(encoding="utf-8")
            self.assertIn("copyright.txt", title)
            self.assertNotIn("random_video", title)
            self.assertNotIn("random_video", (fm / "custom_gui_screens.txt").read_text(encoding="utf-8"))
            settings = (root / "options.txt").read_text(encoding="utf-8").splitlines()
            for option in ("renderDistance:6", "simulationDistance:5", "guiScale:2"):
                self.assertIn(option, settings)
            self.assertNotRegex("\n".join(settings), r"yes_steve_model|key_iris\.")
            self.assertNotIn("yes_steve_model", (root / GUIDE / "categories/player.json").read_text(encoding="utf-8"))
            self.assertFalse((root / GUIDE / "entries/model.json").exists())
            endpoints = json.loads((root / "config/trainresync/endpoints.json").read_bytes())["addresses"]
            data = (root / "servers.dat").read_bytes()
            self.assertTrue(data.startswith(b"\x0a\x00\x00\x09\x00\x07servers\x0a\x00\x00\x00\x04"))
            for k in SERVERS:
                self.assertEqual(data.count(endpoints[k].encode()), 1)
