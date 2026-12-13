#!/usr/bin/env python3
"""ORBIT rolling four-month science archive. Stores public metadata and original links only."""
import json, re, hashlib, html, time, calendar, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

OUT = "news.json"
MAX_SEARCH_PER_FEED = 30
MAX_FIELD_PER_FEED = 12
MAX_DIRECT_PER_FEED = 8
MAX_ARCHIVE = 300

ALLOWED_SOURCES = {
    "KR": ("연합뉴스","뉴시스","뉴스1","한겨레","과학기술정보통신부","한국과학기술정보연구원","한국경제","매일경제","YTN","KBS","MBC","SBS","동아사이언스","전자신문","조선비즈","사이언스타임즈","서울경제","머니투데이","이데일리","디지털데일리","ZDNet Korea","IT조선","테크M","지디넷코리아","경향신문","중앙일보","조선일보","동아일보","한국일보","국민일보","서울신문","아시아경제","파이낸셜뉴스","헤럴드경제","블로터"),
    "US": ("NASA","Reuters","Associated Press","AP News","The New York Times","The Washington Post","Nature","Science","Scientific American","ScienceDaily","Space.com","Live Science","MIT News","Phys.org","New Scientist","The Guardian","BBC","CNN","NPR","National Geographic","NOAA","NSF","University","Stanford","Harvard","Caltech","Johns Hopkins","Princeton","Berkeley","The Conversation","IEEE Spectrum","Ars Technica","Wired","University","Institute","Science News","Physics World","ScienceAlert","EurekAlert!","SciTechDaily","Science X","Eos","The Scientist","Business Insider","TechCrunch"),
    "JP": ("NHK","朝日新聞","読売新聞","毎日新聞","日本経済新聞","共同通信","時事通信","Yahoo!ニュース","sorae","ITmedia","Impress Watch","CNET Japan","ナショナルジオグラフィック日本版","ナショナル ジオグラフィック","科学技術振興機構","JAXA"),
}

