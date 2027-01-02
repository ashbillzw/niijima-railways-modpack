import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from maintenance import MAX_INTEGER, update


class MaintenanceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "maintenance.json"
        self.slot = self.root / ".maintenance.next"
        self.until = datetime.now(timezone(timedelta(hours=8))) + timedelta(hours=1)
        update(self.root, "init")

    def read(self):
        return json.loads(self.file.read_text(encoding="utf-8"))

    def test_two_servers_and_no_game_writes(self):
        main = self.root / "create-cn.json"
        main.write_bytes(b'{"whitelistEnabled":true}')
        other = self.root / "train-cn.json"
        self.assertEqual(self.read(), {"rev": 1, "servers": {}})
        reason = '1.6服务端测试。'
        self.assertEqual(update(self.root, "set", "create-cn", reason, self.until), 2)
        entry = {"reason": reason, "until": int(self.until.timestamp() * 1000)}
        self.assertEqual(self.read(), {"rev": 2, "servers": {"create-cn": entry}})
        update(self.root, "set", "train-cn", '  "text" <b>&  ', self.until)
        self.assertEqual(self.read()["servers"]["train-cn"]["reason"], '"text" <b>&')
        self.assertEqual(self.read()["servers"]["create-cn"], entry)
        update(self.root, "clear", "train-cn")
        self.assertEqual(self.read(), {"rev": 4, "servers": {"create-cn": entry}})
        update(self.root, "clear", "create-cn")
        self.assertEqual(self.read(), {"rev": 5, "servers": {}})
        self.assertEqual(main.read_bytes(), b'{"whitelistEnabled":true}')
        self.assertFalse(other.exists())

    def test_manual_clear_by_default(self):
        update(self.root, "set", "create-cn", "old", self.until)
        update(self.root, "set", "train-cn", "timed", self.until)
        other = self.read()["servers"]["train-cn"]
        update(self.root, "set", "create-cn", "manual")
        self.assertEqual(self.read()["servers"]["create-cn"], {"reason": "manual", "until": None})
        update(self.root, "clear", "train-cn")
        self.assertIsNone(self.read()["servers"]["create-cn"]["until"])
        self.assertEqual(other["until"], int(self.until.timestamp() * 1000))
        update(self.root, "clear", "create-cn")
        self.assertEqual(self.read(), {"rev": 6, "servers": {}})

    def test_reject_invalid_notice(self):
        before = self.file.read_bytes()
        for server, reason, until in [
            ("other", "test", self.until),
            ("create-cn", "  ", self.until),
            ("create-cn", "test", self.until.replace(tzinfo=None)),
            ("create-cn", "test", self.until - timedelta(days=1)),
        ]:
            with self.subTest(server=server, reason=reason, until=until):
                with self.assertRaises(ValueError):
                    update(self.root, "set", server, reason, until)
                self.assertEqual(self.file.read_bytes(), before)
                self.assertFalse(self.slot.exists())

    def test_bad_state_cannot_overwrite_other_server(self):
        for value in [
            "{",
            '{"rev":true,"servers":{}}',
            '{"rev":1,"servers":{"other":{}}}',
            '{"rev":2,"servers":{"train-cn":{"until":123,"reason":"ok","users":[]}}}',
            json.dumps({"rev": MAX_INTEGER, "servers": {}}),
        ]:
            self.file.write_bytes(value.encode())
            with self.assertRaises(ValueError):
                update(self.root, "clear", "create-cn")
            self.assertEqual(self.file.read_bytes(), value.encode())

    def test_missing_file_and_reinitialization(self):
        with self.assertRaises(FileExistsError):
            update(self.root, "init")
        self.file.unlink()
        with self.assertRaises(FileNotFoundError):
            update(self.root, "set", "create-cn", "test", self.until)
        self.assertFalse(self.file.exists())

    def test_concurrent_writer_and_io_failure(self):
        before = self.file.read_bytes()
        self.slot.write_bytes(b"pending")
        with self.assertRaises(FileExistsError):
            update(self.root, "clear", "train-cn")
        self.assertEqual(self.slot.read_bytes(), b"pending")
        self.slot.unlink()
        with patch("maintenance.os.replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                update(self.root, "set", "train-cn", "test", self.until)
        self.assertEqual(self.file.read_bytes(), before)
        self.assertFalse(self.slot.exists())


if __name__ == "__main__":
    unittest.main()
