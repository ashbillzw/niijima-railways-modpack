"""Install a local test release, run a plan in a private world and collect evidence."""
import argparse
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid
import zipfile

QUEUE = Path(__file__).with_name("queue")
DEMO_CASES = ("C19", "C13", "C06", "C24")
MAX_SESSION = 5400  # Leave margin below the Java Edition trial limit.


def sheet_timeout(sheet, override=None):
    value = sheet.get("timeoutSec", 600) if isinstance(sheet, dict) else 600
    for seconds in (value, override if override is not None else value):
        if type(seconds) is not int or not 60 <= seconds <= 1800:
            raise ValueError("timeoutSec must be a whole number between 60 and 1800 seconds")
    return value if override is None else override


def demo_plan(cases, override):
    if not cases:
        steps = read(Path(__file__).with_name("smoke.json"))
        return steps, [{"case": "smoke", "timeoutSec": sheet_timeout(steps, override)}]
    if len(cases) != len(set(cases)) or any(name not in DEMO_CASES for name in cases):
        raise ValueError("Use each bundled case at most once")
    if override is not None and len(cases) > 1:
        raise ValueError("Set timeoutSec separately in each sheet when combining cases")
    sheets = {name: read(QUEUE / name / "plan.json") for name in cases}
    windows = [{"case": name, "timeoutSec": sheet_timeout(sheet, override)} for name, sheet in sheets.items()]
    if sum(item["timeoutSec"] for item in windows) > MAX_SESSION:
        raise ValueError("Combined timeout exceeds 5400 seconds. Split the cases into separate launches.")
    # Capture the opening marker in every clean install. A C19-only run needs no world.
    opening = read(QUEUE / "C19" / "plan.json")
    steps = [{"op": "waitScreen", "screen": "random_video", "stableMs": 12000},
             *opening["steps"], {"op": "screenshot"}]
    world_cases = [sheet for name, sheet in sheets.items() if name != "C19"]
    if world_cases:
        steps.extend(bootstrap()[1:])
        for sheet in world_cases:
            steps.extend(sheet["steps"])
    return steps, windows


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def bootstrap():
    return [{"op": "waitScreen", "screen": "random_video", "stableMs": 1200},
            {"op": "createWorld", "seed": 42}, {"op": "waitWorld"}]


def load_steps(path, x, fresh=False):
    plan = read(path)
    if isinstance(plan, dict):
        mode = plan["gamemode"]
        if mode not in ("creative", "survival"):
            raise ValueError("Invalid fixture gamemode")
        steps = [{"op": "preparePlayer"}, {"op": "command", "command": f"gamemode {mode} @s"},
                 {"op": "command", "command": "clear @s"}]
        for step in plan["steps"]:
            if step["op"] == "command":
                cmd = re.sub(r"\$x([+-]\d+(?:\.\d+)?)?", lambda m: format(x + float(m[1] or 0), "g"),
                             step["command"])
                if len(cmd) > 256:
                    raise ValueError(f"Command exceeds 256 characters: {cmd}")
                step["command"] = cmd
            steps.append(step)
        return (bootstrap() if fresh else []) + steps
    if not isinstance(plan, list) or not plan:
        raise ValueError("Expected a fixture or a non-empty array of steps")
    return plan


def wait_for(path, deadline, process=None, stopped=None, crashes=None, started=0, early_exit=None):
    while not path.is_file():
        if early_exit and early_exit.is_file():
            failure = read(early_exit)
            raise RuntimeError(f"Client exited during startup: {failure['error']} {failure['exception']}".strip())
        if process and process.poll() not in (None, 0):
            raise RuntimeError(f"Launcher exited with {process.returncode} while waiting for {path.name}")
        if stopped and stopped.exists():
            raise RuntimeError("Client exited before writing its result")
        if crashes:
            for report in crashes.glob("crash-*.txt"):
                if report.stat().st_mtime_ns >= started:
                    raise RuntimeError(f"Game crashed: {report.name}")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out waiting for {path}")
        time.sleep(.2)
    return path


