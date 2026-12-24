import html
import pathlib
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urljoin

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://recelleclore.co.kr/"
LAB = ROOT / "lab/index.html"
OUT = ROOT / "rss.xml"
ATOM = "http://www.w3.org/2005/Atom"
ET.register_namespace("atom", ATOM)

class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def plain(value):
    p = Text()
    p.feed(value)
    return " ".join(" ".join(p.parts).split())

def sub(parent, key, value):
    ET.SubElement(parent, key).text = value

def anchor(match):
    opening, body = match.group(1), match.group(2)
    number = re.search(r'RECELL LAB\s*/\s*(\d+)', body)
    if not number:
        raise ValueError("Lab article missing stable RECELL LAB number")
    ident = re.search(r'\bid=["\']([^"\']+)["\']', opening)
    if ident:
        if not re.fullmatch(r'[A-Za-z0-9_-]+', ident.group(1)):
            raise ValueError("Invalid Lab article id")
    else:
        opening = opening[:-1] + f' id="lab-{int(number.group(1)):02d}">'
    return opening + body + "</article>"

pattern = re.compile(r'(<article\b[^>]*\bclass=["\'][^"\']*\brc-lab-item\b[^"\']*["\'][^>]*>)([\s\S]*?)</article>', re.I)
source = LAB.read_text(encoding="utf-8")
updated = pattern.sub(anchor, source)
items = []
for match in pattern.finditer(updated):
    opening, body = match.groups()
    ident = re.search(r'\bid=["\']([^"\']+)["\']', opening).group(1)
    title = re.search(r'<h2\b[^>]*>([\s\S]*?)</h2>', body, re.I)
    desc = re.search(r'<p\b[^>]*>([\s\S]*?)</p>', body, re.I)
    if not title or not desc:
        raise ValueError("Lab article missing title or summary")
    title, desc = plain(title.group(1)), plain(desc.group(1))
    if not title or not desc:
        raise ValueError("Empty Lab article title or summary")
    if "rc-lab-pending" in body:
        desc += " · 상세 콘텐츠 이전 준비 중"
    items.append((ident, title, desc))
if not items or len({a for a,_,_ in items}) != len(items):
    raise ValueError("No Lab articles or duplicate article IDs")
rss = ET.Element("rss", version="2.0")
channel = ET.SubElement(rss, "channel")
sub(channel, "title", "RECELL LAB | 리셀에클로")
sub(channel, "link", BASE+"lab/")
sub(channel, "description", "리셀에클로 리셀랩의 피부과학·더마 스킨케어 콘텐츠 소개 및 업데이트")
sub(channel, "language", "ko")
ET.SubElement(channel, f"{{{ATOM}}}link", {"href":BASE+"rss.xml","rel":"self","type":"application/rss+xml"})
for ident, title, desc in items:
    url = BASE+"lab/#"+ident
    item = ET.SubElement(channel, "item")
    sub(item, "title", title)
    sub(item, "link", url)
    ET.SubElement(item, "guid", isPermaLink="true").text = url
    sub(item, "description", desc)
ET.indent(rss, space="  ")
xml = ET.tostring(rss, encoding="utf-8", xml_declaration=True)+b"\n"
assert len(ET.fromstring(xml).findall("./channel/item")) == len(items)
if updated != source:
    LAB.write_text(updated, encoding="utf-8")
if not OUT.exists() or OUT.read_bytes() != xml:
    OUT.write_bytes(xml)
print(f"RSS generated and parsed: {len(items)} Lab summaries, unique links and GUIDs")
