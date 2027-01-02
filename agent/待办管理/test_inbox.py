"""使用虚构提交和独立清单，不访问真实收件箱。"""
from io import BytesIO
from http.client import HTTPConnection
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from threading import Thread
from zipfile import ZipFile

import inbox
import server


def receipt(number, kind="bug", payload=b"report", **values):
    prefix = "journal" if kind == "journal" else "feedback"
    uid = f"1800000000000-{number:032x}"
    raw = BytesIO()
    who = "byline" if kind == "journal" else "playerId"
    form = {"feedbackId": uid, "schemaVersion": 1, "type": kind, "title": "测试标题",
            "createdAt": "2026-12-31T01:00:00Z", who: "测试署名", "details": "正文\n换行", "attachments": []}
    with ZipFile(raw, "w") as archive:
        if kind != "suggestion":
            path = "attachments/01-配图.png"
            archive.writestr(path, payload)
            form["attachments"].append({"name": "配图.png", "path": path, "bytes": len(payload)})
        form.update(values)
        archive.writestr(prefix + ".json", json.dumps(form))
    return f"{prefix}-{uid}.zip", raw.getvalue()


class SourceTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = {"root": str(self.root)}
        for directory in ["feedback-inbox", "journal-inbox"]:
            (self.root / directory).mkdir()

    def add(self, number, kind="bug", **kw):
        name, content = receipt(number, kind, **kw)
        p = self.root / (name.split("-")[0] + "-inbox") / name
        p.write_bytes(content)
        return p

    def test_three_kinds(self):
        self.add(1, displayVersion="v1.6", payload=b"")
        self.add(2, "suggestion")
        self.add(3, "journal")
        files = dict(inbox.collect(self.source, set()))
        items = {r["type"]: r for r in (inbox.parse(k, v) for k, v in files.items())}
        self.assertEqual(items["journal"]["byline"], "测试署名")
        self.assertEqual(items["suggestion"]["attachments"], [])
        self.assertEqual(items["bug"]["displayVersion"], "v1.6")
        self.assertEqual(items["bug"]["attachments"][0]["bytes"], 0)
        self.assertEqual(list(inbox.collect(self.source, files)), [])

    def test_wrong_attachment_or_id(self):
        with self.assertRaises(ValueError):
            inbox.parse(*receipt(1, attachments=[{"path": "../bad", "name": "bad", "bytes": 0}]))
        with self.assertRaises(ValueError):
            inbox.parse(*receipt(2, feedbackId="mismatch"))

    def test_numbering_attachments_and_reopen(self):
        path = self.root / "private" / "inbox.db"
        box = inbox.Mailbox(path)
        a = receipt(7)
        b = receipt(2, "journal", payload=b"picture")
        c = receipt(9, "suggestion")
        self.assertEqual(box.receive([a, b, ("broken.zip", b"xx")], {b[0]: 1, a[0]: 2}), 1)
        box = inbox.Mailbox(path)
        self.assertEqual(box.known(), {a[0], b[0]})
        self.assertEqual(box.receive([b, a, c]), 0)
        self.assertEqual([r["type"] for r in box.items().values()], ["journal", "bug", "suggestion"])
        self.assertEqual(box.attachment(1, 0), ("配图.png", b"picture"))
        with self.assertRaises(IndexError):
            box.attachment(1, 1)
        with self.assertRaises(KeyError):
            box.attachment(1, -1)


class BoardTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "todo.md"
        self.box = inbox.Mailbox(Path(tmp.name) / "db")
        self.history = "<details>\r\n## 归档\r\n- [x] 已完成\r\n</details>\r\n"
        self.path.write_bytes(("\ufeff## 一、制作\r\n\r\n### inbox\r\n\r\n### 高优先级\r\n\r\n"
                               "- [ ] **C20 · 原有**\r\n  - 备注\r\n\r\n" + self.history).encode())
        forms = [receipt(1, title="玩家名", details="Xbox 登录失败\n<details>"),
                 receipt(2, "suggestion", details="YSM同步速度很慢"),
                 receipt(3, "journal", details="私有来稿")]
        self.box.receive(forms, {f[0]: n for f, n in zip(forms, (6, 7, 18))})
        server.add_pending(self.box, self.path)

    def board(self):
        return server.Board(self.path.read_bytes()).view()

    def change(self, number, **kwargs):
        view = self.board()
        card = next(c for c in view["cards"] if c.get("number") == number)
        server.save(dict(kwargs, revision=view["revision"], id=card["id"]), self.path)

    def test_public_cards_and_private_originals(self):
        cards = self.board()["cards"]
        self.assertEqual([c.get("number") for c in cards], [6, 7, 18, None])
        text = self.path.read_bytes().decode()
        self.assertIn("账号登录", text)
        for word in ("测试标题", "玩家名", "测试署名", "私有来稿", "配图.png", "feedbackId"):
            self.assertNotIn(word, text)
        self.assertEqual(self.box.report(18)["details"], "私有来稿")
        self.assertTrue(text.startswith("\ufeff##"))
        self.assertTrue(text.endswith(self.history))

    def test_move_edit_check_sort_and_next_receipt(self):
        first, last = self.board()["groups"]
        self.change(7, action="move", group=last["id"])
        self.change(7, action="check", done=True)
        self.change(7, action="edit", group=first["id"], text="整理后的摘要")
        self.change(7, action="move", group=first["id"], before=self.board()["cards"][0]["id"])
        self.box.receive([receipt(2, "suggestion"), receipt(4)])
        server.add_pending(self.box, self.path)
        cards = self.board()["cards"]
        self.assertEqual([c.get("number") for c in cards], [19, 7, 6, 18, None])
        self.assertTrue(cards[0]["text"].startswith("**A19 · "))
        self.assertEqual(cards[1]["text"], "**A7 · 功能建议 · 整理后的摘要**")
        self.assertTrue(cards[1]["done"])
        self.assertIn("备注", cards[-1]["text"])
        self.assertTrue(self.path.read_bytes().endswith(self.history.encode()))

    def test_interrupted_save_and_conflict(self):
        old = self.board()
        with self.box.connect() as db:
            db.execute("UPDATE receipts SET added=0")
        server.add_pending(self.box, self.path)
        self.assertEqual(old, self.board())
        self.change(6, action="check", done=True)
        with self.assertRaises(FileExistsError):
            server.save(dict(revision=old["revision"], id=old["cards"][0]["id"],
                             action="check", done=False), self.path)
        self.assertTrue(self.board()["cards"][0]["done"])
        with self.assertRaises(ValueError):
            self.change(6, action="edit", text="覆盖\n### 其他类别")

    def test_legacy_ticket_keeps_number(self):
        self.path.write_bytes(self.path.read_bytes().replace(b"**A7 ", b"**#7 "))
        with self.box.connect() as db:
            db.execute("UPDATE receipts SET added=0 WHERE number=7")
        server.add_pending(self.box, self.path)
        self.assertEqual([c.get("number") for c in self.board()["cards"]], [6, 7, 18, None])
        self.change(7, action="edit", text="新摘要")
        self.assertEqual(self.board()["cards"][1]["text"], "**A7 · 功能建议 · 新摘要**")

    def test_processed_mail_stays_out(self):
        old = self.path.read_bytes()
        self.path.write_bytes(b"\r\n".join(line for line in old.split(b"\r\n") if b"**A7 " not in line))
        self.box.receive([receipt(2, "suggestion")])
        server.add_pending(self.box, self.path)
        self.assertNotIn(7, [c.get("number") for c in self.board()["cards"]])

    def test_loopback_flow_and_offline_recovery(self):
        root = self.path.parent
        for prefix in ("feedback", "journal"):
            (root / (prefix + "-inbox")).mkdir()
        name, data = receipt(20, "journal", title="<img onerror=x>", payload=b"photo")
        (root / "journal-inbox" / name).write_bytes(data)
        config = {"database": str(self.box.path), "root": str(root)}
        http = server.TodoServer(config, ("127.0.0.1", 0), self.path)
        self.addCleanup(http.server_close)
        Thread(target=http.serve_forever, daemon=True).start()
        self.addCleanup(http.shutdown)

        def request(path, data=None, status=200, **extra):
            conn = HTTPConnection(*http.server_address, timeout=5)
            headers = {"Host": server.URL[7:], "Origin": server.URL,
                       "Content-Type": "application/json", **extra}
            conn.request("POST" if data else "GET", path, json.dumps(data) if data else None, headers)
            res = conn.getresponse()
            self.assertEqual(res.status, status)
            body = res.read()
            conn.close()
            return body

        def poll():
            http.next_poll = 0
            http.refresh()
            self.assertTrue(http.poll_lock.acquire(timeout=4))
            http.poll_lock.release()
            return json.loads(request("/api/board"))

        view = poll()
        card = view["cards"][0]
        self.assertEqual(card["number"], 19)
        self.assertNotIn("onerror", str(view))
        self.assertEqual(json.loads(request("/api/receipt/19"))["title"], "<img onerror=x>")
        self.assertEqual(request("/api/attachment/19/0"), b"photo")
        request("/api/attachment/19/1", status=404)
        request("/api/receipt/19", status=403, **{"Sec-Fetch-Site": "cross-site"})
        request("/api/receipt/19", status=403, Host="not-local")
        change = dict(id=card["id"], action="move", group=view["groups"][1]["id"],
                      revision=view["revision"])
        request("/api/board", change, status=403, Origin="https://example.org")
        updated = json.loads(request("/api/board", change))
        request("/api/board", change, status=409)
        config["root"] = str(root / "missing")
        offline = poll()
        self.assertTrue(offline["offline"])
        self.assertEqual(offline["cards"], updated["cards"])
        self.assertEqual(request("/api/attachment/19/0"), b"photo")
        config["root"] = str(root)
        self.assertEqual(poll(), updated)
