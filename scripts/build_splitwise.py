"""Build the precomputed Splitwise discovery analysis (analysis/*.json) and the master CSV from raw/sw_tagged.pkl.
Method: deterministic phrase rules plus hand-read curation (sw_curated.py); no LLM produced these results; every count is computed here."""
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import os
os.chdir(ROOT)
import sw_codes as C  # noqa: E402
import sw_curated as CU  # noqa: E402
import sw_text as TX  # noqa: E402
from sw_lib import Evidence, OUTDIR, norm, pct, py  # noqa: E402

GEN = datetime.now(timezone.utc).isoformat(timespec="seconds")
b = pd.read_pickle(ROOT / "raw" / "sw_tagged.pkl").sort_values("record_id").reset_index(drop=True)
N = len(b)
SRC = ["Google Play Store", "YouTube", "Articles and blogs", "Reddit"]
SENTS = ["Positive", "Negative", "Neutral", "Mixed", "Uncertain"]
FAST, OPEN, NONE = CU.FAST, CU.OPEN, "Insufficient Evidence"
RC = [FAST, OPEN, NONE]
TH = list(C.THEMES)
SRC_N = {p: int((b.platform == p).sum()) for p in SRC}
rd_b = b[b.platform == "Reddit"]
OUTDIR.mkdir(exist_ok=True)
PREC = json.loads((ROOT / "scripts" / "sw_precision.json").read_text(encoding="utf-8")) if (ROOT / "scripts" / "sw_precision.json").exists() else {}
SENT_FIX = json.loads((ROOT / "scripts" / "sw_sentiment_fix.json").read_text(encoding="utf-8")) if (ROOT / "scripts" / "sw_sentiment_fix.json").exists() else {}

# ---------------------------------------------------------------------------------------------------------- derived columns
for rid, lab in SENT_FIX.items():
    b.loc[b.record_id == rid, "sentiment_label"] = lab
GP = ["Trips and holidays", "Flatmates and shared homes", "Couples and partners", "Colleagues and office groups", "Family", "Friends (general)"]
SM = list(C.SETTLE_RE)
b["group_type"] = b.apply(lambda r: "; ".join(g for g in GP if r["grp_" + g]), axis=1)
b["settle_method"] = b.apply(lambda r: "; ".join(m for m in SM if r["set_" + m]), axis=1)
beh_rows = {rid: v for rid, v in CU.BEHAVIOUR.items()}
sys.path.insert(0, str(ROOT))
from backend import return_class as RCL  # noqa: E402  (same rules the live engine uses)
FRICTION = ["i_balance_wrong", "i_sync_issue", "i_settle_bug", "i_slow_payer", "i_awkward_ask", "i_reminder_request", "i_dispute_fairness", "i_upi_gap", "i_confirm_settle", "i_simplify_confusion", "i_settle_flow", "i_edit_control"]
PRAISE = [c for c in b.columns if c.startswith("i_pos_")]
b["friction"] = b[FRICTION].any(axis=1)
b["praise"] = b[PRAISE].any(axis=1)


def settle_row(r):
    """Hand-read statements (Stated, Signalled) win; everything else is a prediction (Inferred) from rating, sentiment and issue codes, or Insufficient."""
    if r.record_id in beh_rows:
        cl, ba, why = beh_rows[r.record_id][:3]
        return cl, ba, ("High" if ba == "Stated" else "Medium"), why
    rt = None if pd.isna(r.rating_f) else r.rating_f
    return RCL.infer(r.sentiment_label, rt, bool(r.friction), bool(r.praise))


_sr = [settle_row(r) for r in b.itertuples()]
b["return_class"], b["return_basis"], b["return_confidence"], b["return_reason"] = ([x[i] for x in _sr] for i in range(4))
b["read_flag"] = b.return_basis.isin(["Stated", "Signalled"])
b["return_subtype"] = ""
missing = [r for r in beh_rows if r not in set(b.record_id)]
assert not missing, missing
ROWS = {r["record_id"]: r for r in b.to_dict("records")}
EV = Evidence(ROWS)
SUB, TD_DEF = TX.SUB, TX.THEME_DEF
SETTLE_TOPIC = b[["i_settle_flow", "i_slow_payer", "i_reminder_request", "i_awkward_ask", "i_confirm_settle", "i_upi_gap"]].any(axis=1)
b["settle_topic"] = SETTLE_TOPIC


def jwrite(name, obj):
    (OUTDIR / name).write_text(json.dumps(py(obj), ensure_ascii=False, indent=1), encoding="utf-8")


def sent_block(df):
    return {s: {"n": int((df.sentiment_label == s).sum()), "pct": pct((df.sentiment_label == s).sum(), len(df))} for s in SENTS}


def src_block(df):
    return [{"source": p, "n": int((df.platform == p).sum()), "pct_of_source_reviews": pct((df.platform == p).sum(), SRC_N[p])} for p in SRC]


def rc_block(df):
    return {c: int((df.return_class == c).sum()) for c in RC}


def curq(rid, pat, support):
    """A hand-picked quote: the sentence matching pat (verbatim), or the opening of the review."""
    return EV.add(rid, pat, support, lo=0, hi=420) if pat else EV.add_span(rid, support, 300)


def mask_any(cols):
    return b[cols].any(axis=1)


leave_ids = {r for r, v in beh_rows.items() if v[0] == OPEN}
fast_ids = {r for r, v in beh_rows.items() if v[0] == FAST}
b["open_flag"] = b.record_id.isin(leave_ids)
b["fast_flag"] = b.record_id.isin(fast_ids)
ALT_APPS = list(C.ALT_RE)[0]
VET_APPS = set(TX.ALT_VET[ALT_APPS]["reported_use"] + TX.ALT_VET[ALT_APPS]["considering"])
b["leaving_signal"] = b.record_id.isin(VET_APPS)

# =============================================================================================================== THEMES
theme_masks = {t: b["th_" + t] for t in TH}
any_theme = pd.concat(theme_masks.values(), axis=1).any(axis=1)
n_multi = int((pd.concat(theme_masks.values(), axis=1).sum(axis=1) >= 2).sum())
maxn = max(int(m.sum()) for m in theme_masks.values())
tdata = []
for t in TH:
    s = b[theme_masks[t]]
    n = len(s)
    sub = []
    for c in C.THEMES[t][1]:
        cm = s["i_" + c]
        sub.append({"subtheme_id": f"{t}.{c}", "name": SUB[c], "n": int(cm.sum()), "pct_of_dataset": pct(cm.sum(), N), "pct_of_theme": pct(cm.sum(), n),
                    "negative_or_mixed_share": pct(s[cm].sentiment_label.isin(["Negative", "Mixed"]).sum(), max(1, cm.sum())),
                    "rule_precision_estimate": PREC.get(c), "evidence_ids": EV.auto(s, c, [f"theme:{t}", f"subtheme:{t}.{c}"], k=1, prefer=("Positive",) if c.startswith("pos_") else ("Negative", "Mixed"))})
    neg_share = s.sentiment_label.isin(["Negative", "Mixed"]).sum() / n
    breadth = sum(1 for p in SRC if (s.platform == p).sum() / SRC_N[p] >= 0.05) / len(SRC)
    link = float(s.settle_topic.mean())
    score = 0.40 * n / maxn + 0.30 * neg_share + 0.15 * breadth + 0.15 * link
    tdata.append({"theme_id": t, "name": TD_DEF[t][0], "definition": TD_DEF[t][1], "review_count": n, "pct_of_dataset": pct(n, N), "sentiment": sent_block(s), "by_source": src_block(s), "subthemes": sub,
                  "return_signals": {"return": int(s.fast_flag.sum()), "non_return": int(s.open_flag.sum()), "non_return_pct": pct(s.open_flag.sum(), n), "return_stated_or_signalled": int(s.fast_flag.sum()),
                                     "non_return_stated_or_signalled": int(s.open_flag.sum()), "non_return_stated_or_signalled_pct": pct(s.open_flag.sum(), n)},
                  "evidence_score": {"reach": round(n / maxn, 3), "negative_or_mixed_share": round(neg_share, 3), "source_breadth": breadth, "metric_link": round(link, 3), "score": round(score, 3),
                                     "formula": "0.40*reach(n/largest theme) + 0.30*share Negative/Mixed + 0.15*share of the 4 sources where the theme is in >=5% of reviews + 0.15*share of the theme's reviews that talk about settling, owing, asking or reminding (closeness to the metric)"},
                  "review_ids": list(s.record_id)})
