"""Offline tests. No registration, client downloads, credentials or running Minecraft required."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from check_snapshot import compare, SERVERS
from record_pack_defaults import record


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def test_channels_and_repeated_settings(self):
        root = self.home
        (root / "ashbill/migration").mkdir(parents=True)
        template = root / "niijima-pack.json"
        config = {"path": "options.txt", "mode": "mergeChangedKeys", "defaults": []}
        template.write_text(json.dumps({"migration": {"files": [config]}}))
        channels = {"master": {}, "admin": {}}
        files = []
        for key, version in (("10", "1.6.beta01"), ("11", "1.6.beta02"), ("12", "1.6")):
            for channel in channels:
                label = version + (".a" if channel == "admin" else "")
                path = root / (label + ".zip")
                channels[channel][key] = {"version": label, "file": path.name}
                with ZipFile(path, "w") as z:
                    z.writestr("modrinth.index.json", json.dumps({"versionId": label, "files": []}))
                    z.writestr("overrides/niijima-pack.json", json.dumps({"pack-id": key, "channel": channel}))
                    z.writestr("overrides/options.txt", "fov:0.1\n" if key == "12" else "fov:0.0\n")
                files.append(path)
        (root / "latest.json").write_text(json.dumps({"channels": channels}))
        record(root, files, root)
        rules = json.loads(template.read_bytes())["migration"]["files"][0]["defaults"]
        self.assertEqual(len(rules), 4)
        for channel in channels:
            applicable = [x for x in rules if x.get("channel", "master") == channel]
            self.assertEqual([x["fromPackIds"] for x in applicable], [["10", "11"], ["12"]])
            self.assertEqual((root / applicable[-1]["file"]).read_bytes(), b"fov:0.1\n")
        before = template.read_bytes()
        record(root, files, root)
        self.assertEqual(template.read_bytes(), before)
        (root / rules[0]["file"]).write_text("mismatch")
        with self.assertRaisesRegex(ValueError, "Baseline conflict"):
            record(root, files, root)
        self.assertEqual(template.read_bytes(), before)

    def test_restore(self):
        first, second = self.home / "a", self.home / "b"
        for tree in first, second:
            for server in SERVERS:
                world = tree / server / (server + "_world")
                world.mkdir(parents=True)
                (world / "level.dat").write_bytes(b"fixture")
                (world.parent / "server.properties").write_bytes(b"fixture")
        compare(first, second)
        with self.assertRaisesRegex(ValueError, "independent"):
            compare(first, first)
        (second / SERVERS[0] / "server.properties").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "1 changed"):
            compare(first, second)


if __name__ == "__main__":
    unittest.main()
