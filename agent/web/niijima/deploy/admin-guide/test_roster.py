import gzip
import json
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from roster import Roster

def line(msg):
    return f"[26Dec2026 01:32:39.413] [Server thread/INFO] [minecraft/PlayerList]: {msg}\n"


def join(name, uid=None):
    auth = f"[00:01:00] [User Authenticator #1/INFO] [minecraft/ServerLoginPacketListenerImpl]: UUID of player {name} is {uid}\n" if uid else ""
    return auth + line(f"{name}[/127.0.0.1:5555] logged in with entity id 6 at (1,2,3)")


class TestRoster(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)
        self.root = self.state / "create-cn"
        self.logs = self.root / "logs"
        self.logs.mkdir(parents=True)
        self.path = self.logs / "latest.log"
        self.path.write_text(line("Done (1s)!"))

    def test_join_and_leave(self):
        r = Roster(self.root, self.state)
        def add(text):
            with self.path.open("a") as f:
                f.write(text)
            return r.read(lambda _: True)
        self.assertEqual(add(join("Blue") + join("Alice")[:-1])["online"], ["Blue"])
        self.assertEqual(add("\n")["online"], ["Alice", "Blue"])
        self.assertEqual(add(line("Blue lost connection: bye"))["history"], ["Blue"])
        self.assertIsNone(r.read(lambda _: False)["online"])
        stopped = add(line("Stopping server"))
        self.assertEqual(stopped["history"], ["Alice", "Blue"])
        self.assertIsNone(stopped["online"])
        self.path.write_text(line("Done (2s)!") + join("New") * 9)
        self.assertEqual(r.read(lambda _: True)["online"], ["New"])

    def test_history_and_privacy(self):
        uid = uuid4()
        with gzip.open(self.logs / "2026-12-24-3.log.gz","wt") as f:
            f.write(join("OldName", uid) + join("Past") + join("Nope!"))
        self.path.write_text(line("Done (1s)!") + join("NewName",uid) + line("<Past> " + join("Fake")))
        result = Roster(self.root, self.state).read(lambda _: True)
        self.assertEqual(result["online"], ["NewName"])
        self.assertEqual(result["history"], ["Past"])
        self.assertEqual(set(result), {"online", "history", "updated"})
        self.assertNotIn(uid.hex, json.dumps(result))
        self.assertNotIn("127.0.0.1", json.dumps(result))
        self.path.unlink()
        (self.logs / "2026-12-24-3.log.gz").unlink()
        self.assertEqual(Roster(self.root, self.state).read()["history"], ["NewName","Past"])

    def test_only_joined_and_separate(self):
        key = uuid4()
        players = self.root / "create-cn_world" / "playerdata"
        players.mkdir(parents=True)
        (players / f"{key}.dat").touch()
        (self.root / "usercache.json").write_text(json.dumps([
            {"name":"Real", "uuid":str(key)}, {"name":"Lookup", "uuid":str(uuid4())}]))
        self.assertEqual(Roster(self.root,self.state).read(lambda _:True)["history"],["Real"])
        other = self.state / "train-cn"
        (other / "logs").mkdir(parents=True)
        self.assertEqual(Roster(other,self.state).read()["history"],[])


if __name__ == "__main__":
    unittest.main()