tdata.sort(key=lambda x: -x["evidence_score"]["score"])
for i, x in enumerate(tdata, 1):
    x["evidence_rank"] = i
TD = {x["theme_id"]: x for x in tdata}
overlap = {a: {c: int((theme_masks[a] & theme_masks[c]).sum()) for c in TH} for a in TH}
settle_n = int(SETTLE_TOPIC.sum())
for t in TH:
    TD[t]["representative_evidence_ids"] = EV.auto(b[theme_masks[t]], max(C.THEMES[t][1], key=lambda c: int(b["i_" + c].sum())), [f"theme:{t}"], k=5, prefer=("Positive",) if t == "T5" else ("Negative", "Mixed"), lo=60, hi=260)


def sub_n(t, code):
    return next(x["n"] for x in TD[t]["subthemes"] if x["subtheme_id"] == f"{t}.{code}")


INTERP = {
    "T1": f"The largest cluster here is the free-tier cap and paywall ({sub_n('T1', 'caps_paywall')} reviews), which is about price and the business model more than about settling. The part that bears on the metric is getting every person and every expense into the app: {sub_n('T1', 'non_user_friction')} reviews say friends who will not or cannot install the app are left out, and {sub_n('T1', 'split_rules')} describe splits the app cannot express. An expense that is not recorded cannot be settled in the app.",
    "T2": f"People look at the balance to decide whether to pay. {sub_n('T2', 'balance_wrong')} reviews say totals look wrong, {sub_n('T2', 'sync_issue')} describe sync problems, bugs or vanishing entries, {sub_n('T2', 'edit_control')} ask for control over edits and a history, and {sub_n('T2', 'simplify_confusion')} mention confusing or simplified debts. A balance that is doubted gives people a reason to wait.",
    "T3": f"This is where the metric is decided: the balance meets a real payment. {sub_n('T3', 'settle_flow')} reviews talk about the settle-up flow, {sub_n('T3', 'upi_gap')} about how people pay (UPI, PayPal, Venmo, bank transfer), {sub_n('T3', 'settle_bug')} describe settlements that reverse, vanish or do not register, and {sub_n('T3', 'confirm_settle')} say the person paid cannot confirm it. Many of these are praise; the negative share is shown on each subtheme.",
    "T4": f"The shortest theme and the closest to the metric: {sub_n('T4', 'reminder_request')} reviews ask for reminders or notifications, {sub_n('T4', 'awkward_ask')} describe the awkwardness of asking for money, and {sub_n('T4', 'slow_payer')} describe people who pay late, forget or never pay. Most reviewers write about the app, so how often this happens cannot be read from here.",
    "T5": f"What people value is almost entirely about record-keeping and fairness: a clear record of who owes whom ({sub_n('T5', 'pos_clarity')} reviews), fewer arguments ({sub_n('T5', 'pos_fewer_arguments')}) and ease ({sub_n('T5', 'pos_easy')}). Only {sub_n('T5', 'pos_settle_easy')} reviews praise the settling step itself.",
}
for t in TH:
    TD[t]["interpretation"] = INTERP[t]
themes_out = {"schema_version": "1.0", "generated_at": GEN, "dataset_reviews": N, "max_themes": 5,
              "counting_method": (f"Each review is tested against every theme and counted once in each theme it touches (multi-label), so theme counts add up to more than {N:,}. {int(any_theme.sum())} reviews ({pct(any_theme.sum(), N)}%) touch at least one theme, "
                                  f"{n_multi} touch two or more, and {int((~any_theme).sum())} ({pct((~any_theme).sum(), N)}%) touch none (mostly short generic comments). Percentages use the {N:,}-review dataset as denominator. A theme is a topic, so it includes praise as well as problems; each subtheme shows how many of its reviews are Negative or Mixed."),
              "emergence": "Themes were derived from the nine questions in the brief and then checked against the data: phrase-frequency scans of positive, negative and mixed reviews, reading random hits for every code and re-coding where the hits were off-topic. 24 codes were grouped into five themes.",
              "theme_overlap_matrix": overlap, "unique_reviews_with_at_least_one_theme": int(any_theme.sum()), "reviews_with_no_theme": int((~any_theme).sum()),
              "top_three_by_evidence": [x["theme_id"] for x in tdata[:3]], "themes": tdata,
              "note": "Themes are topics, not only complaints. T5 (what already works) holds most of the praise; T1 is the biggest group of reviews but its largest part is about pricing, not settling."}

# =============================================================================================================== BEHAVIOUR (settling speed)
F_, O_ = b[b.read_flag & (b.return_class == FAST)], b[b.read_flag & (b.return_class == OPEN)]   # what the text actually says (hand-read)
read_n = len(F_) + len(O_)
classified = int(b.return_class.isin([FAST, OPEN]).sum())   # includes predictions
beh = {}
BASES = ["Stated", "Signalled", "Inferred"]
for cname in RC:
    s = b[b.return_class == cname]
    beh[cname] = {"class": cname, "n": len(s), "pct_of_dataset": pct(len(s), N), "by_basis": {k: int((s.return_basis == k).sum()) for k in BASES if (s.return_basis == k).any()},
                  "by_confidence": {k: int((s.return_confidence == k).sum()) for k in ("High", "Medium", "Low") if (s.return_confidence == k).any()},
                  "by_source": {p: int((s.platform == p).sum()) for p in SRC}, "sentiment": sent_block(s) if len(s) else {}, "reasons": dict(Counter(s.return_reason)),
                  "theme_prevalence": {t: {"n": int(s["th_" + t].sum()), "pct_of_class": pct(s["th_" + t].sum(), max(1, len(s)))} for t in TH}}
for cname in (FAST, OPEN):
    s = b[b.return_class == cname]
    beh[cname]["stated_records"] = [{"review_id": r.record_id, "original_review_id": r.original_review_id, "source": r.platform, "source_url": r.source_url, "review_date": r.review_date or None,
                                     "rating": r.rating or None, "sentiment_label": r.sentiment_label, "reason": r.return_reason, "evidence_id": curq(r.record_id, beh_rows[r.record_id][3], [f"behaviour:{cname}"]),
                                     "themes": [t for t in TH if getattr(r, "th_" + t)]} for r in s[s.return_basis == "Stated"].itertuples()]
    beh[cname]["signalled_reasons"] = {}
    for rs, g in s[s.return_basis == "Signalled"].groupby("return_reason"):
        beh[cname]["signalled_reasons"][rs] = {"n": len(g), "pct_of_dataset": pct(len(g), N), "evidence_ids": [curq(r, beh_rows[r][3], [f"behaviour:{cname}"]) for r in g.record_id][:3]}
    beh[cname]["representative_evidence_ids"] = [x["evidence_id"] for x in beh[cname]["stated_records"]][:6]
    beh[cname]["inferred_evidence_ids"] = []
beh[NONE]["review_ids_note"] = "Use /reviews?return_class=Insufficient Evidence to read them."
summary = {"read_n": read_n, "read_pct": pct(read_n, N), "read_open": len(O_), "read_fast": len(F_), "classified": classified, "classified_pct": pct(classified, N), "target_pct": 10, "target_met": pct(N - classified, N) < 10, "return": int((b.return_class == FAST).sum()), "return_pct": pct((b.return_class == FAST).sum(), N), "non_return": int((b.return_class == OPEN).sum()), "non_return_pct": pct((b.return_class == OPEN).sum(), N),
           "insufficient": N - classified, "insufficient_pct": pct(N - classified, N),
           "by_basis": {k: {"n": int(((b.return_basis == k) & b.return_class.isin([FAST, OPEN])).sum()), "pct_of_dataset": pct(((b.return_basis == k) & b.return_class.isin([FAST, OPEN])).sum(), N)} for k in BASES},
           "by_confidence_of_classified": {k: {"n": int(((b.return_confidence == k) & b.return_class.isin([FAST, OPEN])).sum()), "pct_of_classified": pct(((b.return_confidence == k) & b.return_class.isin([FAST, OPEN])).sum(), classified)} for k in ("High", "Medium", "Low")}}
ISS_COMPARE = [c for c in C.ISSUE_RE if not c.startswith("pos_")]


