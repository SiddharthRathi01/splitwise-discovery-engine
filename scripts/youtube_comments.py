"""Step 2 of YouTube collection: pull public comments for the hand-picked relevant videos (official API, key from .env).
Commenter names are NOT stored. Output: raw/youtube.json, raw/youtube_picked_videos.json (gitignored)."""
import json, re, sys, time, urllib.parse, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
env = dict(l.strip().split("=", 1) for l in open(".env", encoding="utf-8") if "=" in l and not l.startswith("#"))
KEY = env["YOUTUBE_API_KEY"]; API = "https://www.googleapis.com/youtube/v3/"

def call(path, **p):
    p["key"] = KEY
    return json.load(urllib.request.urlopen(API + path + "?" + urllib.parse.urlencode(p), timeout=30))

DIRECT = ["dbsiKbPgwHU", "jhwRh2z_mr8", "yhgaR3pU-GE", "QINO9nckuOg", "ah7Njefo3mo", "SahNqCRkzHU", "dowzxjPO1r8",
          "yOi8euKT8UA", "pMZi4xlc8Xc", "YcRVbJds9os", "SaY1BTFDTa8", "-gQf9aOBAuE", "keb9rXjh8eA", "x6cp2diEzu8",
          "PTYTDcWEt8I", "V3Nkg8BHMgE"]
ADJACENT = ["fLo-U_y0XK4", "euQxoM9i4Hw", "JOqS0TE8_oU", "l3qMkFU0Rto", "99PcQ_biXLg", "5lMqWTFUxb8", "mXUfxZ76CCw",
            "M-OceMNJB0w", "wtr28TmKHvg", "GYYwTB-EqzA"]
cand = json.load(open("raw/youtube_candidates.json", encoding="utf-8"))
picked, out = {}, []
for group, ids in (("splitting shared expenses", DIRECT), ("money owed between friends (adjacent)", ADJACENT)):
    for vid in ids:
        v = cand[vid]; picked[vid] = {**v, "group": group}
        token, pages = None, 0
        while pages < 2:
            try:
                d = call("commentThreads", part="snippet,replies", videoId=vid, maxResults=100, order="relevance",
                         textFormat="plainText", **({"pageToken": token} if token else {}))
            except Exception as e:
                print("comments err", vid, str(e)[:70]); break
            for th in d.get("items", []):
                top = th["snippet"]["topLevelComment"]
                items = [(top["id"], top["snippet"], False)] + [(r["id"], r["snippet"], True) for r in th.get("replies", {}).get("comments", [])]
                for cid, sn, rep in items:
                    text = re.sub(r"\s+", " ", sn.get("textDisplay", "")).strip()
                    if text:
                        out.append(dict(source="YouTube comment", review_id=f"yt_{cid}", text=text, rating=None, date=sn["publishedAt"][:10],
                                        likes=sn.get("likeCount", 0), is_reply=rep, video_id=vid, video_title=v["title"], channel=v["channel"],
                                        video_group=group, url=f"https://www.youtube.com/watch?v={vid}&lc={cid}"))
            token = d.get("nextPageToken"); pages += 1
            if not token: break
            time.sleep(0.3)
        print(f"{vid} {group[:10]:10} comments so far {len(out)}", flush=True)
json.dump(out, open("raw/youtube.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(picked, open("raw/youtube_picked_videos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", len(out))
