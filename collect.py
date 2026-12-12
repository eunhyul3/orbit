#!/usr/bin/env python3
"""ORBIT public RSS collector. Collects headlines/metadata and links, not full copyrighted articles."""
import json, re, hashlib, html, os, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

OUT = "news.json"
MAX_PER_FEED = 25
QUERIES = [
    ("KR","한국","과학 OR 우주 OR 인공지능 OR 바이오 OR 반도체","ko","KR","KR:ko"),
    ("US","미국","science OR space OR NASA OR AI research OR biotechnology","en","US","US:en"),
    ("JP","일본","科学 OR 宇宙 OR AI OR 生命科学 OR 技術","ja","JP","JP:ja"),
    ("CN","중국","科学 OR 航天 OR 人工智能 OR 生物科技","zh-CN","CN","CN:zh-Hans"),
    ("GLOBAL","글로벌","scientific discovery OR astronomy OR climate science OR quantum physics","en","GB","GB:en"),
]
def clean(s):
    return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",s or ""))).strip()
def parse_date(value):
    if not value:return datetime.now(timezone.utc).isoformat()
    try:return parsedate_to_datetime(value).astimezone(timezone.utc).isoformat()
    except:return datetime.now(timezone.utc).isoformat()
def get_text(node, names):
    for name in names:
        found=node.find(name)
        if found is not None and found.text:return found.text
    return ""
def fetch_feed(country, country_name, query, hl, gl, ceid):
    params=urllib.parse.urlencode({"q":query,"hl":hl,"gl":gl,"ceid":ceid})
    url="https://news.google.com/rss/search?"+params
    req=urllib.request.Request(url,headers={"User-Agent":"ORBITScienceNews/1.0 (RSS reader)"})
    with urllib.request.urlopen(req,timeout=25) as response: raw=response.read()
    root=ET.fromstring(raw)
    items=[]
    for item in root.findall(".//item")[:MAX_PER_FEED]:
        title=clean(get_text(item,["title"]))
        link=get_text(item,["link"]).strip()
        desc=clean(get_text(item,["description"]))
        source_node=item.find("source")
        source=clean(source_node.text if source_node is not None else "")
        pub=parse_date(get_text(item,["pubDate"]))
        if not title or not link:continue
        key=hashlib.sha1((title+"|"+link).encode()).hexdigest()[:16]
        items.append({"id":key,"title":title,"description":desc[:900],"summary":"","analysis":"","url":link,"source":source or "Google News RSS","country":country,"country_name":country_name,"category":guess_category(title+" "+desc),"published_at":pub,"score":0})
    return items
def guess_category(text):
    t=text.lower()
    rules=[
      ("우주",["space","nasa","우주","행성","은하","천문","항공우주","달 탐사","화성"]),
      ("생명과학",["biology","biotech","gene","cell","생명","바이오","유전자","세포","의학","질병"]),
      ("지구과학",["climate","earth","ocean","지구","기후","해양","지질","대기","환경"]),
      ("물리학",["quantum","physics","particle","양자","물리","입자","핵융합"]),
      ("화학",["chemistry","molecule","chemical","화학","분자","신소재"]),
      ("기술",["technology","artificial intelligence","robot","semiconductor","ai","기술","인공지능","로봇","반도체"])
    ]
    for cat,words in rules:
        if any(w in t for w in words):return cat
    return "과학"
def main():
    all_items=[]
    for args in QUERIES:
        try:
            rows=fetch_feed(*args);all_items.extend(rows)
            print(f"[OK] {args[0]}: {len(rows)} articles")
        except Exception as exc: print(f"[WARN] {args[0]} feed failed: {exc}")
        time.sleep(.4)
    unique={}
    for item in all_items:
        if item["id"] not in unique:unique[item["id"]]=item
    rows=sorted(unique.values(),key=lambda x:x["published_at"],reverse=True)
    # Preserve a bounded rolling archive; the original publisher remains the source of truth.
    rows=rows[:300]
    with open(OUT,"w",encoding="utf-8") as f:json.dump(rows,f,ensure_ascii=False,indent=2)
    print(f"[DONE] wrote {len(rows)} articles to {OUT}")
if __name__=="__main__":main()
