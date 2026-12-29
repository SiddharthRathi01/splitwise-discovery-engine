"""Clean + first-pass filter. Normalises every raw source into one schema, removes duplicates/noise, and keeps only items that
could be about the group-expense journey (broad keyword recall). A manual read of every kept item follows (see scripts/review_*)."""
import json, re, sys, collections, hashlib
sys.stdout.reconfigure(encoding="utf-8")

def norm(t): return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t.lower())).strip()

rows = []
for r in json.load(open("raw/play_splitwise.json", encoding="utf-8")):
    rows.append(dict(id="gp_" + r["review_id"][:8] + hashlib.md5(r["review_id"].encode()).hexdigest()[:6], source="Google Play Store", text=r["text"].strip(), date=r["date"],
                     rating=r["rating"], url=r["url"], meta={"thumbs_up": r["thumbs_up"], "app_version": r["app_version"]}))
for r in json.load(open("raw/youtube.json", encoding="utf-8")):
    rows.append(dict(id=r["review_id"], source="YouTube comment", text=r["text"].strip(), date=r["date"], rating=None, url=r["url"],
                     meta={"video": r["video_title"], "channel": r["channel"], "group": r["video_group"], "likes": r["likes"], "is_reply": r["is_reply"]}))
for r in json.load(open("raw/articles.json", encoding="utf-8")):
    rows.append(dict(id=r["review_id"], source="Article / blog", text=r["text"].strip(), date=r["date"], rating=None, url=r["url"],
                     meta={"publisher": r["publisher"], "publisher_type": r["publisher_type"], "region": r["region"], "title": r["title"]}))
start = collections.Counter(r["source"] for r in rows)
print("raw", dict(start), sum(start.values()))

# 1. basic quality
def words(t): return len(re.findall(r"\w+", t))
keep, drop = [], collections.Counter()
seen = set()
for r in rows:
    t = r["text"]
    if words(t) < (5 if r["source"] == "YouTube comment" else 8): drop["too short"] += 1; continue
    if len(re.findall(r"[^\W\d_]", t)) < 0.6 * len(t.replace(" ", "")): drop["mostly symbols/emoji/numbers"] += 1; continue
    k = norm(t)
    if k in seen: drop["duplicate"] += 1; continue
    seen.add(k); keep.append(r)
print("after quality+dedupe", len(keep), dict(drop))

# 2. first-pass topic recall: must touch the group-expense journey
CORE = re.compile(r"\b(settle|settled|settling|settlement|settle ?up|owe|owes|owed|owing|debts?|dues?|pay(?:ing|s|ed)? (?:me )?back|paid back|repay\w*|reimburs\w*|"
                  r"balances?|who paid|paid for|split|splits|splitting|share[sd]?|sharing|group|groups|friends?|flat ?mates?|room ?mates?|roommates?|trip|trips|vacation|rent|bills?|expenses?|"
                  r"remind\w*|simplif\w*|cash|upi|paytm|gpay|phonepe|venmo|paypal|add(?:ing|ed)? (?:an? )?expense|record|tracking|track)\b", re.I)
HINDI = re.compile(r"[\u0900-\u097F]")
cand, off = [], collections.Counter()
for r in keep:
    t = r["text"]
    if r["source"] == "YouTube comment" and r["meta"]["group"].startswith("money owed"):
        if not re.search(r"\b(split|splitting|trip|flat ?mates?|room ?mates?|roommates?|rent|group|shared?|bills?|expenses?|friends? (?:and|&) i|we (?:all )?(?:went|paid))\b", t, re.I):
            off["adjacent loan comment without a shared-expense context"] += 1; continue
    if CORE.search(t) or HINDI.search(t):
        cand.append(r)
    else:
        off["no group-expense / settle words"] += 1
A = re.compile(r"\b(settle\w*|owe[sd]?|owing|debts?|dues?|pay(?:ing|s|ed)? (?:me |us |them |him |her )?back|paid back|repay\w*|reimburs\w*|balances?|who paid|paid by|remind\w*|simplif\w*|outstanding|pending)\b", re.I)
G = re.compile(r"\b(friends?|flat ?mates?|room ?mates?|roommates?|groups?|trips?|vacations?|famil(?:y|ies)|colleagues?|co-?workers?|couples?|partners?|wife|husband|hostel|office|everyone|others|people)\b", re.I)
E = re.compile(r"\b(expenses?|bills?|splits?|splitting|rent|add(?:ing|ed)?|track\w*|record\w*|shar(?:e|ed|es|ing)|money|amount|payments?|paid|pay)\b", re.I)
L = re.compile(r"\b(?:limit\w*|only|max\w*|daily|per day|restrict\w*|capped?)\b[^.]{0,50}\b(?:expenses?|entries|transactions?|bills?)\b|\b(?:expenses?|entries|transactions?)\b[^.]{0,50}\b(?:limit\w*|per day|daily|a day)\b", re.I)
for r in cand:
    t = r["text"]
    r["tier"] = "A" if (A.search(t) and (G.search(t) or E.search(t))) else ("B" if (G.search(t) and E.search(t)) else ("L" if L.search(t) else "C"))
cand = [r for r in cand if r["tier"] != "C"]
print("candidates for manual review", len(cand), dict(off))
print(dict(collections.Counter(r["source"] for r in cand)))
json.dump(cand, open("raw/prefiltered.json", "w", encoding="utf-8"), ensure_ascii=False)