def prev(s, c):
    # slow_payer is also set by the hand-read labels, so the comparison with those labels uses the phrase rule alone (otherwise it would be true by construction)
    return pct(s["rule_slow_payer" if c == "slow_payer" else "i_" + c].sum(), len(s))


groups = {"all": b[b.read_flag], "return": F_, "non_return": O_, "return_stated_signalled": F_, "non_return_stated_signalled": O_}


def seg_split(masks, min_n):
    out = []
    for k, m in masks.items():
        g = b[m]
        if len(g) >= min_n:
            out.append({"segment": k, "n": len(g), "return_pct": pct((g.return_class == FAST).sum(), len(g)), "non_return_pct": pct((g.return_class == OPEN).sum(), len(g)),
                        "insufficient_pct": pct((g.return_class == NONE).sum(), len(g)), "return_pct_of_classified": pct((g.return_class == FAST).sum(), max(1, g.return_class.isin([FAST, OPEN]).sum()))})
    return sorted(out, key=lambda x: -x["n"])


compare = {"groups": {k: len(v) for k, v in groups.items()},
           "theme_prevalence_pct": {t: {k: pct(v["rule_T4" if t == "T4" else "th_" + t].sum(), max(1, len(v))) for k, v in groups.items()} for t in TH},
           "prevalence_pct": {c: {"label": SUB.get(c, c), **{k: prev(v, c) if len(v) else 0 for k, v in groups.items()}} for c in ISS_COMPARE},
           "return_share_by_segment": {"group_type": seg_split({g: b["grp_" + g] for g in GP}, 30), "source": seg_split({p: b.platform == p for p in SRC}, 1), "settle_method": seg_split({m: b["set_" + m] for m in SM}, 15)},
           "caution": "Only 139 items say anything about how fast a group settles. The other settling-speed labels are predictions from stars, tone and issues, so they show how the review reads, not how fast anyone paid. The comparison of issues between quick and open uses only the 139 read items."}
leave_gap = sorted(((c, prev(O_, c) - prev(F_, c)) for c in ISS_COMPARE), key=lambda x: -x[1])
stay_gap = sorted(((c, prev(F_, c) - prev(O_, c)) for c in ISS_COMPARE), key=lambda x: -x[1])
compare["top_leaving_drivers"] = [{"issue": SUB[c], "code": c, "non_return_pct": prev(O_, c), "return_pct": prev(F_, c), "gap_points": round(g, 1)} for c, g in leave_gap[:6]]
compare["top_staying_drivers"] = [{"issue": SUB[c], "code": c, "return_pct": prev(F_, c), "non_return_pct": prev(O_, c), "gap_points": round(g, 1)} for c, g in stay_gap[:6]]
st_open, st_fast = int(((b.return_class == OPEN) & (b.return_basis == "Stated")).sum()), int(((b.return_class == FAST) & (b.return_basis == "Stated")).sum())
sig_open = int(((b.return_class == OPEN) & (b.return_basis == "Signalled")).sum())
beh_patterns = [
    f"Only {read_n} of {N:,} items ({pct(read_n, N)}%) say anything about how quickly balances get settled: {len(O_)} describe balances that stay open or people who pay late, and {len(F_)} describe settling soon after the trip or each month. The other {classified - read_n:,} are predictions from stars, tone and issues, shown as Inferred; only {N - classified} are Insufficient Evidence.",
    f"{st_open + st_fast} of them describe the writer's own group ({st_open} open, {st_fast} settled soon); {sig_open + int(((b.return_class == FAST) & (b.return_basis == 'Signalled')).sum())} are general statements about how people behave ('people don't like asking', 'slow payers').",
    f"Nearly every reason given for a balance staying open is social, not technical: people dislike asking, forget, avoid the conversation or expect it to even out. Reviews of the app almost never explain a balance that stayed open; they explain the balances people could not trust or could not settle.",
    f"Stories of quick settling are rarer ({len(F_)}) and mostly say settling happens at the end of a trip or each month, once someone has worked out the amounts: 'a couple of etransfers to settle up' at the end of a week-long trip (GP-1682).",
    "Expenses that settle quietly leave no trace, so what is written about is mostly the exceptions. Primary research with people who settled and people who did not has to fill this gap."]
behaviour_out = {"schema_version": "2.0", "generated_at": GEN, "dataset_reviews": N, "summary": summary,
                 "definitions": {FAST: "The writer says their group settles soon after the trip or each month, or that the app keeps people from forgetting or delaying.",
                                 OPEN: "The writer says balances stay open, that people forget, avoid, delay or never pay, or that asking for money is awkward enough that it does not happen.",
                                 NONE: "No cue at all: no rating, neutral wording and no issue raised, so there is nothing to read or predict from."},
                 "basis_definitions": {"Stated": "The writer describes their own group or own behaviour (read and confirmed by hand).",
                                       "Signalled": "A general statement about how people or groups behave, not about the writer's own group (read and confirmed by hand).",
                                       "Inferred": "Not stated. A prediction from the star rating, the sentiment and which issues the text raises: low stars, anger and friction point to Stays open; high stars, praise and 'easy' point to Settles quickly. Medium or Low confidence, never High."},
                 "caution": compare["caution"],
                 "distribution": [{"class": c, "n": beh[c]["n"], "pct_of_dataset": beh[c]["pct_of_dataset"], "by_basis": beh[c]["by_basis"]} for c in RC], "classes": beh, "patterns": beh_patterns,
                 "stated_returners_dissatisfied": {"n": 0, "of": st_fast, "pct": 0.0}, "comparison": compare}
jwrite("behaviour.json", behaviour_out)
jwrite("themes.json", themes_out)

# =============================================================================================================== ALTERNATIVES
USE_RX = re.compile(r"\b(?:I|we|my|our|friends?)\b[^.]{0,50}\b(?:use[ds]?|using|pay|paid|paying|send|sent|sending|transfer\w*|switch\w*|moved?|went|prefer\w*|record\w*|settle[ds]?)\b", re.I)
ASK_RX = re.compile(r"\b(?:add|integrat\w+|should|wish|please|would be|need\w*|missing|lack\w*|no option|can.?t|cannot|why|hope|support|more)\b", re.I)


def tier_for(rid, text, rx):
    vet = TX.ALT_VET.get(next((k for k, v in C.ALT_RE.items() if v is rx), ""), None)
    if vet:
        for t, ids in vet.items():
            if rid in ids:
                return {"reported_use": "reported_use", "considering": "considering", "general": "general"}[t]
        return None
    m = rx.search(text)
    parts = [p for p in re.split(r"(?<=[.!?])\s+|\n+", text) if rx.search(p)]
    sent = parts[0] if parts else text
    return "reported_use" if USE_RX.search(sent) else ("considering" if ASK_RX.search(sent) else "general")


alt_groups, alt_all = [], {}
for gi, (g, rx_) in enumerate(C.ALT_RE.items(), 1):
    vet = TX.ALT_VET.get(g)
    if vet:
        ids = [r for t in ("reported_use", "considering", "general") for r in vet[t]]
        missing = [r for r in ids if r not in ROWS]
        assert not missing, (g, missing)
    else:
        ids = list(b.record_id[b["alt_" + g]])
    s = b[b.record_id.isin(ids)]
    tiers = Counter(tier_for(r, ROWS[r]["text"], rx_) or "general" for r in s.record_id)
    for r in s.record_id:
        alt_all.setdefault(r, tier_for(r, ROWS[r]["text"], rx_) or "general")
    why_counts = {k: int(s.text.str.contains(rx).sum()) for k, rx in C.ALT_WHY.items()}
    T_ = TX.ALT_TEXT[g]
    alt_groups.append({"alternative_id": f"A{gi}", "alternative_type": g, "relevant_mentions": len(s), "reviews": list(s.record_id),
                       "by_tier": {"reported_use": tiers.get("reported_use", 0), "considering": tiers.get("considering", 0), "general_or_hypothetical": tiers.get("general", 0)},
                       "by_source": {p: int((s.platform == p).sum()) for p in SRC}, "group_types": dict(Counter(x for x in s.group_type.str.split("; ").explode() if x).most_common(6)), "sentiment": sent_block(s),
                       "reason_cues_in_text_indicative": why_counts, "used_for": T_["used_for"], "why_customers_choose_it": T_["why"], "customer_reported_advantages": T_["advantages"], "customer_reported_disadvantages": T_["disadvantages"],
                       "evidence_ids": EV.auto(s, rx_.pattern, f"alternative:A{gi}", k=3, prefer=("Negative", "Mixed", "Positive"), lo=50, hi=240)})
