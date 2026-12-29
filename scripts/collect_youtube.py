"""Collect public YouTube comments on Indian videos about splitting expenses with friends, flatmates, trips and money.
Uses the official YouTube Data API v3 with a free API key from .env (public data only). Commenter names are NOT stored.
Output: raw/youtube.json, raw/youtube_videos.json (gitignored)."""
import json
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
import urllib.parse
import urllib.request

env = dict(l.strip().split("=", 1) for l in open(".env", encoding="utf-8") if "=" in l and not l.startswith("#"))
KEY = env["YOUTUBE_API_KEY"]
API = "https://www.googleapis.com/youtube/v3/"


def call(path, **params):
    params["key"] = KEY
    url = API + path + "?" + urllib.parse.urlencode(params)
    return json.load(urllib.request.urlopen(url, timeout=30))


QUERIES = [
    "splitwise app how to use India", "splitwise alternatives India", "split trip expenses with friends India",
    "flatmates rent and bills split India", "how to manage group trip expenses friends", "friends not paying back money India",
    "roommate money problems India", "shared expenses couples India money", "college friends trip budget who pays India",
    "split bill google pay phonepe group expense", "paisa friends trip hisaab kitab", "bachelor flat expenses sharing hindi",
]
REL = re.compile(r"(split|expense|hisaab|kharcha|flatmate|roommate|room ?mate|rent|bill|trip|friends?|paisa|money|splitwise|owe|settle|group)", re.I)

vids = {}
for q in QUERIES:
    try:
        d = call("search", part="snippet", q=q, type="video", regionCode="IN", relevanceLanguage="en", maxResults=15)
    except Exception as e:  # noqa: BLE001
        print("search err", q, str(e)[:80])
        continue
    for it in d.get("items", []):
        vid = it["id"]["videoId"]
        vids.setdefault(vid, {"title": it["snippet"]["title"], "channel": it["snippet"]["channelTitle"], "query": q})
    time.sleep(0.3)
print("candidate videos:", len(vids), flush=True)

ids = list(vids)
for i in range(0, len(ids), 50):
    d = call("videos", part="statistics,snippet", id=",".join(ids[i:i + 50]))
    for it in d.get("items", []):
        v = vids[it["id"]]
        v["comments"] = int(it["statistics"].get("commentCount", 0))
        v["views"] = int(it["statistics"].get("viewCount", 0))
        v["published"] = it["snippet"]["publishedAt"][:10]

pick = [(k, v) for k, v in vids.items() if v.get("comments", 0) >= 40 and REL.search(v["title"])]
pick.sort(key=lambda kv: kv[1]["comments"], reverse=True)
pick = pick[:30]
print("videos picked:", len(pick), flush=True)
for k, v in pick:
    print(f"  {k} | {v['comments']:>6} comments | {v['channel'][:24]:24} | {v['title'][:70]}", flush=True)

out = []
for vid, v in pick:
    token, pages = None, 0
    while pages < 2:
        try:
            d = call("commentThreads", part="snippet,replies", videoId=vid, maxResults=100, order="relevance",
                     textFormat="plainText", **({"pageToken": token} if token else {}))
        except Exception as e:  # noqa: BLE001
            print("comments err", vid, str(e)[:60])
            break
        for th in d.get("items", []):
            top = th["snippet"]["topLevelComment"]
            cands = [(top["id"], top["snippet"], False)]
            for rp in th.get("replies", {}).get("comments", []):
                cands.append((rp["id"], rp["snippet"], True))
            for cid, sn, is_reply in cands:
                text = re.sub(r"\s+", " ", sn.get("textDisplay", "")).strip()
                if not text:
                    continue
                out.append(dict(source="YouTube comment", review_id=f"yt_{cid}", text=text, rating=None,
                                date=sn["publishedAt"][:10], likes=sn.get("likeCount", 0), is_reply=is_reply,
                                video_id=vid, video_title=v["title"], channel=v["channel"],
                                url=f"https://www.youtube.com/watch?v={vid}&lc={cid}"))
        token = d.get("nextPageToken")
        pages += 1
        if not token:
            break
        time.sleep(0.3)

json.dump(out, open("raw/youtube.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump({k: v for k, v in pick}, open("raw/youtube_videos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved comments:", len(out), flush=True)
