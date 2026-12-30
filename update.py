#!/usr/bin/env python3
"""유튜브에 새로 올라온 새벽묵상 쇼츠와 주일 설교를 찾아 videos.json 에 담습니다.
홈페이지가 이 파일을 읽으므로 사이트를 다시 올릴 필요가 없습니다. 표준 라이브러리만 사용합니다.
사용: python3 update.py"""
import json, os, re, sys, urllib.request
from datetime import date, datetime, timedelta, timezone
from xml.etree import ElementTree as ET

DAWN_CHANNEL = "UCrJlvX1oV7VdQ64dw8HHSuQ"    # @gfbc5073  "[오늘의 묵상]" 쇼츠
SERMON_CHANNEL = "UCXbJIHWnn_-IC5q4M29gI4g"  # @gwangju_fbc  "2026년 12월 27일 ...설교"
KST = timezone(timedelta(hours=9))
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "videos.json")


def feed(channel):
    url = "https://www.youtube.com/feeds/videos.xml?channel_id=" + channel
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    for e in root.findall("a:entry", NS):
        yield (e.findtext("yt:videoId", "", NS), e.findtext("a:title", "", NS).strip(),
               datetime.fromisoformat(e.findtext("a:published", "", NS)).astimezone(KST))


def dawn():
    for vid, title, published in feed(DAWN_CHANNEL):
        if title.startswith("[오늘의 묵상]"):
            yield published.strftime("%Y-%m-%d"), ["https://youtube.com/shorts/" + vid, title[len("[오늘의 묵상]"):].strip()]


def sermons():
    for vid, title, _ in feed(SERMON_CHANNEL):
        m = re.search(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일", title)
        if not m or not ("설교" in title or "예배" in title):
            continue
        try:
            day = date(*map(int, m.groups()))
        except ValueError:
            continue
        if day.weekday() == 6:  # 주일만
            yield day.isoformat(), ["https://youtu.be/" + vid, title]


try:
    with open(OUT, encoding="utf8") as f:
        data = json.load(f)
except FileNotFoundError:
    data = {"dawn": [], "sermons": []}

failed = []
for key, find in (("dawn", dawn), ("sermons", sermons)):
    try:
        have = {row[0]: row[1:] for row in data[key]}
        new = {}
        for day, row in find():  # 피드는 최신순: 같은 날이 여럿이면 가장 새 영상
            new.setdefault(day, row)
        for day, row in new.items():
            if have.get(day) != row:
                print("반영:", key, day, row[1])
        have.update(new)
        data[key] = [[d] + have[d] for d in sorted(have, reverse=True)][:60]
    except Exception as error:
        failed.append("%s: %s" % (key, error))

with open(OUT, "w", encoding="utf8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
    f.write("\n")
if failed:
    sys.exit("유튜브를 읽지 못했습니다 — " + " / ".join(failed))