wa = b[b.text.str.contains(r"whatsapp", case=False)]
alt_out = {"schema_version": "1.0", "generated_at": GEN, "dataset_reviews": N,
           "method": "Four kinds of alternatives were identified by phrase rules and then read. For other apps and for cash, every mention was read and tiered by hand; for payment apps and spreadsheets or chat the tier comes from the wording around the mention (reported use if the writer says they use or did it, considering if they ask for it, general otherwise) and was spot-checked.",
           "summary": {"vetted_mentions_total": len(alt_all), "reported_use": sum(1 for v in alt_all.values() if v == "reported_use"), "considering": sum(1 for v in alt_all.values() if v == "considering"),
                       "general_or_hypothetical": sum(1 for v in alt_all.values() if v == "general")},
           "alternatives": alt_groups,
           "whatsapp_and_community_groups": {"relevant_mentions": len(wa), "rule_matches_all_other_uses": len(wa),
                                             "finding": f"{len(wa)} reviews mention WhatsApp. Almost all ask for reminders, invitations or statements to be sent through it ('Would Love to see reminders being sent by WhatsApp, Facebook Messenger, Telegram', GP-0382), and none describes a group using WhatsApp to settle. Where people already talk about money, they do it in chat apps the app does not reach.",
                                             "reddit_posts_asking_for_recommendations": 0, "evidence_ids": EV.auto(wa, "whatsapp", ["alternative:chat"], k=3, prefer=("Neutral", "Positive", "Negative"), lo=40, hi=240)},
           "rule_based_mentions_unvetted": {k: int(b["alt_" + k].sum()) for k in C.ALT_RE},
           "limitations": "Reviews are about Splitwise, so they name alternatives mostly when leaving or when complaining; people who never used anything else say nothing. Reddit threads were copied by hand and are few (13 threads), so they add little on comparisons between apps."}
jwrite("alternatives.json", alt_out)

# =============================================================================================================== UNMET NEEDS
needs = []
for name, (nid, defin, opp) in TX.NEED_META.items():
    m = b["nd_" + name]
    s = b[m]
    needs.append({"unmet_need_id": nid, "name": name, "definition": defin, "n_reviews": len(s), "pct_of_dataset": pct(len(s), N), "by_source": {p: int((s.platform == p).sum()) for p in SRC},
                  "sentiment": sent_block(s), "group_types": dict(Counter(x for x in s.group_type.str.split("; ").explode() if x).most_common(5)),
                  "alternatives_mentioned_in_these_reviews_rule_based": {k: int(s["alt_" + k].sum()) for k in C.ALT_RE if int(s["alt_" + k].sum())},
                  "settling_relevance": {"stays_open_pct": pct(s.open_flag.sum(), len(s)), "stays_open_items": int(s.open_flag.sum()),
                                       "talks_about_settling_pct": pct(s.settle_topic.sum(), len(s)), "baseline_talks_about_settling_pct": pct(b.settle_topic.sum(), N)},
                  "rule_precision_estimate": PREC.get("need:" + nid), "linked_opportunity": opp, "review_ids": list(s.record_id),
                  "evidence_ids": EV.auto(s, name, [f"need:{nid}"], k=3, prefer=("Negative", "Mixed", "Neutral"))})
needs.sort(key=lambda x: -x["n_reviews"])
for i, x in enumerate(needs, 1):
    x["rank_by_frequency"] = i
NEEDS_BY_NAME = {x["name"]: x for x in needs}
unmet_out = {"schema_version": "1.0", "generated_at": GEN, "dataset_reviews": N, "unmet_needs": needs,
             "method": "Fourteen need types come from recurring requests and frustrations (phrase scans and reading). A review counts for a need only if it matches the need's phrases and asks for something or complains (request words, or a Negative or Mixed label). Counts are indicative; rule_precision_estimate is the share of randomly read matches that really expressed the need.",
             "illustrative_evidence_ids": [e for x in needs[:8] for e in x["evidence_ids"][:1]]}
jwrite("unmet_needs.json", unmet_out)

# =============================================================================================================== OPPORTUNITIES
from sw_text import OPP, PM  # noqa: E402
opps = []
for oid, name, problem, seg, benefit, impact, codes, theme_id, need_names in OPP:
    m = mask_any(["i_" + c for c in codes])
    for nn in need_names:
        m = m | b["nd_" + nn]
    m = m & b["asks"]  # a review counts only if it asks for something or complains (not plain praise)
    s = b[m]
    n = len(s)
    rated = s.rating_f.dropna()
    sev = (s.sentiment_label.isin(["Negative", "Mixed"])).sum() / n
    sources = sum(1 for p in SRC if (s.platform == p).sum() >= 5)
    mr = float(s.settle_topic.mean())
    freq = min(1.0, pct(n, N) / 15.0)
    evid = min(1.0, 0.6 * sources / 3 + 0.4 * min(1.0, n / 80.0))
    rel = min(1.0, 2 * mr)
    score = 0.25 * freq + 0.20 * sev + 0.20 * evid + 0.20 * rel + 0.15 * impact / 5.0
    ev_ids = []
    for c in codes:
        ev_ids += EV.auto(s, c, [f"opportunity:{oid}"], k=1)
    for nn in need_names:
        ev_ids += EV.auto(s, nn, [f"opportunity:{oid}"], k=1)
    ev_ids = list(dict.fromkeys(ev_ids))[:5]
    pm = PM[oid]
    opps.append({"opportunity_id": oid, "title": name, "customer_problem": problem, "supporting_segment": seg, "top_group_types_in_evidence": dict(Counter(x for x in s.group_type.str.split("; ").explode() if x).most_common(4)),
                 "evidence": {"reviews": n, "pct_of_dataset": pct(n, N), "by_source": {p: int((s.platform == p).sum()) for p in SRC}, "sentiment": sent_block(s), "negative_share_pct": pct((s.sentiment_label == "Negative").sum(), n),
                              "rating_1_2_share_of_rated_pct": pct((rated <= 2).sum(), len(rated)) if len(rated) else None, "stays_open_pct": pct(s.open_flag.sum(), n), "settles_quickly_pct": pct(s.fast_flag.sum(), n),
                              "talks_about_settling_pct": pct(s.settle_topic.sum(), n), "baseline_talks_about_settling_pct": pct(b.settle_topic.sum(), N),
                              "evidence_ids": ev_ids, "review_ids": list(s.record_id), "related_theme": theme_id, "related_unmet_needs": [NEEDS_BY_NAME[x]["unmet_need_id"] for x in need_names]},
                 "expected_customer_benefit": benefit, "influence_on_settling_hypothesis": pm["repeat_mechanism"], "suggested_improvement_hypothesis": " ".join(f"({i + 1}) {x['title']}: {x['what']}" for i, x in enumerate(pm["proposal"])),
                 "suggested_success_metric": pm["success"],
                 "prioritisation": {"frequency": round(freq, 3), "severity": round(sev, 3), "evidence_strength": round(evid, 3), "settling_relevance": round(rel, 3), "impact_judgement_1_to_5": impact, "score": round(score, 3),
                                    "formula": "0.25*frequency(share of dataset/15%, cap 1) + 0.20*severity(share Negative or Mixed) + 0.20*evidence(source breadth and volume) + 0.20*metric relevance(2 x share of its reviews that talk about settling, owing, asking or reminding, cap 1) + 0.15*impact(analyst judgement 1-5 on the 7-day settling metric, a hypothesis)"}})
