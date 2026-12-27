"""Offline regression tests for v3. No actual registry or release files are used."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from stage_downloads import stage


class Downloads(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.previous = self.home / "previous.json"
        self.output = self.home / "staged"
        self.data = {"channels": {"master": {"10": {"version": "1.6.beta05", "file": "full.zip"}}},
                     "launcher": {"update": {"7": {"version": "1.0", "file": "launcher-7.zip"}}},
                     "cdks": {"example": "admin"}, "extra": True}
        self.data["channels"]["pcl"] = {"9": {"file": "old.zip", "version": "2.0"}}
        self.previous.write_text(json.dumps(self.data))
        self.exe = self.home / "setup.exe"
        self.exe.write_bytes(b"MZfixture")

    def package(self, version, files=True):
        path = self.home / (version + ".zip")
        with ZipFile(path, "w") as z:
            z.writestr("modrinth.index.json", json.dumps({"versionId": version, "files": [1] if files else []}))
        return path

    def test_fcl_beta_uses_its_own_id(self):
        stage(self.previous, self.output, {"fcl": ("4", self.package("1.6.beta07.f"))})
        result = json.loads((self.output / "candidate.json").read_bytes())
        self.assertEqual(result["channels"]["fcl"]["4"]["file"], "新岛铁道 v1.6.beta07.f.zip")
        self.assertEqual(result["channels"]["master"], self.data["channels"]["master"])

    def test_independent_tables_and_names(self):
        stage(self.previous, self.output, {"pcl": ("10", self.package("1.6.beta05")),
              "fcl": ("4", self.package("1.6.f")), "launcherInstaller": ("7", self.exe),
              "pcl2Installer": ("1", self.exe)})
        result = json.loads((self.output / "candidate.json").read_bytes())
        self.assertNotIn("downloads", result)
        self.assertEqual(json.loads(self.previous.read_bytes()), self.data)
        self.assertEqual(result["channels"]["pcl"]["9"], self.data["channels"]["pcl"]["9"])
        for key in ("cdks", "extra"):
            self.assertEqual(result[key], self.data[key])
        self.assertEqual(result["launcher"]["update"], self.data["launcher"]["update"])
        self.assertEqual(result["channels"]["master"], self.data["channels"]["master"])
        downloads = {"pcl": result["channels"]["pcl"], "fcl": result["channels"]["fcl"],
                     "launcherInstaller": result["launcher"]["installer"], "pcl2Installer": result["pcl2"]["installer"]}
        for kind, key, filename in [("pcl", "10", "新岛铁道 v1.6.beta05.p.zip"),
                                    ("fcl", "4", "新岛铁道 v1.6.f.zip"),
                                    ("launcherInstaller", "7", "新岛启动器 v1.0-r7.exe"),
                                    ("pcl2Installer", "1", "新岛 PCL2 安装器 v1.0-r1.exe")]:
            entry = downloads[kind][key]
            self.assertEqual(entry["file"], filename)
            payload = (self.output / "download" / filename).read_bytes()
            self.assertEqual((entry["size"], entry["sha256"]), (len(payload), hashlib.sha256(payload).hexdigest()))

        self.assertEqual(downloads["pcl2Installer"]["1"]["version"], "1.0")

    def test_launcher_installer_beta_display_version(self):
        update = self.data["launcher"]["update"]["7"]
        sources = {"launcherInstaller": ("8", self.exe)}
        update["version"] = "1.0.beta"
        self.previous.write_text(json.dumps(self.data))
        with self.assertRaises(ValueError):
            stage(self.previous, self.output, sources, launcher_update_id="7")
        update["version"] = "1.0.beta01"
        self.previous.write_text(json.dumps(self.data))
        stage(self.previous, self.output, sources, launcher_update_id="7")
        entry = json.loads((self.output / "candidate.json").read_bytes())["launcher"]["installer"]["8"]
        self.assertEqual(entry["file"], "新岛启动器 v1.0.beta01-r8.exe")
        self.assertEqual(entry["version"], update["version"])

    def test_installer_only_revision(self):
        self.data["launcher"]["installer"] = {"7": {"file": "old.exe"}}
        self.previous.write_text(json.dumps(self.data))
        sources = {"launcherInstaller": ("8", self.exe)}
        with self.assertRaisesRegex(ValueError, "matching launcher"):
            stage(self.previous, self.output, sources, launcher_update_id="9")
        stage(self.previous, self.output, sources, launcher_update_id="7")
        result = json.loads((self.output / "candidate.json").read_bytes())
        entry = result["launcher"]["installer"].pop("8")
        self.assertEqual(entry["file"], "新岛启动器 v1.0-r8.exe")
        self.assertEqual(result, self.data)

    def test_reject_mismatched_parent_or_format(self):
        for kind, key, path in [("pcl", "10", self.package("1.6.beta04")),
                                ("pcl", "10", self.package("1.6.beta05.a")),
                                ("pcl", "10", self.package("1.6.beta05", False)),
                                ("fcl", "4", self.package("1.6")),
                                ("launcherInstaller", "8", self.exe),
                                ("launcherInstaller", "7", self.package("1.0")),
                                ("pcl2Installer", "01", self.exe), ("modrinth", "7", self.exe)]:
            with self.subTest(kind=kind, key=key), self.assertRaises(ValueError):
                stage(self.previous, self.output, {kind: (key, path)})
            self.assertFalse(self.output.exists())

    def test_protect_history(self):
        self.data["pcl2"] = {"installer": {"10": {"file": "previous.exe"}}}
        for key in ("9", "10"):
            self.previous.write_text(json.dumps(self.data))
            with self.assertRaisesRegex(ValueError, "overwrite"):
                stage(self.previous, self.output, {"pcl2Installer": (key, self.exe)})
        self.data["channels"]["master"]["11"] = {"version": "1.6.test0221"}
        self.previous.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "public"):
            stage(self.previous, self.output, {"pcl2Installer": ("11", self.exe)})
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
