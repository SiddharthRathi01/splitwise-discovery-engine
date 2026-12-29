"""Endpoints that feed the website's charts and screens: trust/workflow data, sentiment breakdowns ("mood") and question search ("ask")."""
import re

from fastapi import APIRouter, Query

from ..responses import ApiError, bad_filter, envelope
from ..store import store
from .analysis import source_meta

router = APIRouter()

# ------------------------------------------------------------------------------------------------ trust / workflow
@router.get("/trust", tags=["evidence log"], summary="Workflow stages, collection funnel, validation, bias handling and golden-set status")
def trust():
    return envelope(store.get("trust"), source_meta())


# ------------------------------------------------------------------------------------------------ mood
MOOD_DIMENSIONS = ["source", "theme", "issue", "category", "settle_method", "return_class", "year"]
SENT_KEYS = ["Positive", "Neutral", "Negative", "Mixed", "Uncertain"]


def _labels(by):
    themes = store.get("themes")["themes"]
    if by == "theme":
        return {t["theme_id"]: t["name"] for t in themes}
    if by == "issue":
        return {x["subtheme_id"].split(".", 1)[1]: x["name"] for t in themes for x in t["subthemes"]}
    return {}


@router.get("/mood", tags=["dashboard"], summary="Sentiment mix per source, theme, issue, group type, settle method, settling-speed class or year")
def mood(by: str = Query("source", description=", ".join(MOOD_DIMENSIONS)), min_n: int = Query(1, ge=1),
         sort: str = Query("negative_share", description="negative_share | n | key")):
    if by not in MOOD_DIMENSIONS:
        raise bad_filter("by", by, MOOD_DIMENSIONS)
    if sort not in ("negative_share", "n", "key"):
        raise bad_filter("sort", sort, ["key", "n", "negative_share"])
    labels, rows, stars_sum, stars_n = _labels(by), {}, {}, {}
    for r in store.reviews():
        if by == "source":
            keys = [r["source"]]
        elif by == "theme":
            keys = r["themes"]
        elif by == "issue":
            keys = r["issues"]
        elif by == "category":
            keys = [c.strip() for c in (r["group_type"] or "").split(";") if c.strip()]
        elif by == "settle_method":
            keys = [c.strip() for c in (r["settle_method"] or "").split(";") if c.strip()]
        elif by == "year":
            keys = [str(r["review_date"])[:4]] if r.get("review_date") else []
        else:
            keys = [r["return_class"]]
        try:
            stars = float(r["rating"]) if r.get("rating") else None
        except (TypeError, ValueError):
            stars = None
        for k in keys:
            row = rows.setdefault(k, {s: 0 for s in SENT_KEYS})
            row[r["sentiment_label"]] += 1
            if stars is not None:
                stars_sum[k] = stars_sum.get(k, 0.0) + stars
                stars_n[k] = stars_n.get(k, 0) + 1
    out = []
    for k, c in rows.items():
        n = sum(c.values())
        if n < min_n:
            continue
        out.append({"key": k, "label": labels.get(k, k), "n": n, **{s.lower(): c[s] for s in SENT_KEYS},
                    "negative_share": round(100 * (c["Negative"] + c["Mixed"]) / n, 1), "positive_share": round(100 * c["Positive"] / n, 1),
                    "rated": stars_n.get(k, 0), "avg_rating": round(stars_sum[k] / stars_n[k], 2) if stars_n.get(k) else None})
    out.sort(key=(lambda x: x["key"]) if sort == "key" else (lambda x: -x[sort]))
    return envelope(out, {**source_meta(), "by": by, "total": len(out),
                          "note": "negative_share counts Negative and Mixed reviews. avg_rating is the mean star rating of the rated reviews in the row (articles and YouTube have none). A review with several themes or issues is counted in each."})


# ------------------------------------------------------------------------------------------------ ask (keyword search, no LLM)
STOP = set("a an the and or of to in on for with is are was were be been it its this that these those i we you they he she my our your their do does did can could should "
           "would will what which who whom how why when where about from by at as not no but if so than then there any some more most very into out up down over under again also "
           "just have has had having me us them his her "
           "people say says said tell think feel feels feeling happen happens happened thing things many much make makes get gets give mention mentioned "
           "usually often generally really splitwise app show users user people problem problems issue issues".split())

