"""本机读取反馈和投稿。原始 ZIP 只进私有库，待办 Markdown 仅保存编号、类型及摘要。"""
from contextlib import contextmanager
import io
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile
import zipfile
import zlib

import mail_source


TYPES = {"bug": "Bug 反馈", "suggestion": "功能建议", "journal": "通讯投稿"}

# The board is public. Only curated phrases can flow from the private form into it.
TOPICS = [
    ("YSM 模型同步", r"ysm|玩家模型|皮肤同步"), ("账号登录", r"xbox|登录|登陆|令牌|微软账号"),
    ("整合包安装", r"安装|下载|更新失败"), ("启动器", r"启动器|pcl|hmcl|prism"),
    ("网络音乐机", r"音乐机|唱片|刻录"), ("游戏声音", r"音量|没声音|无声|失声|音频|静音"),
    ("列车时刻表", r"时刻表|发车条件"), ("列车信号", r"信号机|闭塞|等灯"),
    ("列车", r"列车|车厢|火车|转向架|车门"), ("轨道", r"铁轨|轨道|道岔"),
    ("车站", r"车站|站台"), ("地图", r"地图|bluemap|线路图"),
    ("教程书", r"教程书|手册"), ("游戏内邮件", r"邮箱|邮件|附件"),
    ("游戏界面", r"界面|按钮|菜单|窗口"), ("服务端连接", r"进服|连不上|断线|掉线|连接失败"),
    ("新岛通讯", r"通讯|投稿"), ("官网", r"网页|网站|官网"),
]
SYMPTOMS = [
    ("时无法移动", r"不能动|无法移动|动不了|没法动|罚站"), ("中途停滞", r"卡住|不动了|停滞"),
    ("失去同步", r"不同步|失同步"), ("响应缓慢", r"太慢|很慢|卡顿|延迟"),
    ("显示异常", r"不显示|看不到|看不见|消失|渲染|残影|错位"),
    ("时游戏崩溃", r"崩溃|闪退|crash"), ("失败", r"失败|不能登录|登陆不能"),
]


def summary(report):
    """新件先由本机按主题和现象归纳，审核后可在原卡片上改写。"""
    text = report["details"] + "\n" + report["title"]
    if re.search(r"ysm|玩家模型", text, re.I) and re.search(r"同步|加载", text):
        if report["type"] == "suggestion" and re.search(r"罚站|不能动|移动|动不了|没法动", text):
            return "优化 YSM 模型同步速度，排查等待期间无法移动的问题"
    if report["type"] == "bug" and re.search(r"xbox|微软账号|登录|登陆", text, re.I):
        if re.search(r"获取|令牌|token|验证|认证", text, re.I):
            return "排查账号认证及获取登录令牌失败的问题"
    topic = next((label for label, pattern in TOPICS if re.search(pattern, text, re.I)), "")
    if report["type"] == "journal":
        return f"审阅{topic}主题来稿" if topic else "审阅《新岛通讯》来稿"
    issue = next((label for label, pattern in SYMPTOMS if re.search(pattern, text, re.I)), "")
    if report["type"] == "suggestion":
        if topic and re.search("速度|速率|加速|很慢|太慢|特别慢", text):
            return f"评估优化{topic}速度"
        return f"评估{topic}改进建议" if topic else "评估玩家提出的功能需求"
    if issue and topic:
        return f"排查{topic}{issue}的问题"
    if issue and issue != "失败":
        return "排查" + issue.lstrip("时") + "的问题"
    return f"核查{topic}异常" if topic else "核查玩家报告的游戏异常"


