"""四衡 / Fourfold. GPL-3.0-only."""

import sys
import os
from pathlib import Path
from datetime import datetime, timedelta
from copy import deepcopy
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QFormLayout,
    QDialog,
    QLabel,
    QPushButton,
    QComboBox,
    QSpinBox,
    QLineEdit,
    QTextEdit,
    QDateTimeEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QMessageBox,
    QCalendarWidget,
    QStackedWidget,
    QFileDialog,
    QProgressBar,
    QListWidget,
    QInputDialog,
    QSystemTrayIcon,
    QMenu,
    QStyle,
    QDialogButtonBox,
    QFrame,
)
from PyQt5.QtCore import Qt, QDate, QDateTime, QTimer, QThread, pyqtSignal, QLockFile
from PyQt5.QtGui import QColor, QTextCharFormat, QFont, QIcon, QPixmap, QPainter
from model import (
    VALUES,
    KINDS,
    IMPACTS,
    FORMAT,
    empty,
    read,
    write,
    summary,
    advice,
    http,
    fetch,
)

HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Fourfold"
COLORS = ["#2664ba", "#b66c18", "#138368", "#8252b4"]
QFMT = "yyyy-MM-dd HH:mm"
STYLE = """
QWidget {font: 10pt "Microsoft YaHei UI";color:#20344b;}
QMainWindow,QDialog {background:#f3f6fa}
QLabel {background:transparent}
QFrame#side {background:#142a41;border-radius:14px}
#side QLabel {color:#ccdeee}
QLabel#heading {font-size:21pt;font-weight:bold}
QLabel#brand {font-size:17pt;font-weight:bold;color:white}
QLabel#small {color:#5b7187}
QFrame#card, QTableWidget,QListWidget {background:white;border:1px solid #dfe7ef;border-radius:10px}
QPushButton {border:none;border-radius:7px;padding:9px 14px;background:#e3ebf4;font-weight:600}
QPushButton:hover {background:#cadbec}
QPushButton#nav {background:transparent;color:#ccdceb;text-align:left;padding:12px 17px}
QPushButton#nav:checked,QPushButton#nav:hover {background:#294862;color:white}
QPushButton#primary {background:#127865;color:white}
QPushButton#primary:hover {background:#0a5d4e}
QLineEdit,QSpinBox,QDateTimeEdit,QTextEdit,QComboBox {background:white;border:1px solid #cfdae6;border-radius:5px;padding:6px}
QHeaderView::section {padding:9px;background:#eaf0f6;color:#516782;border:none;text-align:left}
QTableWidget,QListWidget {selection-background-color:#daf2ec;selection-color:#193449;outline:none}
QListWidget::item {padding:9px}
QCalendarWidget QWidget#qt_calendar_navigationbar {background:#294862}
QCalendarWidget QToolButton {color:white;padding:6px}
"""


def label(text, name=""):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(name)
    return w


def button(text, callback, name=""):
    b = QPushButton(text)
    b.setObjectName(name)
    b.clicked.connect(lambda: callback())
    return b


def box(layout, *widgets):
    for w in widgets:
        if w is None:
            layout.addStretch()
        elif isinstance(w, (QVBoxLayout, QHBoxLayout)):
            layout.addLayout(w)
        else:
            layout.addWidget(w)
    return layout


def line(*widgets):
    return box(QHBoxLayout(), *widgets)


def combo(values, current):
    w = QComboBox()
    w.addItems(values)
    w.setCurrentText(current)
    return w


def spin(n, minimum=0):
    w = QSpinBox()
    w.setRange(minimum, 1440)
    w.setValue(n)
    return w


def buttons(dialog):
    b = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
    b.button(b.Save).setText("保存")
    b.button(b.Cancel).setText("取消")
    b.accepted.connect(dialog.accept)
    b.rejected.connect(dialog.reject)
    return b


