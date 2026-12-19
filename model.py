"""Fourfold local data and decision rules."""

from datetime import datetime, date
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen, HTTPRedirectHandler, build_opener
from html.parser import HTMLParser
import xml.etree.ElementTree as ET

VALUES = ["时间", "精力", "健康", "财富"]
KINDS = ["日程", "行为", "备忘", "复盘"]
IMPACTS = [["消耗", "平稳", "恢复"], ["不利", "中性", "有益"], ["支出", "中性", "积累"]]
FORMAT = "%Y-%m-%d %H:%M"


def empty():
    return dict(version=1, rows=[], sources=[], limits=[360, 2, 30, 45], running=None)


def http(url):
    return urlsplit(url).scheme in ("http", "https") and bool(urlsplit(url).hostname)


def validate(d):
    if not isinstance(d, dict) or set(d) != set(empty()) or d["version"] != 1:
        raise ValueError("备份格式不正确")
    if not all(type(d[k]) is list for k in ("rows", "sources", "limits")):
        raise ValueError
    if len(d["limits"]) != 4 or any(
        type(n) != int or not 1 <= n <= 1440 for n in d["limits"]
    ):
        raise ValueError
    for s in d["sources"]:
        if set(s) != {"url", "value"} or not http(s["url"]) or s["value"] not in VALUES:
            raise ValueError
    for r in d["rows"] + ([] if d["running"] is None else [d["running"]]):
        if set(r) != set(
            "title kind value at minutes effects note done notified".split()
        ):
            raise ValueError
        if (
            not isinstance(r["title"], str)
            or not r["title"].strip()
            or not isinstance(r["note"], str)
        ):
            raise ValueError
        if (
            r["kind"] not in KINDS
            or r["value"] not in VALUES
            or type(r["minutes"]) != int
            or not 0 <= r["minutes"] <= 1440
        ):
            raise ValueError
        if (
            type(r["effects"]) != list
            or len(r["effects"]) != 3
            or any(type(n) != int or n not in (-1, 0, 1) for n in r["effects"])
        ):
            raise ValueError
        if type(r["done"]) != bool or type(r["notified"]) != bool:
            raise ValueError
        if datetime.strptime(r["at"], FORMAT).strftime(FORMAT) != r["at"]:
            raise ValueError
    return d


def read(path):
    return validate(json.loads(Path(path).read_text(encoding="utf-8-sig")))


def write(path, d):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(validate(d), ensure_ascii=False, indent=2), encoding="utf8"
    )
    os.replace(tmp, path)


def summary(rows):
    acts = [r for r in rows if r["kind"] == "行为"]
    return [
        sum(r["minutes"] for r in acts),
        sum(r["effects"][0] < 0 for r in acts),
        sum(r["minutes"] for r in acts if r["effects"][1] > 0),
        sum(r["minutes"] for r in acts if r["effects"][2] > 0),
    ]


def advice(rows, limits):
    t, e, h, w = summary(rows)
    tips = []
    if t >= limits[0]:
        tips.append("已到用时上限，推迟一项低优先级任务")
    if e >= limits[1]:
        tips.append("精力消耗次数较多，给下一段留出恢复时间")
    if h < limits[2]:
        tips.append("还差 %d 分钟健康投入，可以安排散步" % (limits[2] - h))
    if w < limits[3]:
        tips.append("留出 %d 分钟推进一项长期积累，例如优化重复工作" % (limits[3] - w))
    return tips or ["回顾今天最值得重复的一个行为，写进复盘"]


class Page(HTMLParser):
    active = False
    title = ""

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.active = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.active = False

    def handle_data(self, data):
        if self.active:
            self.title += data


def titles(data, url):
    if b"<!ENTITY" in data.upper() or b"\0" in data:
        raise ValueError("不支持此格式")
    try:
        root = ET.fromstring(data)
        items = root.findall(".//{*}item") + root.findall(".//{*}entry")
        if items:
            for item in items[:15]:
                link = item.find("{*}link")
                dest = (link.get("href") or link.text) if link is not None else None
                yield (item.findtext("{*}title") or "无标题")[:200], (
                    dest if dest and http(dest) else url
                )
            return
    except ET.ParseError:
        pass
    page = Page()
    page.feed(data.decode("utf8", "replace"))
    yield page.title.strip()[:200] or url, url


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not http(newurl):
            raise ValueError
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if not http(url):
        raise ValueError
    with build_opener(Redirect()).open(url, timeout=8) as response:
        return list(titles(response.read(2000000), url))
