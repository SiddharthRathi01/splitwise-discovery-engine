"""Tag every item in raw/final_verified.json with the Splitwise codebook -> raw/sw_tagged.pkl (and a record-id map). Deterministic; no LLM."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import sentiment  # noqa: E402
import sw_codes as C  # noqa: E402

MOJI = {"â\x80\x99": "’", "â\x80\x9c": "“", "â\x80\x9d": "”", "â\x80\x94": "—", "â\x80\x93": "–", "â\x9a ï¸\x8f ": "", "â\x9a ï¸\x8f": ""}


def fix_text(t):
    for k, v in MOJI.items():
        t = t.replace(k, v)
    return t


PLAT = {"Google Play Store": ("GP", "Google Play Store"), "YouTube comment": ("YT", "YouTube"), "Article / blog": ("AR", "Articles and blogs"), "Reddit": ("RD", "Reddit")}


def main():
    raw = json.loads((ROOT / "raw" / "final_verified.json").read_text(encoding="utf-8"))
    rows = []
    order = {"Google Play Store": 0, "YouTube comment": 1, "Article / blog": 2, "Reddit": 3}
    raw.sort(key=lambda x: (order[x["source"]], 1 if x.get("added") else 0, x["date"] or "", x["id"]))   # items added later get ids after the existing ones, so hand labels keep their ids
    cnt = {}
    for x in raw:
        pre, plat = PLAT[x["source"]]
        cnt[pre] = cnt.get(pre, 0) + 1
        rows.append({"record_id": f"{pre}-{cnt[pre]:04d}", "original_review_id": x["id"], "platform": plat, "source_url": x["url"], "review_date": x["date"] or "",
                     "rating": "" if x["rating"] is None else str(x["rating"]), "rating_f": float(x["rating"]) if x["rating"] is not None else float("nan"),
                     "review_title": "", "review_text": fix_text(x["text"]), "text": fix_text(x["text"]).strip(), "tier": x["tier"], "content_type": (x.get("meta") or {}).get("type", "")})
    b = pd.DataFrame(rows)
    sent = [sentiment.label("", t, r if r == r else None) for t, r in zip(b.text, b.rating_f)]
    lab = [s[0] for s in sent]
    meth = [s[1] for s in sent]
    # The word list over-reads polite feature requests as positive. Where the star rating clearly
    # disagrees with the word-list label, the rating decides (rule added after a hand-read sample).
    for i, (l, r) in enumerate(zip(lab, b.rating_f)):
        if r != r:
            continue
        if l == "Positive" and r <= 2:
            lab[i], meth[i] = "Mixed", "word list read positive, rating is 1-2 stars"
        elif l == "Positive" and r == 3:
            lab[i], meth[i] = "Mixed", "word list read positive, rating is 3 stars"
        elif l == "Neutral" and r <= 2:
            lab[i], meth[i] = "Negative", "word list neutral, rating is 1-2 stars"
    b["sentiment_label"] = lab
    b["sentiment_method"] = meth
    for c, r in C.ISSUE_RE.items():
        b["i_" + c] = b.text.map(lambda t: bool(r.search(t)))
    import sw_curated as CU
    b["rule_slow_payer"] = b["i_slow_payer"].copy()   # the phrase rule alone, for comparing against the hand-read labels
    b["i_slow_payer"] = b["i_slow_payer"] | b.record_id.isin({r for r, v in CU.BEHAVIOUR.items() if v[0] == CU.OPEN})   # hand-read statements count
    for c in C.ISSUE_RE:      # praise cannot sit in a Negative review
        if c.startswith("pos_"):
            b["i_" + c] = b["i_" + c] & (b.sentiment_label != "Negative")
    for t, (_, codes) in C.THEMES.items():
        b["th_" + t] = b[["i_" + c for c in codes]].any(axis=1)
    b["rule_T4"] = b[["i_reminder_request", "i_awkward_ask", "rule_slow_payer"]].any(axis=1)
    asks = b.text.map(lambda t: bool(C.REQUEST_RE.search(t))) | b.sentiment_label.isin(["Negative", "Mixed"])
    b["asks"] = asks
    for name, r in C.NEED_RE.items():
        b["nd_" + name] = b.text.map(lambda t: bool(r.search(t))) & asks
    for name, r in C.ALT_RE.items():
        b["alt_" + name] = b.text.map(lambda t: bool(r.search(t)))
    for name, r in C.GROUP_RE.items():
        b["grp_" + name] = b.text.map(lambda t: bool(r.search(t)))
    for name, r in C.SETTLE_RE.items():
        b["set_" + name] = b.text.map(lambda t: bool(r.search(t)))
    for name, r in C.EXPENSE_RE.items():
        b["exp_" + name] = b.text.map(lambda t: bool(r.search(t)))
    for name, r in C.SIZE_RE.items():
        b["size_" + name] = b.text.map(lambda t: bool(r.search(t)))
    b["open_rule"] = b.text.map(lambda t: bool(C.OPEN_RE.search(t)))
    b["fast_rule"] = b.text.map(lambda t: bool(C.FAST_RE.search(t)))
    b.to_pickle(ROOT / "raw" / "sw_tagged.pkl")
    print(len(b), b.sentiment_label.value_counts().to_dict())
    print({t: int(b["th_" + t].sum()) for t in C.THEMES})
    print({c: int(b["i_" + c].sum()) for c in C.ISSUE_RE})
    print({n: int(b["nd_" + n].sum()) for n in C.NEED_RE})
    print({n: int(b["alt_" + n].sum()) for n in C.ALT_RE})
    print({n: int(b["grp_" + n].sum()) for n in C.GROUP_RE})
    print({n: int(b["set_" + n].sum()) for n in C.SETTLE_RE}, int(b.open_rule.sum()), int(b.fast_rule.sum()))


if __name__ == "__main__":
    main()
