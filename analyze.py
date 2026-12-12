import json, os, urllib.request
from datetime import datetime, timezone

news = json.load(open("news.json", encoding="utf-8"))
old = json.load(open("analysis.json", encoding="utf-8")) if os.path.exists("analysis.json") else {}
code, token = os.getenv("GOATCOUNTER_CODE"), os.getenv("GOATCOUNTER_TOKEN")
top, basis = [], "latest"
if code and token:
    try:
        req = urllib.request.Request(f"https://{code}.goatcounter.com/api/v0/stats/hits?limit=100",
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
        hits = json.load(urllib.request.urlopen(req, timeout=30))["hits"]
        by_id = {a["id"]: a for a in news}
        for h in sorted(hits, key=lambda h: h["count"], reverse=True):
            a = by_id.get(h["path"].split("a/")[-1])
            if a:
                top.append(a)
        top = top[:5]
        basis = "views" if top else basis
    except Exception as e:
        print("조회수 읽기 실패:", e)
top = top or news[:5]
ids = [a["id"] for a in top]
if not ids or (ids == old.get("ids") and basis == old.get("basis")):
    raise SystemExit(0)  # 바뀐 게 없으면 AI 비용을 쓰지 않음
from anthropic import Anthropic
kind = "독자가 많이 본" if basis == "views" else "가장 최신인"
prompt = (f"다음은 {kind} 과학 뉴스야. 공통 흐름과 의미를 한국어 3~4문장으로 분석해. 주어진 내용에 없는 사실은 넣지 마.\n\n"
          + "\n".join(f"- {a['title']}: {a['summary']}" for a in top))
msg = Anthropic().messages.create(model="claude-haiku-5-5", max_tokens=800,
                                  messages=[{"role": "user", "content": prompt}])
text = "".join(b.text for b in msg.content if b.type == "text").strip()
json.dump({"basis": basis, "ids": ids, "text": text, "at": datetime.now(timezone.utc).isoformat()},
          open("analysis.json", "w", encoding="utf-8"), ensure_ascii=False)
