import os

if __name__ != "__main__":
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from app import application, Window, Editor, entry, QDate, QDialog, QMessageBox
from model import summary, advice, empty, read, write, titles, validate, http


def demo():
    data = empty()
    for at, title, value, mins, effects, kind in [
        ("08:10", "沿河快走，听完一节课", "健康", 35, [1, 1, 0], "行为"),
        ("09:00", "把每周报表整理成自动化模板", "时间", 80, [-1, 0, 1], "行为"),
        ("10:30", "核对本月项目回款", "财富", 25, [0, 0, 1], "行为"),
        ("11:00", "午后留一段不被打扰的时间", "精力", 0, [0, 0, 0], "备忘"),
        ("14:30", "评估下季度的合作方案", "财富", 45, [-1, 0, 1], "日程"),
    ]:
        r = entry(kind, title, value)
        r.update(at=r["at"][:11] + at, minutes=mins, effects=effects, notified=True)
        data["rows"].append(r)
    return data


class Logic(unittest.TestCase):
    def test_actual_only(self):
        self.assertEqual(summary(demo()["rows"]), [140, 1, 35, 105])

    def test_rules(self):
        self.assertEqual(len(advice(demo()["rows"], [130, 1, 40, 110])), 4)

    def test_import(self):
        for key, value in [("limits", [0] * 4), ("rows", [{}]), ("version", 2)]:
            with self.assertRaises(ValueError):
                validate(dict(empty(), **{key: value}))

    def test_feeds(self):
        self.assertFalse(http("file:///private"))
        for xml in [
            b"<rss><item><title>A</title></item></rss>",
            b'<feed xmlns="urn:a"><entry><title>A</title></entry></feed>',
            b"<html><title>A</title></html>",
        ]:
            self.assertEqual(
                list(titles(xml, "https://example.org")), [("A", "https://example.org")]
            )

    def test_save(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.json"
            write(path, demo())
            with self.assertRaises(ValueError):
                write(path, {})
            self.assertEqual(read(path), demo())


class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = application()

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.path = Path(self.tmp.name) / "test.json"
        write(self.path, demo())
        self.w = Window(self.path)

    def tearDown(self):
        self.w.timer.stop()
        self.w.tray.hide()
        self.w.deleteLater()
        self.tmp.cleanup()

    def test_pages(self):
        for i in range(5):
            self.w.go(i)
        self.w.day.setSelectedDate(QDate.currentDate().addDays(-1))
        self.assertEqual(self.w.tables[1].rowCount(), 0)

    def test_reminder(self):
        self.w.tray.hide()
        self.w.d["rows"].append(entry("日程", "提醒"))
        with patch.object(QMessageBox, "information") as alert:
            self.w.tick()
            self.w.tick()
            alert.assert_called_once()

    def test_memo(self):
        self.w.quick.setText("想法")
        self.w.memo()
        self.assertEqual(read(self.path)["rows"][-1]["title"], "想法")

    def test_complete(self):
        self.w.tables[0].selectRow(4)
        with patch.object(Editor, "exec_", return_value=QDialog.Accepted):
            self.w.finish()
        data = read(self.path)
        self.assertTrue(data["rows"][4]["done"])
        self.assertEqual(summary(data["rows"])[0], 185)

    def test_timer(self):
        with patch("app.QInputDialog.getText", return_value=("记录", True)):
            self.w.timer_action()
        self.assertIsNotNone(read(self.path)["running"])
        with patch.object(Editor, "exec_", return_value=QDialog.Accepted):
            self.w.timer_action()
        self.assertIsNone(read(self.path)["running"])


if __name__ == "__main__":
    app = application()
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "demo.json"
        write(path, demo())
        w = Window(path)
        w.ensurePolished()
        app.processEvents()
        w.grab().save("preview.png")