def collect(source, known):
    """目录可直接读取，也可在指定内网主机上只读运行同一段收件代码。"""
    root = source["root"]
    if not source.get("ssh"):
        yield from mail_source.unseen(root, known)
        return
    reader = Path(mail_source.__file__).read_text("utf-8")
    program = reader + f"\nsend({root!r}, {list(known)!r})\n"
    with tempfile.TemporaryFile() as output:
        subprocess.run(
            ["ssh", "-T", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
             "-oConnectTimeout=6", "--", source["ssh"], "python3 -B -"],
            input=program.encode("utf-8"), stdout=output, check=True, timeout=90,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        output.seek(0)
        while header := output.readline(256):
            name, size = json.loads(header)
            if not mail_source.FILENAME.fullmatch(name) or not 0 < size <= mail_source.MAX_ARCHIVE:
                raise ValueError("Invalid receipt")
            content = output.read(size)
            if len(content) != size:
                raise ValueError("Incomplete receipt")
            yield name, content


def parse(name, content):
    """只读取表单字段及声明的附件，绝不按上传文件名解压到磁盘。"""
    prefix = name.split("-", 1)[0]
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        entry = archive.getinfo(prefix + ".json")
        if sum(i.file_size for i in archive.infolist()) > mail_source.MAX_ARCHIVE:
            raise ValueError("Oversized receipt")
        data = json.loads(archive.read(entry))
        kind = data["type"]
        if (kind not in TYPES or (kind == "journal") != (prefix == "journal")
                or name != f"{prefix}-{data['feedbackId']}.zip"):
            raise ValueError("Unexpected receipt")
        fields = ("title", "details", "createdAt", "byline" if kind == "journal" else "playerId")
        if not all(isinstance(data[k], str) and data[k].strip() for k in fields):
            raise ValueError("Incomplete form")
        files = []
        for item in data["attachments"]:
            path = item["path"]
            if (not path.startswith("attachments/") or path.count("/") != 1 or "\\" in path
                    or not isinstance(item["name"], str) or archive.getinfo(path).file_size != item["bytes"]):
                raise ValueError("Invalid attachment")
            files.append({"name": item["name"], "path": path, "bytes": item["bytes"]})
        if archive.testzip() is not None:
            raise ValueError("Damaged ZIP")
    report = {k: data[k] for k in fields}
    report.update(type=kind, attachments=files)
    for field in ("displayVersion", "channel", "pack-id"):
        if isinstance(data.get(field), (str, int)):
            report[field] = data[field]
    return report


class Mailbox:
    """私有本机库。每个官网提交 ID 只分配一次编号，附件保存在原始 ZIP 内。"""

    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS receipts (
                number INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
                report TEXT NOT NULL, archive BLOB NOT NULL, added INTEGER NOT NULL DEFAULT 0)""")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        try:
            with db:
                yield db
        finally:
            db.close()

    def known(self):
        with self.connect() as db:
            return {row[0] for row in db.execute("SELECT name FROM receipts")}

    def receive(self, entries, numbers=None):
        # 旧编号可以在首次接入时指定。先验证原件，收件中断或坏包不会占号。
        errors = 0
        with self.connect() as db:
            for name, raw in entries:
                try:
                    report = parse(name, raw)
                    body = json.dumps(report)
                except (ValueError, KeyError, TypeError, AttributeError, RuntimeError,
                        zipfile.BadZipFile, zlib.error, EOFError, OSError):
                    errors += 1
                    continue
                db.execute("""INSERT INTO receipts (number,name,report,archive)
                              VALUES (?,?,?,?) ON CONFLICT(name) DO NOTHING""",
                           ((numbers or {}).get(name), name, body, raw))
        return errors

    def items(self, pending=False):
        with self.connect() as db:
            where = " WHERE added=0" if pending else ""
            rows = db.execute("SELECT number,report FROM receipts" + where + " ORDER BY number")
            return {number: json.loads(report) for number, report in rows}

    def mark_added(self, numbers):
        with self.connect() as db:
            db.executemany("UPDATE receipts SET added=1 WHERE number=?", [(n,) for n in numbers])

    def report(self, number):
        with self.connect() as db:
            row = db.execute("SELECT report FROM receipts WHERE number=?", (number,)).fetchone()
        if not row:
            raise KeyError
        return json.loads(row[0])

    def attachment(self, number, index):
        with self.connect() as db:
            row = db.execute("SELECT report,archive FROM receipts WHERE number=?", (number,)).fetchone()
        if row is None or index < 0:
            raise KeyError
        meta = json.loads(row[0])["attachments"][index]
        with zipfile.ZipFile(io.BytesIO(row[1])) as archive:
            return meta["name"], archive.read(meta["path"])
