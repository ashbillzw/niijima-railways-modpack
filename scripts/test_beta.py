"""Offline tests. No registration, client downloads, credentials or running Minecraft required."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from check_snapshot import compare, SERVERS
from record_pack_defaults import record, export_table, migration_table
import stage_beta_index as beta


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
                if channel == "admin":
                    channels[channel][key]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
                files.append(path)
        (root / "latest.json").write_text(json.dumps({"channels": channels}))
        table = record(root, files, root)
        export_table(table, root / "migration")
        public = json.loads((root / "migration/options-v1.json").read_bytes())
        self.assertEqual(set(public), {"schema", "versions", "options"})
        self.assertEqual(len(public["versions"]), 6)
        self.assertEqual(len(public["options"]), 2)
        self.assertEqual(public["versions"]["admin/12"], hashlib.sha256(b"fov:0.1\n").hexdigest())
        self.assertNotIn("master/13", public["versions"])
        rules = json.loads(template.read_bytes())["migration"]["files"][0]["defaults"]
        self.assertEqual(len(rules), 4)
        for channel in channels:
            applicable = [x for x in rules if x.get("channel", "master") == channel]
            self.assertEqual([x["fromPackIds"] for x in applicable], [["10", "11"], ["12"]])
            self.assertEqual((root / applicable[-1]["file"]).read_bytes(), b"fov:0.1\n")
        before = template.read_bytes()
        record(root, files, root)
        self.assertEqual(template.read_bytes(), before)
        bad = json.loads((root / "latest.json").read_bytes())
        bad["channels"]["admin"]["12"]["sha256"] = "0" * 64
        (root / "latest.json").write_text(json.dumps(bad))
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            record(root, files, root)
        self.assertEqual(template.read_bytes(), before)
        (root / "latest.json").write_text(json.dumps({"channels": channels}))
        (root / rules[0]["file"]).write_text("mismatch")
        with self.assertRaisesRegex(ValueError, "Baseline conflict"):
            record(root, files, root)
        self.assertEqual(template.read_bytes(), before)

    def test_migration_version_keys(self):
        folder = self.home / "ashbill/migration"
        folder.mkdir(parents=True)
        a = "ashbill/migration/options.txt.defaults.1"
        b = "ashbill/migration/options.txt.defaults.admin.1"
        (self.home / a).write_bytes(b"test:A\r\n")
        (self.home / b).write_bytes(b"test:B\n")
        rules = [{"file": a, "fromPackIds": ["@1-2", "4"], "fromLegacyVersions": ["1.5.0.ab"]},
                 {"file": b, "channel": "admin", "fromPackIds": ["1"]}]
        table = json.loads(migration_table(rules, self.home, {}))
        versions = table["versions"]
        self.assertEqual(versions["master/2"], versions["legacy/1.5.0.ab"])
        self.assertNotIn("master/3", versions)
        self.assertNotEqual(versions["master/1"], versions["admin/1"])
        self.assertEqual(table["options"][versions["master/1"]], "test:A\n")
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            migration_table(rules + [{"file": b, "fromPackIds": ["2"]}], self.home, {})

    def test_beta_preserves_public_launcher(self):
        root = self.home
        version = "1.6.beta04"
        mod = "mods/yukisaki-sample.jar"
        files = {"shared/" + mod: {"sha256": hashlib.sha256(b"sample").hexdigest()}}
        source = {"cdks": {"sample": "admin"}, "channels": {}, "launcher": {"version": "internal"}}
        previous, registry = root / "public.json", root / "registry.json"
        prior = {"pcl": {"219": {"version": "1.6.beta03", "file": "prior.p.zip"}}}
        launcher = {"update": {"2": {"version": "1.0"}}, "installer": {"2": {"file": "setup.exe"}}}
        wizard = {"installer": {"3": {"file": "wizard.exe"}}}
        previous.write_text(json.dumps({"channels": prior, "launcher": launcher, "pcl2": wizard, "extra": 1}))
        for channel, key, suffix in (("master", "220", ""), ("admin", "4", ".a")):
            archive = root / (channel + ".zip")
            with ZipFile(archive, "w") as z:
                z.writestr("modrinth.index.json", json.dumps({"versionId": version + suffix, "files": []}))
                z.writestr("overrides/niijima-pack.json", json.dumps({"channel": channel, "pack-id": key}))
                z.writestr("overrides/" + mod, b"sample")
            entry = {"version": version + suffix, "file": archive.name,
                     "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}
            source["channels"][channel] = {key: entry}
        registry.write_text(json.dumps(source))
        meta = dict(version=version, files=files, client=beta.client_info(root / "master.zip", files),
                    local=False, dirty=False)
        # No real server bundle or private guide is involved.
        with patch.object(beta, "verify", return_value=meta), patch.object(beta, "shared_contents", return_value={}):
            result = beta.stage(registry, root, previous, None, None, False)
            self.assertEqual(result["launcher"], launcher)
            self.assertEqual(result["extra"], 1)
            self.assertEqual(result["pcl2"], wizard)
            self.assertEqual(result["channels"], {**prior, **source["channels"]})
            self.assertEqual(result["cdks"], source["cdks"])
            for digest in (None, "a" * 64):
                entry["sha256"] = digest
                registry.write_text(json.dumps(source))
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    beta.stage(registry, root, previous, None, None, False)
            del entry["sha256"]
            registry.write_text(json.dumps(source))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                beta.stage(registry, root, previous, None, None, False)

    def test_standard_a_adds_pcl_under_latest_master_only(self):
        index = {"channels": {"master": {"10": {"version": "1.6.beta15"}, "9": {"version": "1.6.beta10"}},
                              "admin": {"4": {"version": "1.6.beta15.a"}},
                              "pcl": {"9": {"version": "1.6.beta10", "file": "old.p.zip"}}},
                 "pcl2": {"installer": {"3": {"file": "wizard.exe"}}}}
        original = json.loads(json.dumps(index))
        pcl = self.home / "pcl.zip"
        output = self.home / "standard-a"
        for version, files in (("1.6.beta10", [1]), ("1.6.beta15", []), ("1.6.beta15", [1])):
            with ZipFile(pcl, "w") as z:
                z.writestr("modrinth.index.json", json.dumps({"versionId": version, "files": files}))
            if version != "1.6.beta15" or not files:
                with self.assertRaises(ValueError):
                    beta.stage_standard_a(index, output, pcl)
                self.assertFalse(output.exists())
        beta.stage_standard_a(index, output, pcl)
        result = json.loads((output / "candidate.json").read_bytes())
        entry = result["channels"]["pcl"].pop("10")
        self.assertEqual(result, original)
        self.assertEqual(entry["file"], "新岛铁道 v1.6.beta15.p.zip")
        self.assertEqual((output / "download" / entry["file"]).read_bytes(), pcl.read_bytes())
        self.assertEqual(entry["sha256"], hashlib.sha256(pcl.read_bytes()).hexdigest())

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