opps.sort(key=lambda x: -x["prioritisation"]["score"])
for i, o in enumerate(opps, 1):
    o["priority_rank"] = i
    o["priority"] = "High" if i <= 3 else ("Medium" if i <= 6 else "Low")
    ev_ = o["evidence"]
    o["priority_rationale"] = (f"Affects {ev_['reviews']} items ({ev_['pct_of_dataset']}% of the dataset), {pct(ev_['sentiment']['Negative']['n'] + ev_['sentiment']['Mixed']['n'], ev_['reviews'])}% Negative or Mixed, present in "
                               f"{sum(1 for v in ev_['by_source'].values() if v >= 5)} of 4 sources; {o['prioritisation']['settling_relevance'] * 50:.0f}% of these items talk about settling, owing, asking or reminding.")
    pm, pr_ = PM[o["opportunity_id"]], o["prioritisation"]
    conf = "High" if pr_["evidence_strength"] >= 0.9 and ev_["reviews"] >= 100 else ("Medium" if pr_["evidence_strength"] >= 0.6 and ev_["reviews"] >= 40 else "Low")
    rec = "Validate first" if conf == "Low" else ("Start now" if o["priority_rank"] <= 3 else ("Quick win" if pm["effort"] == "S" else "Plan next"))
    o["pm_brief"] = {"problem": pm["problem"], "who_is_affected": pm["who"], "why_it_happens_hypotheses": pm["why_it_happens"], "proposal": pm["proposal"], "why_it_should_help_settling": pm["repeat_mechanism"],
                     "success_looks_like": pm["success"], "watch_outs": pm["watch_out"], "effort": pm["effort"], "effort_note": pm["effort_note"], "evidence_confidence": conf, "recommendation": rec,
                     "labels": "Customer evidence (counts, quotes) comes from the dataset. Root causes, proposals, the settling mechanism and effort are product-manager hypotheses and judgements, not findings. Proposals respect the brief: nothing is sent automatically to people who owe, nothing changes how payments or UPI work, no rewards."}
jwrite("opportunities.json", {"schema_version": "1.0", "generated_at": GEN, "dataset_reviews": N, "opportunities": opps,
                              "distinction": "'evidence' fields are computed from the dataset; fields ending in _hypothesis, the impact judgement and the success metrics are product hypotheses and recommendations, not findings."})
OPPD = {o["opportunity_id"]: o for o in opps}

# =============================================================================================================== SEGMENTS
OVERALL_ISS = {c: pct(b["i_" + c].sum(), N) for c in SUB}


def seg_entry(sid, name, s):
    n = len(s)
    th_prev = {t: {"n": int(s["th_" + t].sum()), "pct": pct(s["th_" + t].sum(), n)} for t in TH}
    top = sorted(((c, s["i_" + c].sum()) for c in SUB if c not in TX.POS), key=lambda x: -x[1])[:3]
    lifts = [(c, pct(s["i_" + c].sum(), n) / OVERALL_ISS[c], int(s["i_" + c].sum())) for c in SUB if OVERALL_ISS.get(c, 0) > 0 and s["i_" + c].sum() >= 5 and c not in TX.POS]
    lifts.sort(key=lambda x: -x[1])
    diff = (f"Over-indexes on '{SUB[lifts[0][0]]}' ({pct(lifts[0][2], n)}% of its reviews vs {OVERALL_ISS[lifts[0][0]]}% overall)" if lifts and lifts[0][1] >= 1.3 else "No topic differs strongly from the overall pattern at this sample size")
    return {"segment_id": sid, "name": name, "n": n, "pct_of_dataset": pct(n, N), "small_sample": n < 30, "sentiment_pct": {s_: pct((s.sentiment_label == s_).sum(), n) for s_ in SENTS[:4]},
            "theme_prevalence": th_prev, "dominant_themes": [t for t, _ in sorted(th_prev.items(), key=lambda kv: -kv[1]["n"])[:2]],
            "top_issues": [{"issue": SUB[c], "n": int(k), "pct": pct(k, n)} for c, k in top], "return_signals": rc_block(s), "important_difference": diff,
            "avg_rating_where_rated": round(float(s.rating_f.mean()), 2) if s.rating_f.notna().any() else None, "by_source": {p: int((s.platform == p).sum()) for p in SRC},
            "review_ids": list(s.record_id), "evidence_ids": EV.auto(s, lifts[0][0] if lifts and lifts[0][1] >= 1.3 else "settle_flow", [f"segment:{sid}"], k=2, prefer=("Negative", "Mixed", "Positive")) if n >= 5 else []}


def slug(x):
    return re.sub(r"[^A-Z0-9]+", "_", x.upper()).strip("_")


def heat(prefix, dim, names, min_n, label):
    segs = [seg_entry(f"{dim}_{slug(nm)}", nm, b[b[prefix + nm]]) for nm in names if b[prefix + nm].sum() >= min_n]
    return segs


SIZES, EXPS = list(C.SIZE_RE), list(C.EXPENSE_RE)
none_g = ~b[["grp_" + g for g in GP]].any(axis=1)
none_s = ~b[["set_" + m for m in SM]].any(axis=1)
segs_group = heat("grp_", "GRP", GP, 15, "group type") + [seg_entry("GRP_NOT_STATED", "(No group type recognised in the review)", b[none_g])]
segs_set = heat("set_", "SET", SM, 8, "settle") + [seg_entry("SET_NOT_STATED", "(No payment method named in the review)", b[none_s])]
segs_exp = heat("exp_", "EXP", EXPS, 15, "expense") + [seg_entry("EXP_NOT_STATED", "(No expense type recognised)", b[~b[["exp_" + e for e in EXPS]].any(axis=1)])]
segs_size = heat("size_", "SIZE", SIZES, 8, "size") + [seg_entry("SIZE_NOT_STATED", "(No group size stated)", b[~b[["size_" + e for e in SIZES]].any(axis=1)])]
segs_src = [seg_entry("SRC_" + slug(p), p, b[b.platform == p]) for p in SRC]
macro = {t: round(sum(pct(b[b.platform == p]["th_" + t].sum(), SRC_N[p]) for p in SRC) / len(SRC), 1) for t in TH}
pooled = {t: pct(b["th_" + t].sum(), N) for t in TH}


def vetted(spec, tag, key):
    out, allids = [], set()
    for gi, (name, items) in enumerate(spec.items(), 1):
        ids = [r for r in items if r in ROWS]
        assert len(ids) == len(items), (name, [r for r in items if r not in ROWS])
        s = b[b.record_id.isin(ids)]
        allids |= set(ids)
        out.append({"segment_id": f"{tag}{gi:02d}", "name": name, "n_vetted_examples": len(s), "small_sample": True, "sentiment": sent_block(s),
                    "theme_prevalence": {t: {"n": int(s["th_" + t].sum()), "pct": pct(s["th_" + t].sum(), len(s))} for t in TH}, "return_signals": rc_block(s),
                    "dominant_themes": [t for t, _ in sorted(((t, s["th_" + t].sum()) for t in TH), key=lambda x: -x[1])[:2]], "by_source": {p: int((s.platform == p).sum()) for p in SRC},
                    "review_ids": list(s.record_id), "evidence_ids": [e for e in (curq(r, items[r], f"{key}:{name}") for r in ids) if e]})
    return out, allids


roles_seg, roles_ids = vetted(CU.ROLES, "ROLE", "role")
talk_seg, talk_ids = vetted(CU.TALK, "TALK", "outside_talk")
why_seg, why_ids = vetted(CU.WHY, "WHY", "why_add")
segments_out = {"schema_version": "1.0", "generated_at": GEN, "dataset_reviews": N,
                "group_type": {"min_n_for_listing": 15, "coverage": f"{int((~none_g).sum())} of {N:,} reviews ({pct((~none_g).sum(), N)}%) name or clearly imply a group type; a review can name several", "segments": segs_group},
                "settle_method": {"min_n_for_listing": 8, "coverage": f"{int((~none_s).sum())} of {N:,} reviews ({pct((~none_s).sum(), N)}%) name how people pay or record a payment", "segments": segs_set},
                "expense_type": {"min_n_for_listing": 15, "coverage": f"{int(b[['exp_' + e for e in EXPS]].any(axis=1).sum())} of {N:,} reviews name a kind of expense", "segments": segs_exp},
                "group_size": {"min_n_for_listing": 8, "coverage": f"Group size is stated in only {int(b[['size_' + e for e in SIZES]].any(axis=1).sum())} reviews, and amounts almost never", "segments": segs_size},
                "source": {"segments": segs_src, "pooled_vs_equal_weight_theme_prevalence_pct": {"pooled": pooled, "equal_weight_across_sources": macro},
                           "note": f"Google Play is {pct(SRC_N['Google Play Store'], N)}% of the dataset, so pooled prevalence mostly reflects Google Play app reviews. Equal-weight prevalence shows what the pattern would be if each source counted the same."},
                "roles": {"coverage": f"Who pays first or last is described in only about {len(roles_ids)} reviews; these are vetted examples, not prevalence.", "segments": roles_seg},
                "outside_talk": {"coverage": f"What people say to each other, or leave unsaid, appears in only about {len(talk_ids)} reviews; these are vetted examples, not prevalence.", "segments": talk_seg},
                "why_add": {"coverage": f"Why people add expenses and what they expect next is stated in only about {len(why_ids)} reviews; these are vetted examples, not prevalence.", "segments": why_seg}}
