import json, os, urllib.parse, urllib.request

token, chat, site = (os.getenv(k) for k in ("TELEGRAM_TOKEN", "TELEGRAM_CHAT", "SITE_URL"))
if not (token and chat and site):
    raise SystemExit(0)  # 설정 전이면 홍보는 건너뜀
news = json.load(open("news.json", encoding="utf-8"))
first = not os.path.exists("posted.json")
done = set() if first else set(json.load(open("posted.json")))
new = [a for a in news if a["id"] not in done][:3]  # 한 번에 최대 3건
if first:
    done.update(a["id"] for a in news)
for a in reversed(new):
    text = f"🛰 {a['title']}\n\n{a['summary']}\n\n출처({a['source']}): {a.get('url', a.get('link', ''))}\n더 보기: {site}"
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=30)
        done.add(a["id"])
    except Exception as e:
        print("홍보 실패:", type(e).__name__)
json.dump(sorted(done), open("posted.json", "w"))