# Field-focused searches ensure that the archive is not dominated by AI/space headlines.
BROAD_QUERIES = [
    ("KR","한국","과학 OR 우주 OR 인공지능 OR 바이오 OR 반도체 OR 물리학 OR 화학 OR 기후 OR 생명과학 OR 연구","ko","KR","KR:ko","기초과학"),
    ("US","미국","science OR space OR physics OR chemistry OR biology OR earth science OR technology OR AI research OR biotechnology","en","US","US:en","기초과학"),
    ("JP","일본","科学 OR 宇宙 OR 物理学 OR 化学 OR 生命科学 OR 地球科学 OR 技術","ja","JP","JP:ja","기초과학"),
]
FIELD_QUERIES = [
    ("KR","한국","우주 OR 천문 OR 행성 OR 은하 OR 우주탐사","ko","KR","KR:ko","우주"),
    ("KR","한국","물리학 OR 양자 OR 입자 OR 핵융합 OR 물리 연구","ko","KR","KR:ko","물리학"),
    ("KR","한국","생명과학 OR 유전자 OR 세포 OR 바이오 OR 생명공학","ko","KR","KR:ko","생명과학"),
    ("KR","한국","지구과학 OR 기후 OR 해양 OR 지질 OR 대기 OR 지진","ko","KR","KR:ko","지구과학"),
    ("KR","한국","화학 OR 분자 OR 화학반응 OR 촉매 OR 신소재 OR 고분자","ko","KR","KR:ko","화학"),
    ("KR","한국","첨단기술 OR 인공지능 OR 반도체 OR 로봇 OR 양자컴퓨터","ko","KR","KR:ko","기술"),
    ("US","미국","space OR astronomy OR planets OR galaxies OR telescope OR exploration","en","US","US:en","우주"),
    ("US","미국","physics OR quantum OR particle OR fusion OR relativity","en","US","US:en","물리학"),
    ("US","미국","biology OR genetics OR cells OR biotechnology OR life science","en","US","US:en","생명과학"),
    ("US","미국","earth science OR climate OR ocean OR geology OR atmosphere OR earthquake","en","US","US:en","지구과학"),
    ("US","미국","chemistry OR molecules OR chemical reactions OR catalysts OR materials science","en","US","US:en","화학"),
    ("US","미국","technology OR artificial intelligence OR semiconductors OR robotics OR engineering","en","US","US:en","기술"),

]
DIRECT_FEEDS = [
    ("KR", "한국", "https://www.yna.co.kr/rss/news.xml", "연합뉴스", "기초과학"),
    ("KR", "한국", "https://www.khan.co.kr/rss/rssdata/science_news.xml", "경향신문", "기초과학"),
    ("KR", "한국", "https://www.hankyung.com/feed/it", "한국경제", "기술"),
    ("KR", "한국", "https://rss.etnews.com/Section901.xml", "전자신문", "기술"),
    ("KR", "한국", "https://www.msit.go.kr/user/rss/rss.do?bbsSeqNo=65", "과학기술정보통신부", "기초과학"),
    ("KR", "한국", "https://www.kisti.re.kr/rss/news.xml", "한국과학기술정보연구원", "기초과학"),
    ("JP", "일본", "https://news.yahoo.co.jp/rss/categories/science.xml", "Yahoo!ニュース", "기초과학"),
    ("US", "미국", "https://www.nasa.gov/news-release/feed/", "NASA", "우주"),
    ("US", "미국", "https://www.sciencedaily.com/rss/matter_energy/chemistry.xml", "ScienceDaily", "화학"),
    ("US", "미국", "https://www.sciencedaily.com/rss/matter_energy/physics.xml", "ScienceDaily", "물리학"),
    ("US", "미국", "https://www.sciencedaily.com/rss/health_medicine.xml", "ScienceDaily", "생명과학"),
    ("US", "미국", "https://www.sciencedaily.com/rss/plants_animals.xml", "ScienceDaily", "생명과학"),
    ("US", "미국", "https://www.sciencedaily.com/rss/earth_climate.xml", "ScienceDaily", "지구과학"),
    ("US", "미국", "https://www.sciencedaily.com/rss/space_time.xml", "ScienceDaily", "우주"),
    ("US", "미국", "https://www.sciencedaily.com/rss/computers_math.xml", "ScienceDaily", "기술"),
    ("US", "미국", "https://phys.org/rss-feed/chemistry-news/", "Phys.org", "화학"),
    ("US", "미국", "https://phys.org/rss-feed/physics-news/", "Phys.org", "물리학"),
    ("US", "미국", "https://phys.org/rss-feed/biology-news/", "Phys.org", "생명과학"),
    ("US", "미국", "https://phys.org/rss-feed/earth-news/", "Phys.org", "지구과학"),
    ("US", "미국", "https://phys.org/rss-feed/space-news/", "Phys.org", "우주"),
    ("US", "미국", "https://phys.org/rss-feed/technology-news/", "Phys.org", "기술"),
]

def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def parse_date(value):
    if not value:
        return datetime.now(timezone.utc)
    value = value.strip()
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except Exception:
        pass
    try:
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(value).astimezone(timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)

def get_text(node, names):
    for name in names:
        found = node.find(name)
        if found is not None and found.text:
            return found.text
    return ""

def guess_category(text, fallback="기초과학"):
    t = (text or "").lower()
    rules = [
        ("화학", ["chemistry","chemical","molecule","catalyst","polymer","molecular","분자","화학","촉매","고분자","화학반응","원소","합성"]),
        ("물리학", ["physics","quantum","particle","fusion","relativity","gravitational","물리","양자","입자","핵융합","중력파","시공간","광자"]),
        ("생명과학", ["biology","biotech","gene","genetic","cell","genome","protein","생명","바이오","유전자","세포","단백질","유전체","의학"]),
        ("지구과학", ["earth science","climate","ocean","geology","atmosphere","earthquake","volcano","기후","해양","지질","대기","지진","화산","빙하"]),
        ("우주", ["space","astronomy","planet","galaxy","cosmic","telescope","mars","moon","우주","행성","은하","천문","망원경","화성","달 탐사"]),
        ("기술", ["technology","artificial intelligence","robot","semiconductor","computer","software","ai ","인공지능","로봇","반도체","기술","컴퓨터","양자컴퓨터"]),
    ]
    for category, words in rules:
        if any(word in t for word in words):
            return category
    return fallback

