"""Exercise the built launcher agent with an in-memory window and no native libraries."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

from background import background_jvm_args


class BackgroundTest(unittest.TestCase):
    def test_old_agent_does_not_claim_cursor_protection(self):
        with tempfile.TemporaryDirectory() as temp:
            jar = Path(temp) / "NewLaunch.jar"
            with ZipFile(jar, "w") as archive:
                archive.writestr("META-INF/MANIFEST.MF", "Niijima-Demo-Windows: 1\n")
            with self.assertRaises(ValueError):
                background_jvm_args(jar)

    def test_launch_modes(self):
        build = Path(__file__).resolve().parents[3] / "PrismLauncher/build-ashbill"
        agent = build / "jars/NewLaunch.jar"
        asm = build / "libraries/launcher"
        jars = [asm / f"{module}-9.7.1.jar" for module in ("asm", "asm-tree")]
        if not all(path.is_file() for path in [agent, *jars]) or not shutil.which("javac"):
            self.skipTest("Requires a local Niijima launcher build and JDK")
        with tempfile.TemporaryDirectory(prefix="Niijima window test ") as temp:
            root = Path(temp)
            jar = Path(shutil.copy2(agent, root))
            (root / "GLFW.java").write_text(GLFW, encoding="utf-8")
            (root / "Connection.java").write_text(CONNECTION, encoding="utf-8")
            subprocess.run(["javac", "-proc:none", "-d", ".", "GLFW.java", "Connection.java"],
                           cwd=root, check=True)
            plan = root / ".niijima-test"
            plan.mkdir()
            for name in ("runner.lock", "demo.used"):
                (plan / name).write_bytes(b"demo")
            (plan / "request.json").write_bytes(b"{}")
            demo = "-Dniijima.automationDemo=" + hashlib.sha256(b"{}").hexdigest()
            protected = background_jvm_args(jar)
            for mode, args in (("foreground", [protected[-1]]), ("background", protected),
                               ("demo", [*protected, demo])):
                with self.subTest(mode=mode):
                    subprocess.run(["java", "-ea", "-Xverify:all", "-Djava.awt.headless=true",
                                    *args, "-cp", os.pathsep.join(map(str, [root, *jars])),
                                    "org.lwjgl.glfw.GLFW", mode], cwd=root, check=True, timeout=20)


CONNECTION = """
package net.minecraft.network;
public class Connection {
    public static void connect(java.net.InetSocketAddress address, boolean local) {}
}
"""

GLFW = """
package org.lwjgl.glfw;
public class GLFW {
    static int desktop, other, visible = 1, focused = 1, onShow = 1;
    public static void glfwWindowHint(int key, int value) {
        if (key == 0x20004) visible = value;
        if (key == 0x20001) focused = value;
        if (key == 0x2000c) onShow = value;
    }
    public static long nglfwCreateWindow(int w, int h, long title, long monitor, long share) {
        return monitor;
    }
    public static void glfwShowWindow(long w) { desktop++; }
    public static void glfwFocusWindow(long w) { desktop++; }
    public static void glfwRestoreWindow(long w) { desktop++; }
    public static void glfwMaximizeWindow(long w) { desktop++; }
    public static void glfwRequestWindowAttention(long w) { desktop++; }
    public static void glfwSetWindowMonitor(long w, long m, int x, int y, int width, int height, int hz) { desktop++; }
    public static void glfwSetCursorPos(long w, double x, double y) { desktop++; }
    public static void glfwSetInputMode(long w, int key, int value) {
        if (key == 0x33001) desktop++; else other++;
    }
    public static void main(String[] args) {
        boolean front = args[0].equals("foreground"), demo = args[0].equals("demo");
        for (int i = 0; i < 2; ++i) {
            visible = focused = onShow = 1;
            assert nglfwCreateWindow(1152, 648, 1, 12, 0) == (front ? 12 : 0);
            assert visible + focused + onShow == (front ? 3 : 0);
        }
        glfwShowWindow(1); glfwFocusWindow(1); glfwRestoreWindow(1);
        glfwMaximizeWindow(1); glfwRequestWindowAttention(1);
        glfwSetWindowMonitor(1, 1, 0, 0, 1600, 900, 60);
        glfwSetCursorPos(1, 576, 324);
        for (int mode = 0x34001; mode <= 0x34004; mode++) glfwSetInputMode(1, 0x33001, mode);
        glfwSetInputMode(1, 0x33002, 1);
        assert desktop == (front ? 11 : 0);
        assert other == (demo ? 0 : 1);
        try {
            net.minecraft.network.Connection.connect(null, false);
            assert !demo;
        } catch (SecurityException expected) { assert demo; }
        System.out.println(args[0] + ": desktop calls=" + desktop);
    }
}
"""
