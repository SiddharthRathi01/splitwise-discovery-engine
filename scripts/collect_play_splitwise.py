"""Collect public Splitwise reviews from the Google Play Store (India storefront, English).
Stratified by star rating so positive voices are not drowned out by complaints.
Reviewer names are NOT stored. Output: raw/play_splitwise.json (gitignored)."""
import json
import os
import time

from google_play_scraper import Sort, reviews

PLAY_ID = "com.Splitwise.SplitwiseMobile"
CAP_NEWEST = 3000       # per star rating, newest first
CAP_RELEVANT = 800      # per star rating, most relevant first (long, detailed reviews tend to rank here)
os.makedirs("raw", exist_ok=True)

out = {}
for sort, name, cap in ((Sort.NEWEST, "newest", CAP_NEWEST), (Sort.MOST_RELEVANT, "relevant", CAP_RELEVANT)):
    for star in (1, 2, 3, 4, 5):
        token, got = None, 0
        while got < cap:
            try:
                batch, token = reviews(PLAY_ID, lang="en", country="in", sort=sort,
                                       filter_score_with=star, count=200, continuation_token=token)
            except Exception as e:  # noqa: BLE001
                print("err", str(e)[:80], flush=True)
                time.sleep(5)
                break
            for r in batch:
                if r["content"]:
                    out.setdefault(r["reviewId"], r)
            got += len(batch)
            if not batch or token is None:
                break
            time.sleep(0.5)
        print(f"{name} star={star} scanned={got} unique_total={len(out)}", flush=True)

rows = []
for r in out.values():
    rows.append(dict(
        source="Google Play Store", review_id=r["reviewId"], text=r["content"], rating=r["score"],
        date=r["at"].strftime("%Y-%m-%d"),
        url=f"https://play.google.com/store/apps/details?id={PLAY_ID}&reviewId={r['reviewId']}",
        thumbs_up=r.get("thumbsUpCount"), app_version=r.get("reviewCreatedVersion"),
        developer_reply=r.get("replyContent"),
    ))
rows.sort(key=lambda x: x["date"], reverse=True)
json.dump(rows, open("raw/play_splitwise.json", "w", encoding="utf-8"), ensure_ascii=False)
print("saved", len(rows), flush=True)