# Plain-language expansions so a question reaches reviews that use different words for the same idea (stems). A direct word hit counts more than an expansion hit.
CONCEPTS = {
    "like": ["good", "great", "best", "love", "excellent", "happy", "recommend"], "love": ["like", "great", "best", "excellent", "happy"], "best": ["good", "great", "excellent", "love"],
    "good": ["great", "best", "excellent", "happy"], "bad": ["poor", "worst", "terrible", "pathetic", "horrible"],
    "settle": ["settled", "settling", "payback", "repay", "paid", "pay", "clear"], "pay": ["paid", "payment", "settle", "transfer", "upi", "venmo", "paypal", "cash"],
    "payment": ["pay", "paid", "upi", "venmo", "paypal", "transfer", "cash", "settle"], "upi": ["gpay", "phonepe", "paytm", "payment", "bank", "transfer"],
    "owe": ["owed", "owes", "debt", "balance", "due", "pending"], "owed": ["owe", "owes", "balance", "due", "pending"], "balance": ["total", "amount", "owed", "owe", "debt", "calculation"],
    "remind": ["reminder", "notification", "notify", "nudge", "chase", "ask"], "reminder": ["remind", "notification", "notify", "nudge", "chase"], "chase": ["ask", "remind", "pester", "nag"],
    "awkward": ["embarrassing", "uncomfortable", "rude", "ask", "friendship"], "trip": ["travel", "holiday", "vacation", "group"], "roommate": ["flatmate", "roommates", "flatmates", "rent", "housemate"],
    "flatmate": ["roommate", "flatmates", "roommates", "rent", "housemate"], "currency": ["currencies", "convert", "conversion", "exchange", "foreign"], "split": ["share", "divide", "unequal", "percentage", "itemise", "equally"],
    "limit": ["cap", "daily", "free", "paywall", "pro", "subscription", "expenses"], "pro": ["subscription", "premium", "paid", "upgrade", "limit", "cap"], "subscription": ["pro", "premium", "price", "paid", "upgrade"],
    "price": ["expensive", "cost", "charge", "overpriced", "fee", "costly", "subscription"], "expensive": ["price", "cost", "charge", "overpriced", "costly", "subscription"],
    "bug": ["glitch", "crash", "error", "broken", "issue", "sync", "wrong"], "wrong": ["incorrect", "mismatch", "error", "bug", "balance"], "sync": ["syncing", "refresh", "update", "offline"],
    "add": ["request", "suggest", "option", "please", "wish", "introduce", "feature", "include"], "feature": ["option", "add", "request", "suggest", "should"],
    "easy": ["simple", "convenient", "smooth", "interface", "user"], "alternative": ["tricount", "splid", "spreadsheet", "excel", "whatsapp", "notes", "instead", "another"],
    "spreadsheet": ["excel", "sheets", "sheet", "notes", "manual"], "cash": ["handed", "in person", "offline", "pocket"], "friends": ["group", "trip", "roommates", "family"],
    "invite": ["join", "member", "email", "phone", "number", "account"], "delete": ["edit", "remove", "admin", "history", "changed"], "admin": ["control", "permission", "edit", "delete", "approve"],
}


def _tokens(text):
    return [w for w in re.findall(r"[a-z0-9']+", text.lower()) if (len(w) > 2 or w in ("ac", "tv")) and w not in STOP]


def _stem(w):
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def _excerpt(r, hit):
    text = re.sub(r"\s+", " ", ((r["review_title"] + ". ") if r["review_title"] else "") + r["review_text"]).strip()
    low = text.lower()
    found = [low.find(h) for h in hit if low.find(h) >= 0]
    pos = min(found) if found else 0
    a, b = max(0, pos - 120), min(len(text), pos + 220)
    a = text.rfind(" ", 0, a) + 1 if a > 0 else 0
    b = text.find(" ", b) if text.find(" ", b) > 0 else len(text)
    return ("… " if a > 0 else "") + text[a:b] + (" …" if b < len(text) else "")


