"""Link check for the final kept set. YouTube: ask the API for each comment id and compare text. Play: id exists in the collected file + sample page loads.
Articles: re-fetch each page and confirm the quoted text is on it. Writes raw/link_check.json. Never prints the API key."""
import json, re, sys, os, requests, urllib.parse, html, random
from bs4 import BeautifulSoup
sys.stdout.reconfigure(encoding="utf-8")
env = dict(l.strip().split("=", 1) for l in open(".env", encoding="utf-8") if "=" in l and not l.startswith("#"))
KEY = env["YOUTUBE_API_KEY"]
k = json.load(open("raw/kept_strict.json", encoding="utf-8"))
def norm(t): return re.sub(r"\W+", " ", html.unescape(t).lower()).strip()
res = {}
# YouTube
yt = [r for r in k if r["source"] == "YouTube comment"]
for i in range(0, len(yt), 50):
    chunk = yt[i:i + 50]
    ids = [re.search(r"lc=([^&]+)", r["url"]).group(1) for r in chunk]
    j = requests.get("https://www.googleapis.com/youtube/v3/comments", params=dict(part="snippet", id=",".join(ids), textFormat="plainText", key=KEY), timeout=30).json()
    found = {c["id"]: c["snippet"]["textDisplay"] for c in j.get("items", [])}
    for r, cid in zip(chunk, ids):
        if cid not in found: res[r["id"]] = "missing (deleted or hidden)"
        else:
            a, b = norm(r["text"])[:60], norm(found[cid])
            res[r["id"]] = "ok" if a[:40] in b else "text differs"
# Play
play = {x["review_id"]: x for x in json.load(open("raw/play_splitwise.json", encoding="utf-8"))}
pl = [r for r in k if r["source"] == "Google Play Store"]
for r in pl:
    rid = re.search(r"reviewId=([\w-]+)", r["url"]).group(1)
    res[r["id"]] = "ok" if rid in play and norm(play[rid]["text"])[:40] == norm(r["text"])[:40] else "id/text mismatch"
samp = random.Random(3).sample(pl, 12); codes = []
for r in samp:
    try: codes.append(requests.get(r["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=30).status_code)
    except Exception as e: codes.append(str(e)[:30])
print("play sample page status", codes)
# Articles
ar = [r for r in k if r["source"] == "Article / blog"]; pages = {}
for r in ar:
    base = r["url"].split("#")[0]
    if base not in pages:
        try:
            h = requests.get(base, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            pages[base] = norm(BeautifulSoup(h.text, "html.parser").get_text(" ")) if h.status_code == 200 else None
        except Exception: pages[base] = None
    pg = pages[base]
    if pg is None: res[r["id"]] = "page did not load"
    else: res[r["id"]] = "ok" if norm(r["text"])[:50] in pg else "text not on page"
print("pages not loaded:", [b for b,v in pages.items() if v is None])
from collections import Counter
for s, grp in (("YouTube", yt), ("Play", pl), ("Articles", ar)):
    print(s, len(grp), dict(Counter(res[r["id"]] for r in grp)))
json.dump(res, open("raw/link_check.json", "w"), indent=0)