def mute_game(game):
    path = game / "options.txt"
    raw = path.read_bytes() if path.exists() else b""
    key = b"soundCategory_master:0.0"
    updated, count = re.subn(rb"(?m)^soundCategory_master:[^\r\n]*", key, raw)
    if not count:
        updated = raw + (b"\n" if raw and not raw.endswith(b"\n") else b"") + key + b"\n"
    if updated != raw:
        path.write_bytes(updated)


def prepare_demo(game):
    """Only applied to a fresh, dedicated automation instance."""
    options = game / "options.txt"
    options.write_bytes(re.sub(rb"(?m)^fullscreen:[^\r\n]*", b"fullscreen:false", options.read_bytes()))
    if any((game / "mods").glob("voicechat-*.jar")):
        # A private integrated server otherwise still starts a voice socket and attempts capture.
        config = game / "config/voicechat/voicechat-client.properties"
        config.parent.mkdir(parents=True, exist_ok=True)
        raw = config.read_bytes() if config.is_file() else b""
        for key, value in ((b"run_local_server", b"false"), (b"disabled", b"true"),
                           (b"muted", b"true"), (b"voice_chat_volume", b"0.0")):
            pair = key + b"=" + value
            raw, count = re.subn(rb"(?m)^[ \t]*" + key + rb"[ \t]*[=:][^\r\n]*", pair, raw)
            if not count:
                raw += (b"\n" if raw and not raw.endswith(b"\n") else b"") + pair + b"\n"
        config.write_bytes(raw)