def source_allowed(country, source):
    normalized = (source or "").casefold()
    return any(name.casefold() in normalized for name in ALLOWED_SOURCES.get(country, ()))

def article_id(title, url):
    # Keep the historical title-based ID so saved bookmarks remain valid.
    seed = re.sub(r"\s+", " ", title).strip().lower()
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:16]

def score_article(title, description):
    text = ((title or "") + " " + (description or "")).lower()
    terms = ["discovery","breakthrough","first ever","new species","new planet","nasa","quantum","fusion","clinical trial","new material","발견","최초","신종","신물질","양자","핵융합","우주망원경","반도체"]
    return min(10, sum(1 for term in terms if term in text))

def fetch_feed(country, country_name, query, hl, gl, ceid, category, start_date, end_date, max_items=MAX_SEARCH_PER_FEED):
    after_date = (start_date - timedelta(days=1)).date().isoformat()
    before_date = (end_date + timedelta(days=1)).date().isoformat()
    query_window = query + " after:" + after_date + " before:" + before_date
    params = urllib.parse.urlencode({"q": query_window, "hl": hl, "gl": gl, "ceid": ceid})
    url = "https://news.google.com/rss/search?" + params
    req = urllib.request.Request(url, headers={"User-Agent": "ORBITScienceNews/2.0"})
    with urllib.request.urlopen(req, timeout=15) as response:
        root = ET.fromstring(response.read())
    raw_items = root.findall(".//item")
    items = []
    for item in raw_items[:max_items]:
        title = clean(get_text(item, ["title"]))
        link = get_text(item, ["link"]).strip()
        desc = clean(get_text(item, ["description"]))
        source_node = item.find("source")
        source = clean(source_node.text if source_node is not None else "")
        if not title or not link or not source_allowed(country, source):
            continue
        published = parse_date(get_text(item, ["pubDate"])).isoformat()
        assigned = guess_category(title + " " + desc, category)
        items.append({
            "id": article_id(title, link), "title": title, "description": desc[:900],
            "summary": "", "analysis": "", "url": link, "source": source,
            "country": country, "country_name": country_name, "category": assigned,
            "published_at": published, "score": score_article(title, desc)
        })
    return items

def fetch_direct_feed(country, country_name, url, source_label, fallback_category):
    req = urllib.request.Request(url, headers={"User-Agent": "ORBITScienceNews/2.0"})
    with urllib.request.urlopen(req, timeout=10) as response:
        root = ET.fromstring(response.read())
    items = []
    for item in root.findall(".//item")[:MAX_DIRECT_PER_FEED]:
        original_title = clean(get_text(item, ["title"]))
        link = get_text(item, ["link"]).strip()
        desc = clean(get_text(item, ["description"]))
        published = parse_date(get_text(item, ["pubDate", "published", "updated"])).isoformat()
        publisher, title = "", original_title
        if source_label == "Yahoo!ニュース":
            match = re.match(r"^(.*?)[（(]([^（）()]+)[）)]$", original_title)
            if match:
                title, publisher = match.group(1).strip(), match.group(2).strip()
            if not publisher:
                continue
        if not title or not link:
            continue
        if source_label == "연합뉴스":
            science_terms = ["과학","우주","물리","화학","생명","바이오","연구","실험","기술","반도체","인공지능","기후","해양","지질","유전자","세포","원자","분자","로봇"]
            if not any(term in (title + " " + desc) for term in science_terms):
                continue
        category = guess_category(title + " " + desc, fallback_category)
        items.append({
            "id": article_id(title, link), "title": title, "description": desc[:900],
            "summary": "", "analysis": "", "url": link, "source": source_label,
            "publisher": publisher, "country": country, "country_name": country_name,
            "category": category, "published_at": published,
            "score": score_article(title, desc)
        })
    return items

def four_month_cutoff(now):
    month_index = now.year * 12 + now.month - 1 - 4
    year, month0 = divmod(month_index, 12)
    month = month0 + 1
    day = min(now.day, calendar.monthrange(year, month)[1])
    return now.replace(year=year, month=month, day=day)