def _search(q):
    """Keyword retrieval over the approved reviews. Returns (search_words, scored) where scored items are (n_hits, has_evidence, density, review, hit_words), best first."""
    toks = list(dict.fromkeys(_stem(t) for t in _tokens(q)))
    groups = {t: ([_stem(x) for x in CONCEPTS.get(t, [])] if t in CONCEPTS else [_stem(x) for x in CONCEPTS.get(t + "s", [])]) for t in toks}
    if not toks:
        raise ApiError(422, "no_searchable_words", "Ask with a few specific words, for example 'refund delay' or 'warranty'.", {"query": q})
    evid = store.evidence_by_review()
    scored = []
    for r in store.reviews():
        text = ((r["review_title"] or "") + " " + r["review_text"]).lower()
        words = {_stem(w) for w in re.findall(r"[a-z0-9']+", text)}
        hit = [t for t in toks if t in words]
        via = [t for t in toks if t not in hit and any(x in words for x in groups[t])]
        if hit or via:
            score = len(hit) + 0.5 * len(via)
            shown = hit + [next(x for x in groups[t] if x in words) for t in via]
            scored.append((score, r["record_id"] in evid, score / (1 + len(text) / 2000), r, shown))
    scored.sort(key=lambda x: (-x[0], not x[1], -x[2], x[3]["record_id"]))
    return toks, scored


def _select(scored, n):
    """Top n matches, spread across sources where matches are equally good."""
    top, per_source = [], {}
    for item in scored:
        src = item[3]["source"]
        if per_source.get(src, 0) < max(2, n // 2):
            top.append(item); per_source[src] = per_source.get(src, 0) + 1
        if len(top) == n:
            break
    for item in scored:
        if len(top) == n:
            break
        if item not in top:
            top.append(item)
    return top


SETTLING_DIMENSIONS = ["category", "settle_method", "source"]


@router.get("/settling", tags=["dashboard"], summary="Settling-speed split (Settles quickly / Stays open / Insufficient Evidence) per group type, payment method or source")
def settling(by: str = Query("category", description=", ".join(SETTLING_DIMENSIONS)), min_n: int = Query(1, ge=1)):
    if by not in SETTLING_DIMENSIONS:
        raise bad_filter("by", by, SETTLING_DIMENSIONS)
    classes = ["Settles quickly", "Stays open", "Insufficient Evidence"]
    rows = {}
    for r in store.reviews():
        if by == "source":
            keys = [r["source"]]
        else:
            keys = [c.strip() for c in (r[by if by == "settle_method" else "group_type"] or "").split(";") if c.strip()]
        for k in keys:
            row = rows.setdefault(k, {c: 0 for c in classes})
            if r["return_class"] in row:
                row[r["return_class"]] += 1
    out = []
    for k, c in rows.items():
        n = sum(c.values())
        if n < min_n:
            continue
        out.append({"key": k, "label": k, "n": n, "quick": c[classes[0]], "open": c[classes[1]], "insufficient": c[classes[2]],
                    "open_share": round(100 * c[classes[1]] / n, 1), "quick_share": round(100 * c[classes[0]] / n, 1)})
    out.sort(key=lambda x: -x["open_share"])
    return envelope(out, {**source_meta(), "by": by, "total": len(out),
                          "note": "Most labels are predictions from the star rating, tone and issues raised; only a small share is stated or signalled by the writer. A text with several group types counts once under each."})


@router.get("/ask", tags=["ask"], summary="Match a question to an analysed answer and return three matching real reviews (keyword search, not an LLM)")
def ask(q: str = Query(..., min_length=3, max_length=200)):
    toks, scored = _search(q)
    best, best_score = None, 0
    for qu in store.get("questions")["questions"]:
        words = {_stem(t) for t in _tokens(qu["question"] + " " + qu["summary"])}
        score = sum(1 for t in toks if t in words)
        if score > best_score:
            best, best_score = qu, score
    top = _select(scored, 3)
    comments = [{"record_id": r["record_id"], "source": r["source"], "source_url": r["source_url"], "review_date": r["review_date"], "rating": r["rating"],
                 "sentiment_label": r["sentiment_label"], "themes": r["themes"], "excerpt": _excerpt(r, hit), "matched_words": hit} for _, _, _, r, hit in top]
    mq = {k: best[k] for k in ("question_id", "question", "summary", "evidence_strength")} if best and best_score >= 2 else None
    return envelope({"query": q, "search_words": toks, "matched_question": mq, "comments": comments, "total_matching_reviews": len(scored), "mode": "keyword_search",
                     "note": "Matched by words, not by an AI model. The answer text is the analysed answer to the closest of the nine discovery questions; the comments are real reviews containing your words."},
                    source_meta())