def run(args, output, run_id):
    demo = getattr(args, "automation_demo", False)
    launcher = [str(args.launcher.resolve())]
    if args.data_dir:
        launcher += ["--dir", str(args.data_dir.resolve())]
    if demo:
        steps, windows = demo_plan(args.cases, args.timeout)
        timeout = sum(item["timeoutSec"] for item in windows)
    else:
        steps = bootstrap() if args.resident else load_steps(args.plan, -32, fresh=True)
        timeout = sheet_timeout(None if args.resident else read(args.plan), args.timeout)

    receipt = output / "installed.json"
    if args.reuse:
        shutil.copyfile(args.reuse, receipt)
    else:
        install = subprocess.Popen(launcher + ["--install-test", args.pack_id, "--test-result-dir", str(output)])
        wait_for(receipt, time.monotonic() + 600, install)
        install.wait(timeout=30)
    metadata = read(receipt)
    if "error" in metadata:
        raise RuntimeError(metadata["error"])
    game = Path(metadata["gameRoot"])
    if demo and not game.resolve().is_relative_to((args.data_dir / "instances").resolve()):
        raise ValueError("Automation demo must use a new instance inside its own data directory")
    if metadata["packId"] != args.pack_id or read(game / "niijima-pack.json")["pack-id"] != args.pack_id:
        raise ValueError("Installed instance does not match the requested pack ID")
    if not (game / "mods/niijima-client-test.jar").is_file():
        raise ValueError("Installed release does not contain the client test mod")

    if "iconKey=niijima-auto-test" not in (game.parent / "instance.cfg").read_text("utf-8-sig").splitlines():
        raise ValueError("Expected an automatic test instance")
    web_audio = getattr(args, "web_audio", False)
    if not web_audio and any((game / "mods").glob("mcef*.jar")):
        with zipfile.ZipFile(game / "mods/niijima-client-test.jar") as helper:
            if "com/ashbill/niijima/clienttest/mixin/TestBrowserAudioMixin.class" not in helper.namelist():
                raise ValueError("Browser mute requires the current niijima-client-test.jar")
    sessions = game / ".niijima-test"
    sessions.mkdir(exist_ok=True)
    lock = sessions / "runner.lock"
    with lock.open("x", encoding="ascii") as file:
        file.write(run_id)
    request = sessions / "request.json"
    session = sessions / run_id
    started = time.time_ns()
    crashes = game / "crash-reports"
    launch_exit = sessions / (run_id + ".launch.json")
    process = None
    try:
        if request.exists():
            raise RuntimeError("Instance already has a pending test")
        mute_game(game)
        if demo:
            prepare_demo(game)
        pending = sessions / (run_id + ".tmp")
        plan = {"run": run_id, "steps": steps, "heapMiB": args.heap_mib, "resident": args.resident}
        if demo:
            plan["windows"] = windows
        if web_audio:
            plan["webAudio"] = True
        if args.foreground:
            plan["background"] = False
        pending.write_text(json.dumps(plan), encoding="utf-8")
        pending.rename(request)
        command = launcher + ["--launch", metadata["instance"]]
        if demo:
            command += ["--automation-demo", run_id]
        elif args.offline_name:
            command += ["--offline", args.offline_name]
        process = subprocess.Popen(command)
        deadline = time.monotonic() + timeout + (60 if demo else 0)
        wait_for(session / "result.json", deadline, process, session / "stopped", crashes, started,
                 launch_exit)
        result = read(session / "result.json")
        print(json.dumps(result, ensure_ascii=False), flush=True)
        if args.resident:
            shutil.copyfile(session / "result.json", output / "result.json")
            print("Resident session ready" if result["passed"] else "World setup failed", flush=True)
        wait_for(session / "stopped", float("inf") if args.resident else deadline, process, crashes=crashes,
                 started=started, early_exit=launch_exit)
        wait_for(launch_exit, time.monotonic() + 60)
        if demo and (read(launch_exit)["error"] or process.wait(timeout=30) != 0):
            raise RuntimeError("Automation demo did not exit cleanly")
        return 0 if result["passed"] else 1
    finally:
        if request.is_file() and read(request).get("run") == run_id:
            request.unlink()
        if session.is_dir():
            shutil.copytree(session, output, dirs_exist_ok=True)
        if demo and launch_exit.is_file():
            shutil.copyfile(launch_exit, output / "launch.json")
        log = game / "logs/latest.log"
        if log.is_file() and log.stat().st_mtime_ns >= started:
            shutil.copyfile(log, output / "latest.log")
        for report in crashes.glob("crash-*.txt"):
            if report.stat().st_mtime_ns >= started:
                shutil.copyfile(report, output / report.name)
        # After a timeout the client may still be running. Keep its instance reserved.
        if process is None or launch_exit.exists() or process.poll() not in (None, 0):
            mute_game(game)
            lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack_id")
    parser.add_argument("--launcher", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", type=Path, default=Path(__file__).with_name("smoke.json"))
    mode.add_argument("--resident", action="store_true", help="Create a private world and await individual cases")
    parser.add_argument("--results", type=Path, default=Path("client-test-results"))
    parser.add_argument("--reuse", type=Path, help="installed.json from a previous dedicated test installation")
    parser.add_argument("--offline-name", help="Use the launcher's existing offline launch mode")
    parser.add_argument("--automation-demo", action="store_true", help="Run a fixed, unattended demo test")
    parser.add_argument("--case", dest="cases", choices=DEMO_CASES, action="append", default=[],
                        help="Bundled demo sheet. Repeat for one serial run with a combined deadline.")
    parser.add_argument("--foreground", action="store_true", help="Use normal startup focus and window settings")
    parser.add_argument("--web-audio", action="store_true", help="Allow browser audio for this run only")
    parser.add_argument("--heap-mib", type=int, help="Limit the Java heap for this test launch (MiB)")
    parser.add_argument("--timeout", type=int, help="Single-sheet timeout in seconds (60..1800, default 600)")
    args = parser.parse_args()
    if args.cases and not args.automation_demo:
        parser.error("--case requires --automation-demo")
    if args.timeout is not None and not 60 <= args.timeout <= 1800:
        parser.error("--timeout must be between 60 and 1800 seconds")
    if args.automation_demo:
        if (not args.data_dir or args.offline_name is not None or args.reuse or args.foreground
                or args.web_audio or args.resident or args.plan.resolve() != Path(__file__).with_name("smoke.json").resolve()):
            parser.error("--automation-demo requires --data-dir and a fresh, muted, built-in background test")
        if (args.data_dir / "accounts.json").exists():
            parser.error("--automation-demo needs a separate data directory without accounts")
    if args.heap_mib is not None and args.heap_mib <= 0:
        parser.error("--heap-mib must be positive")
    run_id = str(uuid.uuid4())
    output = args.results.resolve() / run_id
    output.mkdir(parents=True)
    print(output, flush=True)
    try:
        return run(args, output, run_id)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        (output / "runner-error.txt").write_text(str(error), encoding="utf-8")
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