def add_months(value, months):
    month_index = value.year * 12 + value.month - 1 + months
    year, month0 = divmod(month_index, 12)
    month = month0 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)

def four_month_windows(now):
    windows = []
    start = four_month_cutoff(now)
    for _ in range(4):
        end = min(add_months(start, 1), now)
        windows.append((start, end))
        start = end
    return windows

def main():
    now = datetime.now(timezone.utc)
    cutoff = four_month_cutoff(now)
    existing = []
    try:
        with open(OUT, encoding="utf-8") as f:
            existing = json.load(f)
        if not isinstance(existing, list):
            existing = []
    except (FileNotFoundError, json.JSONDecodeError):
        existing = []

    collected = []
    windows = four_month_windows(now)
    # Broad country feeds backfill each month; focused field searches enrich the current month.
    for args in BROAD_QUERIES:
        for start_date, end_date in windows:
            try:
                rows = fetch_feed(*args, start_date, end_date, MAX_SEARCH_PER_FEED)
                collected.extend(rows)
                print(f"[OK] {args[0]} / broad / {start_date.date()}–{end_date.date()}: {len(rows)}")
            except Exception as exc:
                print(f"[WARN] {args[0]} / broad / {start_date.date()} feed failed: {exc}")
            time.sleep(.7)

    for args in FIELD_QUERIES:
        try:
            rows = fetch_feed(*args, windows[-1][0], windows[-1][1], MAX_FIELD_PER_FEED)
            collected.extend(rows)
            print(f"[OK] {args[0]} / {args[6]} / recent field search: {len(rows)}")
        except Exception as exc:
            print(f"[WARN] {args[0]} / {args[6]} field search failed: {exc}")
        time.sleep(.7)

    for args in DIRECT_FEEDS:
        try:
            rows = fetch_direct_feed(*args)
            collected.extend(rows)
            print(f"[OK] {args[3]}: {len(rows)}")
        except Exception as exc:
            print(f"[WARN] {args[3]} feed failed: {exc}")
        time.sleep(.8)

    unique = {}
    for item in existing + collected:
        if not isinstance(item, dict) or not item.get("title") or not item.get("url"):
            continue
        country = item.get("country", "")
        source = item.get("source", "")
        if country in ALLOWED_SOURCES and not source_allowed(country, source):
            continue
        if country == "JP" and source == "Yahoo!ニュース" and not item.get("publisher"):
            continue
        published = parse_date(item.get("published_at", ""))
        if published < cutoff or published > now.replace(hour=23, minute=59, second=59):
            continue
        item["published_at"] = published.isoformat()
        fallback = item.get("category", "기초과학")
        if fallback == "과학":
            fallback = "기초과학"
        item["category"] = guess_category(item.get("title", "") + " " + item.get("description", ""), fallback)
        item["score"] = item.get("score", 0) or score_article(item.get("title", ""), item.get("description", ""))
        key = item.get("id") or article_id(item["title"], item["url"])
        if key not in unique or item.get("summary"):
            unique[key] = item

    # Keep a spread across all four rolling months. If fewer than 300 exist, keep every article.
    monthly = [[] for _ in windows]
    for item in unique.values():
        published = parse_date(item["published_at"])
        for index, (start_date, end_date) in enumerate(windows):
            if start_date <= published < end_date:
                monthly[index].append(item)
                break
    rows = []
    monthly_quota = MAX_ARCHIVE // 4
    for group in monthly:
        rows.extend(sorted(group, key=lambda x: x["published_at"], reverse=True)[:monthly_quota])
    selected_ids = {item["id"] for item in rows}
    if len(rows) < MAX_ARCHIVE:
        remaining = [item for item in unique.values() if item["id"] not in selected_ids]
        rows.extend(sorted(remaining, key=lambda x: x["published_at"], reverse=True)[:MAX_ARCHIVE-len(rows)])
    rows = sorted(rows, key=lambda x: x["published_at"], reverse=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    counts = [len(group) for group in monthly]
    print(f"[DONE] rolling archive: {len(rows)} articles (4 months, maximum {MAX_ARCHIVE}; month groups={counts})")

if __name__ == "__main__":
    main()