def entry(kind, title="", value="时间", note="", day=None):
    return dict(
        kind=kind,
        title=title,
        value=value,
        note=note,
        done=False,
        notified=False,
        at=(day or QDate.currentDate()).toString("yyyy-MM-dd")
        + datetime.now().strftime(" %H:%M"),
        minutes=30 if kind in KINDS[:2] else 0,
        effects=[0, 0, 0],
    )


class Editor(QDialog):
    def __init__(self, parent, r):
        super().__init__(parent)
        self.setWindowTitle("四衡  /  详情")
        self.setMinimumWidth(480)
        f = QFormLayout(self)
        f.setSpacing(14)
        self.kind = combo(KINDS, r["kind"])
        self.title = QLineEdit(r["title"])
        self.title.setPlaceholderText("你打算做什么，或刚刚做了什么？")
        self.when = QDateTimeEdit(QDateTime.fromString(r["at"], QFMT))
        self.when.setDisplayFormat(QFMT)
        self.when.setCalendarPopup(True)
        self.minutes = spin(r["minutes"])
        self.value = combo(VALUES, r["value"])
        self.note = QTextEdit()
        self.note.setPlainText(r["note"])
        self.note.setPlaceholderText("记录动机、想法的变化，或下一步行动…")
        self.note.setFixedHeight(96)
        f.addRow("类型", self.kind)
        f.addRow("标题", self.title)
        f.addRow("开始时间", self.when)
        f.addRow("时长（分钟）", self.minutes)
        f.addRow("主要价值", self.value)
        self.effects = [combo(v, v[n + 1]) for v, n in zip(IMPACTS, r["effects"])]
        for k, w in zip(VALUES[1:], self.effects):
            f.addRow(k + "影响", w)
        f.addRow("备注", self.note)
        f.addRow(label("日程到点提醒。仅「行为」计入实际投入。", "small"))
        f.addRow(buttons(self))
        self.title.setFocus()

    def accept(self):
        if not self.title.text().strip():
            self.title.setFocus()
            return
        super().accept()

    def data(self):
        r = entry(
            self.kind.currentText(),
            self.title.text().strip(),
            self.value.currentText(),
            self.note.toPlainText(),
        )
        r.update(
            at=self.when.dateTime().toString(QFMT),
            minutes=self.minutes.value(),
            effects=[w.currentIndex() - 1 for w in self.effects],
        )
        return r


class Reader(QThread):
    found = pyqtSignal(object)

    def __init__(self, sources):
        super().__init__()
        self.sources = sources

    def run(self):
        result = []
        for s in self.sources:
            try:
                result.extend((s["value"], t, u) for t, u in fetch(s["url"]))
            except Exception:
                result.append((s["value"], "读取失败 · " + s["url"], None))
        self.found.emit(result)


