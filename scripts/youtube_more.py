"""Second YouTube round (28 Dec): find more public videos that are directly about Splitwise / splitting shared expenses (worldwide, not only India),
then pull their public comments. Names are not stored. Step 'discover' lists candidates; step 'pull' fetches comments for the picked ids.
Output: raw/youtube_more_candidates.json, raw/youtube_more.json (gitignored). Key comes from .env and is never printed."""
import json, sys, time, urllib.parse, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
env = dict(l.strip().split("=", 1) for l in open(".env", encoding="utf-8") if "=" in l and not l.startswith("#"))
KEY = env["YOUTUBE_API_KEY"]; API = "https://www.googleapis.com/youtube/v3/"

def call(path, **p):
    p["key"] = KEY
    return json.load(urllib.request.urlopen(API + path + "?" + urllib.parse.urlencode(p), timeout=30))

QUERIES = ["splitwise", "splitwise app review", "splitwise tutorial", "splitwise vs tricount", "splitwise pro worth it", "splitwise alternatives",
           "how to use splitwise", "splitwise settle up", "split expenses with roommates app", "best app to split bills with friends",
           "app to track who owes who friends", "tricount review", "settle up app trip expenses", "splitwise paywall limit expenses",
           "how to split rent and bills roommates", "splitting the bill with friends awkward", "group trip expenses split who pays",
           "splitwise hindi", "splitwise gpay upi", "splitwise for couples shared expenses", "split dinner bill fairly friends",
           "friends never pay me back group trip", "roommate not paying rent share bills"]

def discover():
    old = set(json.load(open("raw/youtube_candidates.json", encoding="utf-8")))
    c = {}
    for q in QUERIES:
        for region in (None, "IN"):
            try:
                p = dict(part="snippet", q=q, type="video", maxResults=25)
                if region: p["regionCode"] = region
                d = call("search", **p)
            except Exception as e:
                print("err", q, str(e)[:80]); continue
            for it in d.get("items", []):
                if it["id"]["videoId"] not in old:
                    c.setdefault(it["id"]["videoId"], {"title": it["snippet"]["title"], "channel": it["snippet"]["channelTitle"], "q": q})
            time.sleep(0.2)
    ids = list(c)
    for i in range(0, len(ids), 50):
        d = call("videos", part="statistics,snippet", id=",".join(ids[i:i + 50]))
        for it in d.get("items", []):
            v = c[it["id"]]; v["comments"] = int(it["statistics"].get("commentCount", 0)); v["views"] = int(it["statistics"].get("viewCount", 0)); v["published"] = it["snippet"]["publishedAt"][:10]
    json.dump(c, open("raw/youtube_more_candidates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("new candidates", len(c))
    for k, v in sorted(c.items(), key=lambda kv: -kv[1].get("comments", 0)):
        if v.get("comments", 0) >= 10:
            print(f"{k}|{v.get('comments', 0):>5}|{v['channel'][:16]:16}|{v['title'][:85]}")

def pull(ids):
    cand = json.load(open("raw/youtube_more_candidates.json", encoding="utf-8")); out = []
    for vid in ids:
        v = cand[vid]; token, pages = None, 0
        while pages < 3:
            try:
                d = call("commentThreads", part="snippet,replies", videoId=vid, maxResults=100, order="relevance", textFormat="plainText", **({"pageToken": token} if token else {}))
            except Exception as e:
                print("comments err", vid, str(e)[:70]); break
            for th in d.get("items", []):
                top = th["snippet"]["topLevelComment"]; sn = top["snippet"]
                out.append({"source": "YouTube comment", "review_id": "yt_" + top["id"], "text": sn["textDisplay"], "rating": None, "date": sn["publishedAt"][:10], "likes": sn.get("likeCount", 0),
                            "is_reply": False, "video_id": vid, "video_title": v["title"], "channel": v["channel"], "video_group": "splitting shared expenses (round 2)",
                            "url": f"https://www.youtube.com/watch?v={vid}&lc={top['id']}"})
                for rp in (th.get("replies") or {}).get("comments", []):
                    s2 = rp["snippet"]
                    out.append({"source": "YouTube comment", "review_id": "yt_" + rp["id"], "text": s2["textDisplay"], "rating": None, "date": s2["publishedAt"][:10], "likes": s2.get("likeCount", 0),
                                "is_reply": True, "video_id": vid, "video_title": v["title"], "channel": v["channel"], "video_group": "splitting shared expenses (round 2)",
                                "url": f"https://www.youtube.com/watch?v={vid}&lc={rp['id']}"})
            token = d.get("nextPageToken"); pages += 1
            if not token: break
            time.sleep(0.2)
    json.dump(out, open("raw/youtube_more.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("saved comments", len(out))

if __name__ == "__main__":
    discover() if sys.argv[1] == "discover" else pull(sys.argv[2].split(","))