jwrite("segments.json", segments_out)

# =============================================================================================================== FINDINGS
cmp_theme = compare["theme_prevalence_pct"]


def mk_finding(fid, title, tid, summary, impact, link, why, ev_ids):
    t = TD[tid]
    return {"finding_id": fid, "rank": int(fid[1:]), "title": title, "evidence_summary": summary,
            "supporting_volume": {"reviews": t["review_count"], "pct_of_dataset": t["pct_of_dataset"], "theme_id": tid, "by_source": t["by_source"], "sentiment": t["sentiment"], "subthemes": [{"name": x["name"], "n": x["n"]} for x in t["subthemes"]]},
            "customer_impact": impact, "connection_to_settling": link, "why_it_matters_to_the_metric": why, "evidence_ids": ev_ids, "review_ids": t["review_ids"]}


T2_, T3_, T4_ = TD["T2"], TD["T3"], TD["T4"]
S3 = {x["subtheme_id"].split(".")[1]: x for x in T3_["subthemes"]}
S4 = {x["subtheme_id"].split(".")[1]: x for x in T4_["subthemes"]}
S2 = {x["subtheme_id"].split(".")[1]: x for x in T2_["subthemes"]}
findings = [
    mk_finding("F1", "Getting paid back depends on someone asking, and people avoid asking", "T4",
               f"{T4_['review_count']} items ({T4_['pct_of_dataset']}%) are about what happens between 'added' and 'paid': {S4['reminder_request']['n']} ask for reminders, {S4['awkward_ask']['n']} describe the awkwardness of asking for money and {S4['slow_payer']['n']} describe people who pay late, forget or never pay. "
               f"Of the {read_n} items that say anything about how fast balances settle, {len(O_)} describe balances staying open and the reasons are social: people dislike asking, forget, avoid the conversation or expect it to even out.",
               "The person who paid first carries the cost twice: the money, and the job of asking for it. Some let small amounts go; some stop sharing costs.",
               "This is the part of the metric that depends on the people in the group, not on the app: the balance is visible, but nobody is made to act on it.",
               "A balance stays open until one person decides to bring it up. Anything that makes raising it easier for the person owed, without nudging the person who owes, goes to the heart of the problem.",
               [e for x in T4_["subthemes"] for e in x["evidence_ids"]] + EV.auto(O_, r"awkward|\basking\b|forget|forgot|pay(?:ing)? (?:me )?back|\blate\b", "finding:F1", k=3, prefer=("Negative", "Mixed", "Positive"), lo=50, hi=250)),
    mk_finding("F2", "Settling is where the balance meets real money, and the hand-off is clumsy", "T3",
               f"{T3_['review_count']} items ({T3_['pct_of_dataset']}%) talk about settling in practice: {S3['settle_flow']['n']} about the settle-up flow, {S3['upi_gap']['n']} about how people pay, {S3['settle_bug']['n']} describe settlements that reverse, vanish or do not register and {S3['confirm_settle']['n']} say the person paid cannot confirm the payment. "
               f"{pct(S3['settle_bug']['negative_or_mixed_share'], 100)}% of the settlement-error reviews are Negative or Mixed.",
               "People pay in another app and then record it by hand; if the record is wrong or one-sided, the balance reappears or stays open.",
               "The app records that a balance exists and, afterwards, that it was paid, but not whether the payment happened. The gap between the two is where some balances stay open.",
               "The brief does not allow changing how payments or UPI work, so the room is in making the step before and after payment clearer, not in the payment itself.",
               [e for x in T3_["subthemes"] for e in x["evidence_ids"]]),
    mk_finding("F3", "A balance people doubt is not a balance people pay", "T2",
               f"{T2_['review_count']} items ({T2_['pct_of_dataset']}%) are about whether the number can be trusted: {S2['balance_wrong']['n']} say totals look wrong, {S2['sync_issue']['n']} describe sync problems or vanishing entries, {S2['edit_control']['n']} want control over who can edit or delete and {S2['simplify_confusion']['n']} mention confusing or simplified debts.",
               "People re-calculate by hand, ask others to check, or stop using the group.",
               "A doubted balance gives people a reason to wait: nobody pays an amount they have not checked.",
               "Doubt about a balance is a reason for a balance to stay open that a reminder cannot fix.",
               [e for x in T2_["subthemes"] for e in x["evidence_ids"]]),
]
jwrite("findings.json", {"schema_version": "1.0", "generated_at": GEN, "dataset_reviews": N, "findings": findings,
                         "prioritisation_note": "Ordered by closeness to the metric, not by volume. T1 (adding and recording) is the largest theme by reviews but its biggest part is the free-tier cap, a pricing issue that does not explain why balances stay open."})

# =============================================================================================================== QUESTIONS
def ids_where(mask, pat, k, sup, prefer=("Positive", "Negative", "Mixed", "Neutral")):
    return EV.auto(b[mask], pat, sup, k=k, prefer=prefer, lo=40, hi=260)


T5_ = TD["T5"]
S5 = {x["subtheme_id"].split(".")[1]: x for x in T5_["subthemes"]}
fast_n, open_n = len(F_), len(O_)
alt_by = {a["alternative_id"]: a for a in alt_groups}
set_counts = {m: int(b["set_" + m].sum()) for m in SM}
grp_counts = {g: int(b["grp_" + g].sum()) for g in GP}
Q = {}
Q["Q1"] = {"question": "Why do people add shared expenses to an app, and what do they expect to happen next?",
           "summary": f"People add expenses to stop remembering and calculating: {S5['pos_clarity']['n']} items praise having a clear record of who owes whom, {S5['pos_fewer_arguments']['n']} praise fewer arguments and awkward moments, and {S5['pos_easy']['n']} say it is easy. What they expect next is that the app works out who pays whom and that the group can see it ('We always knew where we stood'). Few say they expect it to get them paid: only {S5['pos_settle_easy']['n']} praise the settling step itself, and {S3['upi_gap']['n']} talk about payment methods, mostly asking for more.",
           "evidence_strength": "strong", "gaps": ["Reviews of the app explain why people started using it, not why a particular expense was added.", "Expectations about what happens after adding are stated mostly as complaints when they are not met."]}
Q["Q1"]["evidence_ids"] = [e for seg in why_seg for e in seg["evidence_ids"][:2]][:10]
Q["Q2"] = {"question": "What happens between an expense being added and it being settled?",
           "summary": f"Reviews describe a short list of things: the app shows the balance, someone has to decide to pay (often after the trip or at month end), payment happens in another app or in cash, and someone records it. The step people complain about is the last one: {S3['settle_bug']['n']} describe settlements that reverse or do not register, {S3['confirm_settle']['n']} say the person paid cannot confirm, and {S4['reminder_request']['n']} ask for reminders. Between adding and settling, the stories are mostly about waiting: {open_n} describe people who forget, avoid, delay or never pay.",
           "evidence_strength": "moderate", "gaps": [f"Only {read_n} of {N:,} items ({pct(read_n, N)}%) say anything about how long settling took."]}
Q["Q2"]["evidence_ids"] = [curq(r, v[3], "question:Q2") for r, v in beh_rows.items() if v[0] == OPEN and v[1] == "Stated"][:6]
Q["Q3"] = {"question": "What makes some expenses settle within days and others stay open for months?",
           "summary": f"The reviews that speak to it point to people more than to the app. Balances stay open when the person owed does not want to ask (awkwardness, avoiding confrontation), when the person who owes forgets or delays, when amounts are small, when the group expects things to even out, and when the number is in doubt. Balances settle quickly when the group has an agreed moment (end of the trip, month end), when the amounts are clear and when payment is easy. Of {read_n} items that say anything, {open_n} describe open balances and {fast_n} quick settling; the quiet majority leave no trace.",
           "evidence_strength": "weak", "gaps": [f"{fast_n} items describe quick settling, too few to say what separates it from the rest.", "Expenses that settle quietly leave no trace, so this must be tested with people who settle quickly and people who do not."]}