class Window(QMainWindow):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.d = read(path) if path.exists() else empty()
        self.setWindowTitle("四衡   /   Fourfold     0.1.0")
        self.resize(1130, 760)
        self.setMinimumSize(990, 660)
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(14, 14, 24, 14)
        outer.setSpacing(24)
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(174)
        nav = QVBoxLayout(side)
        nav.setContentsMargins(13, 27, 13, 20)
        box(nav, label("  四衡", "brand"), label("   F O U R F O L D"))
        nav.addSpacing(32)
        self.pages = QStackedWidget()
        self.tabs = []
        for i, text in enumerate(
            ["今日工作台", "日历与记录", "行为复盘", "资料收件箱", "规则与数据"]
        ):
            b = button(text, lambda i=i: self.go(i), "nav")
            b.setCheckable(True)
            self.tabs.append(b)
            nav.addWidget(b)
            page = QWidget()
            lay = QVBoxLayout(page)
            lay.setContentsMargins(0, 12, 0, 8)
            lay.setSpacing(15)
            self.pages.addWidget(page)
        self.clock = label("")
        box(nav, None, self.clock, label("  本机存储   /   v0.1"))
        box(outer, side, self.pages)
        self.day = QCalendarWidget()
        self.day.setMaximumHeight(280)
        self.day.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self.day.selectionChanged.connect(self.refresh)
        self.tables = []
        self.cards = []
        self.tip = label("")
        self.tip.setWordWrap(True)
        self.tip.setStyleSheet(
            "background:#dff2ec;color:#145e52;padding:13px;border-radius:8px"
        )
        self.dateTitle = label("", "heading")
        self.runButton = button("", self.timer_action, "primary")
        self.quick = QLineEdit()
        self.quick.setPlaceholderText("快速备忘，按回车保存…")
        self.quick.returnPressed.connect(self.memo)
        for i in range(2):
            lay = self.layout_at(i)
            table = QTableWidget(0, 5)
            table.setHorizontalHeaderLabels(
                ["开始", "事项", "类型", "主要价值", "时长"]
            )
            table.verticalHeader().hide()
            table.verticalHeader().setDefaultSectionSize(44)
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            table.setEditTriggers(QAbstractItemView.NoEditTriggers)
            table.setSelectionBehavior(QAbstractItemView.SelectRows)
            table.setSelectionMode(QAbstractItemView.SingleSelection)
            table.setShowGrid(False)
            table.doubleClicked.connect(lambda _: self.edit_selected())
            self.tables.append(table)
            if i == 0:
                box(lay, line(self.dateTitle, None, self.runButton))
                cards = QHBoxLayout()
                for name, color in zip(VALUES, COLORS):
                    card = QFrame()
                    card.setObjectName("card")
                    title = label(name)
                    title.setStyleSheet("color:" + color + ";font-weight:bold")
                    count = label("")
                    count.setStyleSheet("font-size:16pt;font-weight:bold")
                    bar = QProgressBar()
                    bar.setFixedHeight(5)
                    bar.setTextVisible(False)
                    bar.setStyleSheet(
                        "QProgressBar{background:#eef2f6;border:none}QProgressBar::chunk{background:"
                        + color
                        + "}"
                    )
                    desc = label("", "small")
                    box(QVBoxLayout(card), title, count, bar, desc)
                    self.cards.append((count, bar, desc))
                    cards.addWidget(card)
                box(
                    lay,
                    cards,
                    self.tip,
                    line(self.quick, button("保存备忘", self.memo)),
                )
            else:
                box(lay, label("日历与记录", "heading"), self.day)
            box(
                lay,
                line(
                    label("当日时间线"),
                    None,
                    button("补录行为", lambda: self.add("行为")),
                    button("＋ 新建日程", lambda: self.add("日程"), "primary"),
                ),
                table,
                line(
                    button("编辑", self.edit_selected),
                    button("完成并记录", self.finish),
                    button("删除", self.remove),
                    None,
                    label("双击查看详情", "small"),
                ),
            )
        self.report = QTextEdit()
        self.report.setReadOnly(True)
        box(
            self.layout_at(2),
            line(
                label("近七天复盘", "heading"),
                None,
                button("写复盘", lambda: self.add("复盘"), "primary"),
            ),
            self.report,
        )
        self.sources = QListWidget()
        self.sources.setMaximumHeight(130)
        self.news = QListWidget()
        self.items = []
        self.reader = None
        self.last = None
        box(
            self.layout_at(3),
            line(
                label("资料收件箱", "heading"),
                None,
                button("添加来源", self.source),
                button("移除来源", self.drop),
                button("刷新", self.load_news, "primary"),
            ),
            label(
                "添加可信网页或 RSS。运行期间每日读取，只有你选中的内容会保存为日程。",
                "small",
            ),
            self.sources,
            self.news,
            line(
                button("打开原文", self.open_item),
                None,
                button("转为日程", self.convert, "primary"),
            ),
        )
        self.inputs = [spin(n, 1) for n in self.d["limits"]]
        settings = self.layout_at(4)
        box(
            settings,
            label("规则与数据", "heading"),
            label(
                "每天的行为参考线   /   达到上限时建议放缓，低于目标时提示补足。",
                "small",
            ),
        )
        for text, w in zip(
            [
                "记录总时长上限（分钟）",
                "消耗精力的行为上限（次）",
                "有益健康的时间目标（分钟）",
                "财富积累的时间目标（分钟）",
            ],
            self.inputs,
        ):
            settings.addLayout(line(label(text), None, w))
        box(
            settings,
            line(None, button("保存规则", self.rules, "primary")),
            label("本地 JSON 备份"),
            label(
                "备份含个人记录与网址，请妥善保管。导入会覆盖当前数据并保留旧副本。",
                "small",
            ),
            line(
                button("导出备份", self.export), button("导入备份", self.restore), None
            ),
            None,
            label("四衡   ·   Fourfold 0.1.0    /    GPL-3.0-only"),
        )
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        menu = QMenu(self)
        menu.addAction("显示四衡", self.showNormal)
        menu.addAction("退出", QApplication.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda why: self.showNormal() if why == QSystemTrayIcon.Trigger else None
        )
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.today = QDate.currentDate()
        self.go(0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)
        self.tick()

    def layout_at(self, i):
        return self.pages.widget(i).layout()

    def go(self, i):
        for n, b in enumerate(self.tabs):
            b.setChecked(n == i)
        self.pages.setCurrentIndex(i)
        self.refresh()

    def save(self):
        try:
            write(self.path, self.d)
        except Exception as e:
            QMessageBox.critical(self, "保存失败", "请立即导出备份。" + str(e))
        self.refresh()

    def rules(self):
        self.d["limits"] = [w.value() for w in self.inputs]
        self.save()
        self.go(0)

    def date(self):
        return (
            self.day.selectedDate()
            if self.pages.currentIndex() == 1
            else QDate.currentDate()
        )

    def rows(self, day):
        return sorted(
            [r for r in self.d["rows"] if r["at"][:10] == day.toString(Qt.ISODate)],
            key=lambda r: r["at"],
        )

    def refresh(self):
        today = QDate.currentDate()
        self.dateTitle.setText(
            today.toString("M 月 d 日")
            + "   周"
            + "一二三四五六日"[today.dayOfWeek() - 1]
        )
        rows = self.rows(today)
        for (count, bar, desc), n, limit, unit, key in zip(
            self.cards,
            summary(rows),
            self.d["limits"],
            ["分钟", "次", "分钟", "分钟"],
            ["记录上限", "消耗上限", "有益目标", "积累目标"],
        ):
            count.setText(f"{n} {unit}")
            desc.setText(f"{key}  {limit} {unit}")
            bar.setValue(min(100, n * 100 // limit))
        self.tip.setText("行动建议    " + advice(rows, self.d["limits"])[0])
        self.day.setDateTextFormat(QDate(), QTextCharFormat())
        fmt = QTextCharFormat()
        fmt.setBackground(QColor("#cbefe4"))
        for r in self.d["rows"]:
            self.day.setDateTextFormat(QDate.fromString(r["at"][:10], Qt.ISODate), fmt)
        for table, records in zip(
            self.tables, [rows, self.rows(self.day.selectedDate())]
        ):
            table.setRowCount(len(records))
            for y, r in enumerate(records):
                for x, t in enumerate(
                    [
                        r["at"][11:],
                        r["title"],
                        "已完成" if r["done"] else r["kind"],
                        r["value"],
                        str(r["minutes"]) + " 分钟" if r["minutes"] else "—",
                    ]
                ):
                    cell = QTableWidgetItem(t)
                    if x != 1:
                        cell.setTextAlignment(Qt.AlignCenter)
                    if x == 3:
                        cell.setForeground(QColor(COLORS[VALUES.index(t)]))
                    table.setItem(y, x, cell)
        lines = []
        for i in range(7):
            day = today.addDays(-i)
            records = self.rows(day)
            t, e, h, w = summary(records)
            plan = sum(r["minutes"] for r in records if r["kind"] == "日程")
            lines.append(
                f"{day.toString(Qt.ISODate)}    计划 {plan} 分钟    实际 {t} 分钟    消耗 {e} 次    健康 {h} 分钟    积累 {w} 分钟"
            )
            if i == 0:
                lines += advice(records, self.d["limits"])
            lines.extend(
                r["title"] + "   " + r["note"] for r in records if r["kind"] == "复盘"
            )
            lines.append("")
        self.report.setPlainText("\n\n".join(lines))
        self.sources.clear()
        self.sources.addItems(
            [s["value"] + "    " + s["url"] for s in self.d["sources"]]
        )
        self.time_label()

    def memo(self):
        if self.quick.text().strip():
            self.d["rows"].append(entry("备忘", self.quick.text().strip()))
            self.quick.clear()
            self.save()

    def add(self, kind):
        self.edit(entry(kind, day=self.date()))

    def edit(self, r, old=None, complete=None, stop=False):
        dlg = Editor(self, r)
        if complete or stop:
            dlg.kind.setEnabled(False)
        if dlg.exec_():
            new = dlg.data()
            if old is not None:
                if old["kind"] == new["kind"] == "日程":
                    new["done"] = old["done"]
                    new["notified"] = old["notified"] and old["at"] == new["at"]
                old.update(new)
            else:
                self.d["rows"].append(new)
            if complete:
                complete["done"] = True
            if stop:
                self.d["running"] = None
            self.day.setSelectedDate(QDate.fromString(new["at"][:10], Qt.ISODate))
            self.save()

    def selected(self):
        i = self.tables[self.pages.currentIndex()].currentRow()
        if i >= 0:
            return self.rows(self.date())[i]
        QMessageBox.information(self, "四衡", "请先选中一行。")

    def edit_selected(self):
        r = self.selected()
        if r:
            self.edit(r, r)

    def finish(self):
        r = self.selected()
        if not r:
            return
        if r["kind"] != "日程" or r["done"]:
            QMessageBox.information(self, "四衡", "请选中未完成的日程。")
            return
        self.edit(dict(r, kind="行为"), complete=r)

    def remove(self):
        r = self.selected()
        if (
            r
            and QMessageBox.question(self, "删除", "删除选中的记录？")
            == QMessageBox.Yes
        ):
            self.d["rows"].pop(next(i for i, v in enumerate(self.d["rows"]) if v is r))
            self.save()

    def elapsed(self):
        return max(
            0,
            int(
                (
                    datetime.now() - datetime.strptime(self.d["running"]["at"], FORMAT)
                ).total_seconds()
                / 60
            ),
        )

    def timer_action(self):
        r = self.d["running"]
        if r:
            self.edit(dict(r, minutes=min(1440, self.elapsed())), stop=True)
        else:
            title, ok = QInputDialog.getText(self, "开始计时", "现在做什么？")
            if ok and title.strip():
                self.d["running"] = entry("行为", title.strip())
                self.save()

    def time_label(self):
        self.clock.setText(datetime.now().strftime("  %H:%M:%S"))
        r = self.d["running"]
        self.runButton.setText(
            ("结束  " + r["title"][:10] + f"  ·  {self.elapsed()} 分钟")
            if r
            else "▶   开始计时"
        )

    def tick(self):
        self.time_label()
        if self.today != QDate.currentDate():
            self.today = QDate.currentDate()
            self.refresh()
        if self.last != self.today:
            self.load_news()
        now = datetime.now().strftime(FORMAT)
        due = [
            r
            for r in self.d["rows"]
            if r["kind"] == "日程"
            and not r["done"]
            and not r["notified"]
            and now[:10] == r["at"][:10]
            and r["at"] <= now
        ]
        if due:
            for r in due:
                r["notified"] = True
            self.save()
            msg = "\n".join(r["title"] for r in due)
            if self.tray.isVisible() and self.tray.supportsMessages():
                self.tray.showMessage("四衡 · 日程提醒", msg)
            else:
                QMessageBox.information(self, "日程提醒", msg)

    def closeEvent(self, event):
        if self.tray.isVisible():
            event.ignore()
            self.hide()
            self.tray.showMessage("四衡", "已在托盘运行，右键可退出。")

    def source(self):
        url, ok = QInputDialog.getText(self, "订阅", "可信的 http(s) 网址")
        if not ok:
            return
        try:
            valid = http(url)
        except ValueError:
            valid = False
        if not valid:
            return QMessageBox.warning(self, "网址", "网址无效")
        value, ok = QInputDialog.getItem(self, "价值", "关注方向", VALUES, 0, False)
        if ok:
            self.d["sources"].append(dict(url=url, value=value))
            self.save()
            self.last = None

    def drop(self):
        i = self.sources.currentRow()
        if i >= 0:
            self.d["sources"].pop(i)
            self.save()
            self.last = None

    def load_news(self):
        if self.reader and self.reader.isRunning():
            return
        self.last = QDate.currentDate()
        self.news.clear()
        self.items = []
        if not self.d["sources"]:
            return
        self.news.addItem("正在读取…")
        self.reader = Reader(deepcopy(self.d["sources"]))
        self.reader.found.connect(self.populate)
        self.reader.start()

    def populate(self, items):
        self.items = items
        self.news.clear()
        self.news.addItems([v + "    " + t for v, t, u in items])

    def item(self):
        i = self.news.currentRow()
        if 0 <= i < len(self.items) and self.items[i][2]:
            return self.items[i]

    def open_item(self):
        item = self.item()
        if item:
            import webbrowser

            webbrowser.open(item[2])

    def convert(self):
        item = self.item()
        if item:
            v, t, u = item
            self.edit(entry("日程", "实践 · " + t, v, u))

    def export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "导出", "Fourfold-backup.json", "JSON (*.json)"
        )
        if path:
            try:
                write(path, self.d)
            except Exception as e:
                QMessageBox.warning(self, "导出失败", str(e))

    def restore(self):
        path, _ = QFileDialog.getOpenFileName(self, "导入", "", "JSON (*.json)")
        if not path:
            return
        try:
            data = read(path)
            if (
                QMessageBox.question(
                    self,
                    "覆盖本机数据",
                    f"导入 {len(data['rows'])} 条记录和 {len(data['sources'])} 个联网来源？仅导入可信备份。",
                )
                == QMessageBox.Yes
            ):
                write(
                    self.path.with_name(
                        datetime.now().strftime("before-%Y%m%d-%H%M%S%f.json")
                    ),
                    self.d,
                )
                write(self.path, data)
                self.d = data
                self.last = None
                for w, n in zip(self.inputs, data["limits"]):
                    w.setValue(n)
                self.refresh()
        except Exception:
            QMessageBox.warning(self, "导入失败", "请检查备份内容和本机目录权限。")


def application():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    icon = QPixmap(64, 64)
    icon.fill(QColor("#142a41"))
    p = QPainter(icon)
    for n, color in enumerate(["#77abff", "#ffd184", "#5cdfb8", "#d0a6fa"]):
        p.fillRect(10 + n % 2 * 24, 10 + n // 2 * 24, 20, 20, QColor(color))
    p.end()
    app.setWindowIcon(QIcon(icon))
    return app


if __name__ == "__main__":
    app = application()
    if "--smoke-test" in sys.argv:
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as temp:
            probe = Window(Path(temp) / "probe.json")
            probe.tray.hide()
            probe.quick.setText("test")
            probe.memo()
            for index in range(5):
                probe.go(index)
                probe.grab()
            sys.exit(0 if read(probe.path)["rows"][0]["title"] == "test" else 1)
    HOME.mkdir(exist_ok=True, parents=True)
    lock = QLockFile(str(HOME / "app.lock"))
    if not lock.tryLock(100):
        QMessageBox.information(None, "四衡", "请检查系统托盘，或检查数据目录权限。")
        sys.exit()
    try:
        window = Window(HOME / "data.json")
    except Exception as exc:
        QMessageBox.critical(None, "启动失败", str(exc) + "\n请检查 " + str(HOME))
        sys.exit(1)
    window.show()
    sys.exit(app.exec_())
