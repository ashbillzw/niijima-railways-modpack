"""Launch options for isolated Forge clients that bypass the Niijima launcher."""
from pathlib import Path
from zipfile import ZipFile


def background_jvm_args(agent=None):
    """Insert before the client's main class or @run.args. Pass a custom NewLaunch.jar if needed."""
    if agent is None:
        agent = Path(__file__).resolve().parents[3] / "PrismLauncher/install-niijima/jars/NewLaunch.jar"
    agent = Path(agent).resolve(strict=True)
    with ZipFile(agent) as jar:
        manifest = jar.read("META-INF/MANIFEST.MF").splitlines()
        if b"Niijima-Background-Windows: 1" not in manifest:
            raise ValueError(f"NewLaunch.jar lacks the background window and cursor guard: {agent}")
    return ["-Dniijima.background=true", f"-javaagent:{agent.as_posix()}"]