Q["Q3"]["evidence_ids"] = [curq(r, v[3], "question:Q3") for r, v in beh_rows.items() if v[0] == FAST][:3] + [curq(r, v[3], "question:Q3") for r, v in beh_rows.items() if v[0] == OPEN and v[1] == "Signalled"][:4]
Q["Q4"] = {"question": "How do people settle in practice (in the app, directly through UPI, in cash), and what do they do afterwards?",
           "summary": f"People pay outside the app and record it: {set_counts['Recorded as paid in the app']} reviews mention recording or marking a payment, {set_counts['UPI and Indian payment apps']} mention UPI or Indian payment apps, {set_counts['PayPal, Venmo and international apps']} PayPal or Venmo, {set_counts['Cash']} cash and {set_counts['Bank transfer']} bank transfer. In India, one article says most expense apps do not move money: people 'pay via UPI in your payment app and simply mark those transfers as settled'. What they do afterwards is mark the balance settled, and the reviews that complain describe that step going wrong or being one-sided.",
           "settle_methods": [{"method": m, "mentions": c} for m, c in set_counts.items()], "evidence_strength": "moderate", "gaps": ["Reviews name payment methods mostly when asking for more, so counts show what is discussed, not what is used."]}
Q["Q4"]["evidence_ids"] = ids_where(b["set_UPI and Indian payment apps"] | b["set_Cash"] | b["set_Recorded as paid in the app"], "settle|upi|cash|paid", 8, "question:Q4")
Q["Q5"] = {"question": "Who in a group tends to pay first, who settles last, and how do people describe their own role?",
           "summary": f"Descriptions fall into five roles: people who pay first and collect later ({len(CU.ROLES['Pays first and collects later'])} examples read), people who take turns paying, people who chase or remind, people who forget or put off paying (describing themselves), and people who prefer that everyone pays for their own. The person who pays first also becomes the one who asks, and says so ('one person usually ends up paying for everything and chasing everyone else'). Almost no one describes themselves as the last to settle, and when they do it is about forgetting or expecting it to even out.",
           "evidence_strength": "weak", "gaps": ["Role descriptions are rare; they appear in a few dozen items, most on YouTube, Reddit and in articles.", "Few people describe their own slowness; most describe others'."]}
Q["Q5"]["evidence_ids"] = [e for seg in roles_seg for e in seg["evidence_ids"][:2]][:10]
Q["Q6"] = {"question": "What do people check, trust or doubt about the balances they see?",
           "summary": f"People check the total against a manual calculation ('when I calculate manually...'), check who paid, and doubt balances that change after an edit, show an amount to someone who never bought from them (simplified debts), or reverse after settling. {S2['balance_wrong']['n']} items say totals look wrong, {S2['sync_issue']['n']} describe sync problems or vanishing entries, {S2['edit_control']['n']} want edit control or history and {S2['simplify_confusion']['n']} are confused by simplified debts. What they trust is the record when everyone can see it and nobody can change it silently.",
           "evidence_strength": "strong", "gaps": ["What people check outside the app is rarely described."]}
Q["Q6"]["evidence_ids"] = [e for x in T2_["subthemes"] for e in x["evidence_ids"]][:10]
Q["Q7"] = {"question": "What do people say to each other, outside the app, about money owed?",
           "summary": f"Mostly they do not say it. People describe avoiding the conversation, not wanting 'to spoil relations', letting the bill go, or having the app say it for them. Where they do talk, guidance says to agree the rules before the trip and to raise late payments calmly in private. {len(wa)} reviews mention WhatsApp, almost all asking for reminders or statements to go through it. What is left unsaid is the amount owed after a few weeks. Reddit threads add what people do say: they post the split in the group chat, ask everyone to send their share before the bill is paid, remind once a month, or stop paying first until the other person pays.",
           "evidence_strength": "weak", "gaps": ["Conversation outside the app is mostly invisible in app reviews; YouTube comments, Reddit threads and articles hold most of what exists."]}
Q["Q7"]["evidence_ids"] = [e for seg in talk_seg for e in seg["evidence_ids"][:2]][:10]
gl = {g: grp_counts[g] for g in GP}
Q["Q8"] = {"question": "How do these patterns differ across group types, group size and amounts involved?",
           "summary": f"Group type is clear in {pct((~none_g).sum(), N)}% of items: trips and holidays ({gl['Trips and holidays']}), friends in general ({gl['Friends (general)']}), couples ({gl['Couples and partners']}), flatmates ({gl['Flatmates and shared homes']}), family ({gl['Family']}) and colleagues ({gl['Colleagues and office groups']}). Trips are about settling once at the end; flatmates and couples are about recurring bills and ongoing balances, where balances reappear and edits matter more. Group size is stated in {int(b[['size_' + e for e in SIZES]].any(axis=1).sum())} items and amounts almost never, so those comparisons cannot be made from this data.",
           "evidence_strength": "weak", "gaps": ["Group type is inferred from keywords; a review can name several.", "Group size and amounts are rarely stated."]}
Q["Q8"]["evidence_ids"] = [e for seg in segs_group[:3] for e in seg["evidence_ids"][:2]][:8]
Q["Q9"] = {"question": "What unmet needs emerge consistently across conversations?",
           "summary": "The most frequent unmet needs are " + ", ".join(f"{x['name'].split(' (')[0].lower()} ({x['n_reviews']})" for x in needs[:6]) + ". Two ask for what the brief rules out as a solution (automatic reminders, changes to payments), which tells us the need is real but the answer has to be different. The rest are about recording and trusting the balance.",
           "unmet_needs": [{"unmet_need_id": x["unmet_need_id"], "name": x["name"], "n_reviews": x["n_reviews"], "pct_of_dataset": x["pct_of_dataset"], "linked_opportunity": x["linked_opportunity"]} for x in needs],
           "evidence_strength": "strong", "gaps": ["Counts are indicative: need flags are rule-based (see unmet_needs.json for measured precision)."]}
Q["Q9"]["evidence_ids"] = unmet_out["illustrative_evidence_ids"][:8]
for k, v in Q.items():
    v["question_id"] = k
jwrite("questions.json", {"schema_version": "1.0", "generated_at": GEN, "dataset_reviews": N, "questions": [Q[k] for k in sorted(Q)]})

# =============================================================================================================== OVERVIEW / LIMITATIONS / REVIEWS / EVIDENCE
rated = b.rating_f.dropna()
years = b.review_date.str[:4]
overview = {"schema_version": "1.0", "generated_at": GEN, "product": "Splitwise", "business_metric": "Percentage of shared expenses fully settled within 7 days of being added",
            "dataset": {"reviews_analysed": N, "master_file": "output/splitwise_discovery_master.csv", "date_range": {"earliest": b.review_date.replace("", pd.NA).dropna().min(), "latest": b.review_date.max()},
                        "by_source": [{"source": p, "n": SRC_N[p], "pct": pct(SRC_N[p], N)} for p in SRC], "sentiment": sent_block(b),
                        "rating": {"rated_reviews": len(rated), "mean": round(float(rated.mean()), 2), "pct_1_2_star": pct((rated <= 2).sum(), len(rated)), "distribution": {str(k): int(v) for k, v in rated.round().astype(int).value_counts().sort_index().items()}},
                        "group_type_stated": int((~none_g).sum()), "settle_method_stated": int((~none_s).sum())},
            "headline_metrics": {"themes": [{"theme_id": x["theme_id"], "name": x["name"], "review_count": x["review_count"], "pct_of_dataset": x["pct_of_dataset"]} for x in tdata],
                                 "return_behaviour": behaviour_out["distribution"], "top_findings": [{"finding_id": f["finding_id"], "title": f["title"], "reviews": f["supporting_volume"]["reviews"]} for f in findings],
                                 "top_opportunities": [{"opportunity_id": o["opportunity_id"], "title": o["title"], "priority": o["priority"], "score": o["prioritisation"]["score"]} for o in opps[:5]],
                                 "reviews_with_at_least_one_theme": int(any_theme.sum())},
            "method": {"summary": "Phrase-rule coding of every item (24 problem and praise codes, 14 unmet needs, alternatives, group types and payment methods), with settling-speed statements, roles and quotes read and labelled by hand by the analyst (Claude); every count and score is computed in code. No language model produced these numbers. The same engine runs live on an uploaded file, where a language model reads each comment.",
                       "validation": "Rule precision was spot-checked on randomly read matches per code, and sentiment labels were compared with a hand-read random sample. The engine's live output was compared with a hand-labelled golden set (see the AI Evidence Log and the Golden data set page)."},
            "files": ["overview.json", "themes.json", "findings.json", "questions.json", "behaviour.json", "alternatives.json", "segments.json", "unmet_needs.json", "opportunities.json", "evidence.json", "limitations.json", "reviews.json", "trust.json", "manifest.json"]}
