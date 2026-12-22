"""Run the installed mod's voice/catalog logic in a fresh working directory. Requires JDK 17."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jdk", required=True, type=Path)
    parser.add_argument("--mod", required=True, type=Path)
    parser.add_argument("--gson", required=True, type=Path)
    parser.add_argument("--results", required=True, type=Path)
    parser.add_argument("--ffmpeg", type=Path, help="Optional FFmpeg with the fd: protocol and libmp3lame")
    args = parser.parse_args()
    args.results.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="voice-", dir=args.results.resolve()))
    print(str(out), flush=True)
    java = args.jdk.resolve() / "bin"
    classpath = os.pathsep.join(str(p.resolve(strict=True)) for p in (args.mod, args.gson))
    source = Path(__file__).resolve().with_name("VoiceServiceTest.java")
    flags = (subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name == "nt" else 0
    limits = ["-Xmx128m", "-XX:ActiveProcessorCount=2", "-Djava.awt.headless=true", f"-Djava.io.tmpdir={out}"]
    commands = [
        [java / "javac", *["-J" + flag for flag in limits], "-proc:none", "-encoding", "UTF-8",
         "-classpath", classpath, "-d", out, source],
        [java / "java", *limits, "-classpath", str(out) + os.pathsep + classpath,
         "com.ashbill.trainresync.disc.VoiceServiceTest", out],
    ]
    if args.ffmpeg:
        commands[1].append(args.ffmpeg.resolve(strict=True))
    for index, command in enumerate(commands):
        with (out / ("compile.log" if not index else "run.log")).open("wb") as output:
            subprocess.run(command, cwd=out, creationflags=flags, stdin=subprocess.DEVNULL, stdout=output,
                           stderr=subprocess.STDOUT, check=True, timeout=120)
    print(json.loads((out / "fixture/result.json").read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
