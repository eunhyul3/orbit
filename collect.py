import hashlib, html, json, os, re, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

# (출처, RSS 주소, 언어, 분류, 읽을 페이지 수)
SD = "https://www.sciencedaily.com/rss/"
FEEDS = [
    ("NASA", "https://www.nasa.gov/news-release/feed/", "en", "우주", 3),
    ("ESA", "https://www.esa.int/rssfeed/Our_Activities/Space_Science", "en", "우주", 1),
    ("과학기술정보통신부", "https://www.msit.go.kr/user/rss/rss.do?bbsSeqNo=94", "ko", "한국", 1),
    ("삼성전자 뉴스룸", "https://news.samsung.com/kr/feed", "ko", "기업", 3),
    ("NVIDIA", "https://blogs.nvidia.com/feed/", "en", "기업", 3),
    ("Google DeepMind", "https://deepmind.google/blog/rss.xml", "en", "기업", 1),
    ("OpenAI", "https://openai.com/news/rss.xml", "en", "기업", 1),
    ("sorae", "https://sorae.info/feed", "ja", "일본", 3),
    ("아사히신문 과학", "https://www.asahi.com/rss/asahi/science.rdf", "ja", "일본", 1),
    ("JST 사이언스포털", "https://scienceportal.jst.go.jp/feed/rss.xml", "ja", "일본", 1),
    ("CGTN(중국 관영)", "https://www.cgtn.com/subscribe/rss/section/tech-sci.xml", "en", "중국", 1),
    ("생명과학", SD + "plants_animals.xml", "en", "잡학", 1),
    ("지구과학", SD + "earth_climate.xml", "en", "잡학", 1),
    ("물리·화학", SD + "matter_energy.xml", "en", "잡학", 1),
    ("건강·의학", SD + "health_medicine.xml", "en", "잡학", 1),
]
MAX_NEW, BATCH, KEEP = 40, 8, 1500

def clean(text):
    return " ".join(re.sub(r"<[^>]+>", " ", html.unescape(text or "")).split())

def local(tag):
    return tag.split("}")[-1]

def parse(xml_bytes, source, lang, cat):
    # RSS 2.0, RDF(RSS 1.0), Atom 모두 읽기
    for it in ET.fromstring(xml_bytes.strip()).iter():
        if local(it.tag) not in ("item", "entry"):
            continue
        f = {}
        for c in it:
            f.setdefault(local(c.tag), (c.text or c.get("href") or "").strip())
        link, title = f.get("link", ""), clean(f.get("title"))
        if not title or not link.startswith("http"):
            continue
        raw = f.get("pubDate") or f.get("date") or f.get("published") or f.get("updated") or ""
        try:
            try:
                d = parsedate_to_datetime(raw)
            except (TypeError, ValueError):
                d = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            date = (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).isoformat()
        except ValueError:
            date = datetime.now(timezone.utc).isoformat()
        body = max(clean(f.get("encoded")), clean(f.get("description")), clean(f.get("summary")), key=len)
        yield {"id": hashlib.sha1(link.encode()).hexdigest(), "source": source, "lang": lang, "cat": cat,
               "title": title, "desc": body[:2000], "link": link, "date": date}

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 science-news-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def translate(items):
    from ai import ask
    src = [{"n": n, "title": i["title"], "text": i["desc"]} for n, i in enumerate(items)]
    prompt = ("과학 뉴스 목록을 한국어로 옮겨줘. 각 항목의 summary는 네 말로 4~5문장, 무슨 일인지와 의미를 쉽게 설명해. "
              "원문 text에 없는 사실은 절대 지어내지 말고, 내용이 적으면 짧게 써. 주장이나 계획을 성공으로 바꾸지 마. "
              'JSON 배열만 출력: [{"n":0,"title":"...","summary":"..."}]\n' + json.dumps(src, ensure_ascii=False))
    text = ask(prompt)
    return {o["n"]: o for o in json.loads(text[text.index("["):text.rindex("]") + 1])}

def pick(new):
    groups = {}
    for i in sorted(new, key=lambda i: i["date"], reverse=True):
        groups.setdefault(i["source"], []).append(i)
    out = []
    while groups and len(out) < MAX_NEW:
        for k in list(groups):
            out.append(groups[k].pop(0))
            if not groups[k]:
                del groups[k]
    return out[:MAX_NEW]

def update(old, fetched, translator):
    seen = {a["id"] for a in old}
    new = pick(list({i["id"]: i for i in fetched if i["id"] not in seen}.values()))
    added = []
    for i in new:
        if i["lang"] == "ko":
            i["summary"] = i.pop("desc")[:350]
            added.append(i)
    foreign = [i for i in new if i["lang"] != "ko"]
    for k in range(0, len(foreign), BATCH):
        chunk = foreign[k:k + BATCH]
        try:
            out = translator(chunk)
        except Exception as e:  # 실패한 묶음은 다음 실행 때 다시 시도
            print("번역 실패:", e)
            continue
        for n, i in enumerate(chunk):
            if n in out:
                i.pop("desc")
                i["original"], i["title"], i["summary"] = i["title"], out[n]["title"], out[n]["summary"]
                added.append(i)
    ts = lambda a: datetime.fromisoformat(a["date"]).timestamp()
    return sorted(old + added, key=ts, reverse=True)[:KEEP]

def main():
    old = json.load(open("news.json", encoding="utf-8")) if os.path.exists("news.json") else []
    fetched = []
    for source, url, lang, cat, pages in FEEDS:
        for p in range(1, pages + 1):
            try:
                got = list(parse(fetch(url if p == 1 else f"{url}?paged={p}"), source, lang, cat))
                print(source, p, len(got), "건")
                fetched += got
            except Exception as e:
                print("수집 실패:", source, p, e)
                break
    if not fetched:
        raise SystemExit("모든 출처 수집 실패")
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(update(old, fetched, translate), f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
