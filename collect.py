import hashlib, html, json, os, re, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

# (출처 이름, RSS 주소, 언어) - 출처는 여기에 추가
FEEDS = [
    ("NASA", "https://www.nasa.gov/news-release/feed/", "en"),
    ("ESA", "https://www.esa.int/rssfeed/Our_Activities/Space_Science", "en"),
    ("과학기술정보통신부", "https://www.msit.go.kr/user/rss/rss.do?bbsSeqNo=94", "ko"),
]
MAX_NEW = 15   # 한 번에 처리할 최대 건수 (API 비용 상한)
KEEP = 300

def clean(text):
    return " ".join(re.sub(r"<[^>]+>", " ", html.unescape(text or "")).split())

def parse(xml_bytes, source, lang):
    for it in ET.fromstring(xml_bytes).iter("item"):
        link = (it.findtext("link") or "").strip()
        title = clean(it.findtext("title"))
        if not title or not link.startswith("http"):
            continue
        try:
            date = parsedate_to_datetime(it.findtext("pubDate")).isoformat()
        except (TypeError, ValueError):
            date = datetime.now(timezone.utc).isoformat()
        yield {"id": hashlib.sha1(link.encode()).hexdigest(), "source": source, "lang": lang,
               "title": title, "desc": clean(it.findtext("description"))[:1500],
               "link": link, "date": date}

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "science-news-bot/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def translate(item):
    from anthropic import Anthropic
    prompt = ("다음 과학 뉴스를 한국어로 옮겨줘. 원문에 없는 사실은 넣지 말고, '주장/계획'을 '성공'으로 바꾸지 마. "
              "rocket/launch vehicle은 '미사일'이 아니라 '로켓'. 요약은 원문을 그대로 번역하지 말고 네 말로 2문장 이내.\n"
              '형식: {"title": "...", "summary": "..."} JSON만.\n\n'
              f"제목: {item['title']}\n설명: {item['desc']}")
    msg = Anthropic().messages.create(model="claude-haiku-5-5", max_tokens=600,
                                      messages=[{"role": "user", "content": prompt}])
    text = "".join(b.text for b in msg.content if b.type == "text")
    return json.loads(text[text.index("{"):text.rindex("}") + 1])

def update(old, fetched, translator):
    seen = {a["id"] for a in old}
    new = sorted((i for i in fetched if i["id"] not in seen), key=lambda i: i["date"], reverse=True)
    added = []
    for item in new[:MAX_NEW]:
        desc = item.pop("desc")
        try:
            if item["lang"] == "ko":
                item["summary"] = desc[:100]
            else:
                out = translator({**item, "desc": desc})
                item["original"] = item["title"]
                item["title"], item["summary"] = out["title"], out["summary"]
        except Exception as e:  # 실패한 기사는 다음 실행 때 다시 시도
            print("번역 실패:", item["link"], e)
            continue
        added.append(item)
    ts = lambda a: datetime.fromisoformat(a["date"]).timestamp()
    return sorted(old + added, key=ts, reverse=True)[:KEEP]

def main():
    old = json.load(open("news.json", encoding="utf-8")) if os.path.exists("news.json") else []
    fetched, ok = [], 0
    for source, url, lang in FEEDS:
        try:
            got = list(parse(fetch(url), source, lang))
            print(source, len(got), "건")
            fetched += got
            ok += bool(got)
        except Exception as e:
            print("수집 실패:", source, e)
    if not ok:
        raise SystemExit("모든 출처 수집 실패")
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(update(old, fetched, translate), f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
