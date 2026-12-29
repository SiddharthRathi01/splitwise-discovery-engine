"""Step 1 of YouTube collection: find candidate Indian videos on splitting expenses / money owed between friends and flatmates.
Saves every candidate with title, channel, views and comment count to raw/youtube_candidates.json so we can pick the relevant ones by hand."""
import json, sys, time, urllib.parse, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
env = dict(l.strip().split("=", 1) for l in open(".env", encoding="utf-8") if "=" in l and not l.startswith("#"))
KEY = env["YOUTUBE_API_KEY"]
API = "https://www.googleapis.com/youtube/v3/"

def call(path, **p):
    p["key"] = KEY
    return json.load(urllib.request.urlopen(API + path + "?" + urllib.parse.urlencode(p), timeout=30))

QUERIES = [
    "splitwise", "splitwise tutorial hindi", "splitwise app review", "expense sharing app for friends trip",
    "group expenses app friends india", "how to split bills with roommates", "how to split expenses with friends",
    "friend not returning money what to do", "friends owe me money", "lent money to friend not returning india",
    "trip expenses sharing friends who pays", "flat expenses sharing bachelors hindi", "roommate rent split india",
    "tricount app", "settle up app expenses", "splitkaro app", "money and friendship borrowing lending",
    "gpay split bill with friends", "college trip expenses split hindi", "sharing rent and bills with flatmates bangalore",
]
c = {}
for q in QUERIES:
    try:
        d = call("search", part="snippet", q=q, type="video", regionCode="IN", maxResults=25)
    except Exception as e:
        print("err", q, str(e)[:80]); continue
    for it in d.get("items", []):
        c.setdefault(it["id"]["videoId"], {"title": it["snippet"]["title"], "channel": it["snippet"]["channelTitle"], "q": q})
    time.sleep(0.3)
ids = list(c)
for i in range(0, len(ids), 50):
    d = call("videos", part="statistics,snippet", id=",".join(ids[i:i+50]))
    for it in d.get("items", []):
        v = c[it["id"]]
        v["comments"] = int(it["statistics"].get("commentCount", 0)); v["views"] = int(it["statistics"].get("viewCount", 0))
        v["published"] = it["snippet"]["publishedAt"][:10]
json.dump(c, open("raw/youtube_candidates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("candidates", len(c))
rows = sorted(c.items(), key=lambda kv: kv[1].get("comments", 0), reverse=True)
for k, v in rows:
    if v.get("comments", 0) >= 15:
        print(f"{k}|{v.get('comments',0):>5}|{v['channel'][:18]:18}|{v['title'][:80]}")
