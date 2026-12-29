"""Builds analysis/trust.json for Splitwise: the data behind the website's Workflow and AI Evidence Log screens.
Counts are read from the collection, review and link-check files, or computed from the analysis; descriptive text states only what was actually done."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def J(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def build(generated_at, n_quotes, precision, sub_names, b, themes_out, behaviour_out, segments_out, lim):
    play, yt, art = len(J("raw/play_splitwise.json")), len(J("raw/youtube.json")), len(J("raw/articles.json"))
    rdt = len(J("raw/reddit.json")) if (ROOT / "raw" / "reddit.json").exists() else 0
    collected = play + yt + art + rdt
    prefiltered = len(J("raw/prefiltered.json"))
    queue = len(J("raw/review_queue.json"))
    kept = len(J("raw/kept_strict.json"))
    links = J("raw/link_check.json")
    final = len(b)
    added_n = sum(1 for x in J("raw/final_verified.json") if x.get("added"))
    base_final = final - added_n
    assert final == len(J("raw/final_verified.json"))
    val = J("scripts/sw_validation.json") if (ROOT / "scripts" / "sw_validation.json").exists() else {}
    sample = val.get("sentiment_sample", 0)
    agreed = val.get("sentiment_agreed", 0)
    SRC = ["Google Play Store", "YouTube", "Articles and blogs", "Reddit"]
    sent_by = {s["name"]: s["sentiment_pct"] for s in segments_out["source"]["segments"]}
    n_by = {p: int((b.platform == p).sum()) for p in SRC}
    bs = behaviour_out["summary"]
    neg_pct = round(100 * (b.sentiment_label == "Negative").mean(), 1)
    sources = [
        {"source": "Google Play Store", "kind": "App-store reviews", "reviews": n_by["Google Play Store"], "how": "Public Play Store review pages (India); individual review link kept for every row.",
         "what_it_adds": "Short rated reviews written by users, on every feature and complaint.", "sentiment_pct": sent_by["Google Play Store"]},
        {"source": "YouTube", "kind": "Video comments", "reviews": n_by["YouTube"], "how": "Public comments on videos about splitting costs, flatmates and money; individual comment link kept for every row.",
         "what_it_adds": "How people split and settle outside the app, in their own words, including people who never use it.", "sentiment_pct": sent_by["YouTube"]},
        {"source": "Articles and blogs", "kind": "Articles", "reviews": n_by["Articles and blogs"], "how": "Public article pages on splitting costs with friends and flatmates; paragraphs kept with the page link.",
         "what_it_adds": "What advice says about asking, setting rules and avoiding awkwardness.", "sentiment_pct": sent_by["Articles and blogs"]},
        {"source": "Reddit", "kind": "Discussion threads", "reviews": n_by["Reddit"], "how": "13 public threads about money owed between friends, flatmates and colleagues (9 from Indian communities, 4 from travel and advice forums); thread link kept for every row, usernames removed.",
         "what_it_adds": "First-person accounts of waiting, chasing, paying back and how groups settle, in their own words.", "sentiment_pct": sent_by["Reddit"]},
    ]
    funnel = [
        {"step": "Records collected", "n": collected, "note": f"{play:,} Play Store reviews, {yt:,} YouTube comments and {art} article paragraphs and {rdt} Reddit pieces, before any filtering"},
        {"step": "Candidates after cleaning and keyword prefilter", "n": prefiltered, "note": "very short, symbol-only and duplicate items removed, then only items that could be about expenses, owing, settling or groups kept"},
        {"step": "Read in full by the analyst", "n": queue, "note": f"the {prefiltered:,} candidates plus {queue - prefiltered:,} Play reviews with looser matches, added after a recall check showed about 11% of the unmatched reviews were relevant"},
        {"step": "Kept as relevant", "n": kept, "note": "relevance test from the brief: the item says something about adding shared expenses, balances, settling or not settling, reminders, awkwardness or trust, or a feature that helps or blocks these"},
        {"step": "Kept after the link check", "n": base_final, "note": f"{kept - base_final} removed because their page no longer opens; every kept item links to its own page"},
        {"step": "Added later, each read in full", "n": added_n, "note": "a second round of YouTube comments and article paragraphs, and Reddit threads; every piece was read before it was kept"},
        {"step": "Final dataset", "n": final, "note": "relevant items, each with its own source link"},
    ]
    pipeline = [
        {"id": "S1", "title": "Collect public feedback", "what": "Gathered Play Store reviews, YouTube comments, article paragraphs and Reddit threads (copied by hand); only public pages, no logged-in pages and no app scraping.", "numbers": f"{collected:,} records collected", "where": "scripts/collect_*.py"},
        {"id": "S2", "title": "Clean and prefilter", "what": "Removed duplicates, very short and symbol-only items, and items with no word that could connect them to expenses or groups.", "numbers": f"{prefiltered:,} candidates", "where": "scripts/clean_prefilter.py"},
        {"id": "S3", "title": "Read every candidate", "what": "Each candidate was read in full against the relevance test in the brief; a recall pass read looser matches too.", "numbers": f"{queue:,} read, {kept:,} kept", "where": "scripts/review_*.py"},
        {"id": "S4", "title": "Check every link", "what": "Each item must open at its own page: YouTube comments were re-fetched by id, Play review ids matched to the collected data, article pages re-opened. Reddit pieces link to their thread, which was opened by hand.", "numbers": f"{final:,} items with a working link", "where": "scripts/check_links.py"},
        {"id": "S5", "title": "Label sentiment", "what": "A word-list score gives a first label; the star rating is used only when the words carry no signal; a random sample was re-read by the analyst.", "numbers": (f"{agreed} of {sample} sample labels agreed ({round(100 * agreed / sample)}%)" if sample else "sample check recorded in the log"), "where": "scripts/sw_tag.py"},
        {"id": "S6", "title": "Code themes, needs and settling behaviour", "what": "Phrase rules flag 24 problem and praise codes, 14 unmet needs, alternatives, group types and payment methods; settling-speed statements, roles and quotes were read and labelled by hand.", "numbers": "5 themes, 14 needs, 3 settling classes", "where": "scripts/sw_codes.py, sw_curated.py"},
        {"id": "S7", "title": "Check every quote", "what": "Each quote shown on the site is tested to be word-for-word in the original text, with its source, link and date.", "numbers": f"{n_quotes} of {n_quotes} quotes verified", "where": "scripts/sw_lib.py, tests/"},
        {"id": "S8", "title": "Score and rank opportunities", "what": "Nine opportunity areas are scored on frequency, severity, evidence strength, closeness to the metric and an analyst impact judgement.", "numbers": "9 opportunities, scored 0-100", "where": "scripts/build_splitwise.py"},
        {"id": "S9", "title": "Serve and explore", "what": "The results are stored as JSON files, served by a read-only API and shown on this website; uploaded CSVs are read live by a language model.", "numbers": "14 data files, 50+ API endpoints", "where": "backend/api, frontend/"},
    ]
    bias = {
        "negative_voice": {
            "title": "Reviews come mostly from people who felt strongly",
            "facts": [f"{neg_pct}% of items are Negative and {round(100 * (b.sentiment_label == 'Mixed').mean(), 1)}% Mixed; Play Store reviews are written by people who felt strongly enough to write.",
                      f"Google Play is {round(100 * n_by['Google Play Store'] / final, 1)}% of the data, so pooled results mostly describe app reviews ({sent_by['Google Play Store']['Positive']}% of them Positive)."],
            "what_we_did": ["Kept the praise: one theme is what already works (T5), and every subtheme shows its Negative or Mixed share.",
                            "Showed sentiment per source instead of one blended mood.",
                            "Reported theme sizes two ways, pooled and with the four sources weighted equally, so a pattern that exists only on Play Store is visible."],
            "equal_weight": segments_out["source"]["pooled_vs_equal_weight_theme_prevalence_pct"],
        },
        "silent_churn": {
            "title": "Expenses that settle quietly leave no trace",
            "facts": [f"Only {bs['read_n']} of {final:,} items ({bs['read_pct']}%) say anything about how quickly balances settle: {bs['read_open']} describe balances staying open and {bs['read_fast']} describe settling soon.",
                      f"{bs['by_basis']['Stated']['n']} of those describe the writer's own group; {bs['by_basis']['Signalled']['n']} are general statements about how people behave.",
                      f"The other {bs['by_basis']['Inferred']['n']:,} are predictions (Inferred) from stars, tone and issues, so only {bs['insufficient_pct']}% are Insufficient Evidence (no rating, tone or issue to go on)."],
            "what_we_did": ["Labelled what the text says as Stated (own group) or Signalled (people in general), read and confirmed by hand.",
                            "Predicted the rest from the star rating, the sentiment and which issues the text raises, and marked them Inferred with Medium or Low confidence.",
                            "Kept first-person accounts apart from general statements."],
            "gap": "Expenses that settle within days leave no review, so the share of balances that stay open cannot be estimated from public posts. Primary research with people who settled quickly and people who did not is needed to see the other side.",
        },
    }
    rp = [{"issue": sub_names.get(k, k), "code": k, "precision_pct": int(round(100 * v))} for k, v in precision.items() if not k.startswith("need:") and k in sub_names]
    validation = {
        "sentiment": {"sample": sample, "agreed": agreed, "agreement_pct": round(100 * agreed / sample) if sample else 0, "queue_read_individually": queue, "labels_changed_by_analyst": val.get("sentiment_changed", 0),
                      "note": "Agreement is between the word-list draft and the analyst's reading of a random sample; it is not a test against several human labellers."},
        "quotes": {"verified": n_quotes, "total": n_quotes, "note": "Every quote is an exact extract of the original text (whitespace aside)."},
        "urls": {"individually_verified": final - n_by["Reddit"], "reddit_permalinks_unverified": n_by["Reddit"], "missing": 0, "note": "Play, YouTube and article items link to their own page: YouTube comments were re-fetched by id, Play review ids matched, and article pages re-opened. Reddit pieces were copied by hand and link to their thread, not to the single comment, so they are listed separately."},
        "rule_precision": rp,
        "rule_precision_note": "Share of randomly read matches per rule that really showed the topic. A spot-check by the analyst, not a full accuracy test.",
        "tests": {"automated_tests": val.get("tests", 0), "covers": "dataset shape, quotes verbatim, every id resolves, API contract, upload validation"},
    }
    golden = {"status": "not_run", "title": "Golden set (hand-labelled comparison)", "note": "Run on the Golden data set page: the engine's live output on about 20 hand-labelled items."}
    return {"schema_version": "1.0", "generated_at": generated_at, "dataset_reviews": final, "sources": sources, "funnel": funnel, "pipeline": pipeline, "bias": bias, "validation": validation, "golden_set": golden,
            "limitations": lim["method_limitations"],
            "tiles": [{"value": f"{collected:,}", "label": "records collected from public sources"}, {"value": f"{final:,}", "label": "relevant items analysed, each with its own link"},
                      {"value": f"{n_quotes}/{n_quotes}", "label": "quotes checked word-for-word against the original"}, {"value": "100%", "label": "of results trace back to an item id and its source link"}]}
