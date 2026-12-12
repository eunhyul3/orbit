import json, os, time, urllib.request

MODEL = "gemini-3.5-flash-lite"  # 무료 등급 모델. 종료되면 이 이름만 바꾸면 됩니다.

def ask(prompt):
    time.sleep(7)  # 무료 사용량 제한을 넘지 않도록 천천히 요청
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as r:
        parts = json.load(r)["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts).strip()