jwrite("overview.json", overview)
yr = Counter(years[years != ""])
limitations = {"schema_version": "1.0", "generated_at": GEN, "dataset_reviews": N,
               "dataset_characteristics": {
                   "negative_representation": {"negative_pct": pct((b.sentiment_label == "Negative").sum(), N), "positive_pct": pct((b.sentiment_label == "Positive").sum(), N), "complaint_platform_reviews": 0, "complaint_platform_pct": 0.0,
                                               "note": "Play Store reviews skew to extremes, and people who never had a problem settling leave no review. Expenses that settle quietly leave no trace."},
                   "google_play_dominance": {"n": SRC_N["Google Play Store"], "pct": pct(SRC_N["Google Play Store"], N), "note": "Pooled percentages mostly describe Google Play app reviews, which are short (median 37 words) and about the app, not about what happened in the group."},
                   "missing_group_and_method": {"method_missing_pct": pct(none_s.sum(), N), "group_missing_pct": pct(none_g.sum(), N), "note": "Group type and payment method are keyword tags from the review text, not profile fields; group size and amounts are almost never stated."},
                   "settling_evidence": {"return": fast_n, "non_return": open_n, "classified_pct": pct(classified, N), "stated_pct": pct(st_open + st_fast, N), "signalled_pct": pct(read_n - st_open - st_fast, N), "inferred_pct": pct(classified - read_n, N),
                                       "insufficient_pct": pct(N - classified, N), "note": f"Only {read_n} items say anything about how quickly balances settle. The rest are predictions from stars, tone and issues. They are descriptions, not rates, and say nothing about the quiet majority."},
                   "reddit_text": {"posts": int((rd_b.content_type == "post").sum()), "comments": int((rd_b.content_type == "comment").sum()), "threads": int(rd_b.source_url.nunique()), "median_words": int(rd_b.text.str.split().str.len().median()) if len(rd_b) else 0, "note": "13 threads, 9 from Indian communities and 4 from travel and general advice forums, picked by search for money owed between people, which favours stories of not being paid. A piece links to its thread, not to the single comment."},
                   "source_coverage": {"apple_app_store_excluded": 0, "reason": "not collected", "older_complaint_site_entries_excluded": 0, "trustpilot": "not collected", "youtube": "156 comments kept after reading everything collected", "reddit": "179 pieces kept from 278 copied by hand from 13 threads", "note": "Collected: Google Play (India), YouTube comments on expense-splitting and money videos, and articles on splitting costs with friends. Reddit threads were copied by hand (13 threads, 278 pieces read, 179 kept). Not collected: Apple App Store, social media."},
                   "time_skew": {"reviews_in_2026_pct": pct(years.str.startswith("2026").sum(), N), "reviews_since_2023_pct": pct(years.map(lambda y: y >= "2023" if y else False).sum(), N), "note": "Reviews run from 2012 to 2026 and the most recent years are the largest, when the free-tier cap and paywall drove many reviews."},
                   "no_star_ratings": {"reviews_without_rating": int(b.rating_f.isna().sum()), "pct": pct(b.rating_f.isna().sum(), N)}},
               "method_limitations": {"coding": "Issue, need, alternative, group-type and payment-method flags are phrase rules, not a trained classifier; they can miss paraphrases and mis-fire on similar words. Measured precision is given per code in the AI Evidence Log.",
                                      "sentiment": "Sentiment labels come from a word-list draft plus the star rating where the text is neutral; a random sample was re-read by the analyst (see the AI Evidence Log).",
                                      "multi_label_counting": "Theme counts overlap by design; do not add them.",
                                      "small_groups": f"Only {read_n} items say anything about settling speed, and role, conversation and motive statements are a few dozen each. These are too small for statistical claims.",
                                      "no_llm": "These results were not produced by a language model. The language-model backend (backend/) analyses uploaded files and answers questions.",
                                      "not_validated": "Settling-speed, role and quote labels were read by one analyst; a second reader has not checked them."},
               "interpretation_guidance": ["Theme counts show what people talk about in reviews, not how many Splitwise users have a problem.", "Treat settling-speed labels as descriptions of what people wrote, not as rates.", "Prefer equal-weight source comparisons when judging whether a pattern is general."]}
jwrite("limitations.json", limitations)
th_ids = {r.record_id: [t for t in TH if getattr(r, "th_" + t)] for r in b.itertuples()}
need_ids, alt_ids = {}, {}
for x in needs:
    for rid in x["review_ids"]:
        need_ids.setdefault(rid, []).append(x["unmet_need_id"])
for a in alt_groups:
    for rid in a["reviews"]:
        alt_ids.setdefault(rid, []).append(a["alternative_id"])
reviews = [{"record_id": r.record_id, "original_review_id": r.original_review_id, "source": r.platform, "source_url": r.source_url, "review_date": r.review_date or None, "rating": r.rating or None,
            "sentiment_label": r.sentiment_label, "group_type": r.group_type or None, "settle_method": r.settle_method or None, "review_title": None, "review_text": r.review_text, "themes": th_ids[r.record_id],
            "return_class": r.return_class, "return_basis": r.return_basis, "return_confidence": r.return_confidence, "return_reason": r.return_reason, "return_subtype": "",
            "issues": [c for c in SUB if getattr(r, "i_" + c)], "unmet_needs": need_ids.get(r.record_id, []), "alternatives": alt_ids.get(r.record_id, [])} for r in b.itertuples()]
jwrite("reviews.json", {"schema_version": "1.0", "generated_at": GEN, "reviews": reviews})
for e in EV.items.values():
    e["themes"] = th_ids.get(e["review_id"], [])
    e["group_type"], e["settle_method"] = e.pop("group_type", None), e.pop("settle_method", None)
jwrite("evidence.json", {"schema_version": "1.0", "generated_at": GEN, "count": len(EV.items), "note": "Every quote is a verbatim extract of the original text (whitespace-normalised; '…' marks a trimmed sentence). review_text is the full original text.", "evidence": list(EV.items.values())})

# ---- master CSV
out = b[["record_id", "original_review_id", "platform", "source_url", "review_date", "rating", "review_text", "group_type", "settle_method", "sentiment_label", "content_type"]].copy()
out.columns = ["record_id", "original_review_id", "platform", "source_url", "review_date", "rating", "review_text", "group_type", "settle_method", "sentiment_label", "content_type"]
(ROOT / "output").mkdir(exist_ok=True)
csv_path = ROOT / "output" / "splitwise_discovery_master.csv"
out.to_csv(csv_path, index=False, encoding="utf-8-sig")
import build_trust_sw  # noqa: E402
jwrite("trust.json", build_trust_sw.build(GEN, len(EV.items), PREC, SUB, b, themes_out, behaviour_out, segments_out, limitations))
files = ["overview", "themes", "findings", "questions", "behaviour", "alternatives", "segments", "unmet_needs", "opportunities", "evidence", "limitations", "reviews", "trust"]
jwrite("manifest.json", {"schema_version": "1.0", "generated_at": GEN, "source_dataset": {"file": "output/splitwise_discovery_master.csv", "sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(), "reviews": N},
                         "files": {f + ".json": (OUTDIR / (f + ".json")).stat().st_size for f in files if (OUTDIR / (f + ".json")).exists()}, "evidence_items": len(EV.items),
                         "id_scheme": {"themes": "T1-T5", "findings": "F1-F3", "opportunities": "O1-O9", "unmet_needs": "N01-N14", "alternatives": "A1-A4", "questions": "Q1-Q9", "evidence": "EV001...", "reviews": "record_id from the master"},
                         "method": overview["method"]["summary"]})
print("DONE | items", N, "| evidence", len(EV.items), "| quote failures:", len(EV.failures))
for f in EV.failures:
    print("  FAIL", f)
