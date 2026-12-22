"""从相邻的原画、分镜数据与排版文件，在新目录重排试稿。"""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description="重排《怎么下车》的手绘分镜和 1.5 复看手记")
    parser.add_argument("dest", type=Path, help="用来保存本次重排结果的新目录")
    root = Path(__file__).resolve().parent
    dest = parser.parse_args().dest.expanduser().resolve()
    if dest.is_relative_to(root.parent):
        parser.error("请在稿件目录之外指定新的输出位置。")
    if dest.exists():
        parser.error(f"{dest} 已存在，请另选本次重排的目录。")
    dest.mkdir(parents=True)
    output = dest / "混合分镜-四类-1222"
    scripts = output / "制作"
    shutil.copytree(root / "首稿原画", dest / "draft")
    shutil.copytree(root / "制作", scripts, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(root.parent / "取景与剪辑.md", output)
    for name in ("出分镜", "连读", "出翻页", "笔记排版", "校核"):
        subprocess.run([sys.executable, "-B", str(scripts / (name + ".py"))], cwd=scripts, check=True)
    print(f"本次重排保存在 {output}")


if __name__ == "__main__":
    main()
