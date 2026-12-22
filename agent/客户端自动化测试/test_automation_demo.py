"""Offline checks. No launcher, game process, network or audio device is used."""
import contextlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import run


class AutomationDemoTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "launcher"
        self.game = self.data / "instances/test/minecraft"
        (self.game / "mods").mkdir(parents=True)
        (self.game / "mods/niijima-client-test.jar").touch()
        (self.game / "mods/voicechat-forge.jar").touch()
        (self.game / "niijima-pack.json").write_text('{"pack-id":"184"}', encoding="utf-8")
        (self.game.parent / "instance.cfg").write_text("iconKey=niijima-auto-test\n", encoding="utf-8")
        (self.game / "options.txt").write_bytes(b"fullscreen:true\r\nsoundCategory_master:1.0\r\n")
        self.argv = ["run.py", "184", "--launcher", "unused.exe", "--data-dir", str(self.data),
                     "--results", str(self.root / "results"), "--automation-demo"]

    def test_refuse_interactive_options_before_install(self):
        for args in (["--resident"], ["--offline-name", "Player"], ["--reuse", "old.json"], ["--foreground"],
                     ["--web-audio"], ["--plan", "other.json"], ["--timeout", "59"], ["--timeout", "1801"]):
            with self.subTest(args=args), patch.object(sys, "argv", self.argv + args), \
                    patch.object(run.subprocess, "Popen") as popen, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ex:
                    run.main()
                self.assertEqual(ex.exception.code, 2)
                popen.assert_not_called()

    def test_refuse_account_profile(self):
        (self.data / "accounts.json").write_text("{}", encoding="utf-8")
        with patch.object(sys, "argv", self.argv), patch.object(run.subprocess, "Popen") as popen, \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            run.main()
        popen.assert_not_called()

    def test_voice_settings_preserve_other_properties(self):
        path = self.game / "config/voicechat/voicechat-client.properties"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"# comment\r\nrun_local_server=true\r\ndisabled=false\r\nother=123")
        run.prepare_demo(self.game)
        raw = path.read_bytes()
        run.prepare_demo(self.game)
        self.assertEqual(raw, path.read_bytes())
        self.assertIn(b"other=123", raw)
        self.assertIn(b"disabled=true", raw)
        self.assertIn(b"run_local_server=false", raw)
        self.assertNotIn(b"run_local_server=true", raw)

    def simulate(self, launch_error=""):
        def start(command):
            if "--install-test" in command:
                output = Path(command[command.index("--test-result-dir") + 1])
                data = {"packId": "184", "gameRoot": str(self.game), "instance": "test"}
                (output / "installed.json").write_text(json.dumps(data), encoding="utf-8")
            else:
                files = self.game / ".niijima-test"
                plan = run.read(files / "request.json")
                self.assertEqual(command[-4:], ["--launch", "test", "--automation-demo", plan["run"]])
                self.assertEqual(plan["steps"], run.read(Path(run.__file__).with_name("smoke.json")))
                self.assertFalse(plan["resident"])
                self.assertEqual((files / "runner.lock").read_text(), plan["run"])
                options = (self.game / "options.txt").read_bytes()
                self.assertIn(b"fullscreen:false", options)
                self.assertIn(b"soundCategory_master:0.0", options)
                voice = (self.game / "config/voicechat/voicechat-client.properties").read_bytes()
                for option in (b"run_local_server=false", b"muted=true", b"disabled=true", b"voice_chat_volume=0.0"):
                    self.assertIn(option, voice)
                session = files / plan["run"]
                session.mkdir()
                (files / "request.json").rename(session / "plan.json")
                (session / "result.json").write_text('{"passed":true}', encoding="utf-8")
                (session / "stopped").touch()
                (files / (plan["run"] + ".launch.json")).write_text(json.dumps({"error": launch_error}), encoding="utf-8")
            return Mock(wait=Mock(return_value=0))

        with patch.object(sys, "argv", self.argv), patch.object(run.subprocess, "Popen", side_effect=start), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            result = run.main()
        self.assertFalse((self.game / ".niijima-test/runner.lock").exists())
        receipt = next((self.root / "results").glob("*/launch.json"))
        self.assertEqual(run.read(receipt)["error"], launch_error)
        return result

    def test_fresh_smoke_lifecycle(self):
        self.assertEqual(self.simulate(), 0)

    def test_sheet_timeouts(self):
        self.assertEqual(run.sheet_timeout({}), 600)
        for valid in (60, 600, 1800):
            self.assertEqual(run.sheet_timeout({"timeoutSec": valid}), valid)
        for invalid in (59, 1801, "60", 100.0, None, True):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                run.sheet_timeout({"timeoutSec": invalid})

    def test_stacked_cases(self):
        steps, windows = run.demo_plan(["C13", "C06"], None)
        self.assertEqual([s["op"] for s in steps].count("createWorld"), 1)
        self.assertEqual(steps[-1]["op"], "c06Storage")
        self.assertEqual(sum(s["timeoutSec"] for s in windows),
                         sum(run.read(run.QUEUE / name / "plan.json")["timeoutSec"] for name in ("C13", "C06")))
        for names, override in ((["C06", "C06"], None), (["C13", "C06"], 300), (["../foo"], None)):
            with self.assertRaises(ValueError):
                run.demo_plan(names, override)
        with patch.object(run, "read", return_value={"steps": [], "timeoutSec": 1800}):
            with self.assertRaises(ValueError):
                run.demo_plan(run.DEMO_CASES, None)

    def test_largest_combined_window_and_overrides(self):
        with patch.object(run, "read", return_value={"steps": [], "timeoutSec": 1800}):
            _, windows = run.demo_plan(["C19", "C13", "C06"], None)
            self.assertEqual(sum(item["timeoutSec"] for item in windows), 5400)
            _, windows = run.demo_plan(["C06"], 60)
            self.assertEqual(windows, [{"case": "C06", "timeoutSec": 60}])
        with self.assertRaises(ValueError):
            run.sheet_timeout({"timeoutSec": 1801}, 60)

    def test_opening_without_world(self):
        steps, windows = run.demo_plan(["C19"], None)
        self.assertEqual([s["op"] for s in steps], ["waitScreen", "c19Opening", "screenshot"])
        self.assertEqual(len(windows), 1)

    def test_exit_failure_overrides_passed_steps(self):
        self.assertEqual(self.simulate("crash"), 2)


if __name__ == "__main__":
    unittest.main()
