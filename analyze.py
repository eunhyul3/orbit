#!/usr/bin/env python3
"""Optional Gemini summaries. If no key is configured, the site still works with RSS descriptions."""
import json, os, urllib.request, urllib.error
MODEL=os.getenv("GEMINI_MODEL","gemini-2.0-flash")
KEY=os.getenv("GEMINI_API_KEY")
def ask(text):
    payload={"contents":[{"parts":[{"text":"다음 과학 뉴스의 제목과 공개 RSS 설명을 바탕으로 한국어 요약을 작성하세요. 원문에 없는 사실은 추가하지 마세요. 2~3문장, 과장 금지. 제목: "+text}]}],"generationConfig":{"temperature":0.2,"maxOutputTokens":180}}
    url=f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={KEY}"
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=35) as r:data=json.loads(r.read())
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()
def main():
    with open("news.json",encoding="utf-8") as f:rows=json.load(f)
    if not KEY:
        for a in rows:
            a["summary"]=a.get("description") or "원문 발행처에서 공개한 기사 정보를 확인하세요."
        print("[INFO] GEMINI_API_KEY missing; using RSS descriptions.")
    else:
        # Limit API use and avoid repeatedly summarizing unchanged records.
        for i,a in enumerate(rows):
            if i>=80:break
            if a.get("summary"):continue
            try:a["summary"]=ask(a["title"]+" | "+a.get("description","")[:1200])
            except Exception as e:
                print("[WARN] Gemini summary failed:",e)
                a["summary"]=a.get("description","")
    with open("news.json","w",encoding="utf-8") as f:json.dump(rows,f,ensure_ascii=False,indent=2)
    print("[DONE] summaries updated")
if __name__=="__main__":main()
