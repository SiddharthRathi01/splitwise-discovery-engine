"""Settling-speed classification, used by the precomputed analysis, the live engine (uploaded CSVs) and the golden-set evaluation.

Three layers, from most to least certain:
    Stated      the writer describes their OWN group or own behaviour (expenses settled fast, or left open)           -> High
    Signalled   a general statement about how people or groups behave ("people hate asking", "slow payers")           -> Medium
    Inferred    NOT stated: a prediction from the star rating, the sentiment and which issues the text raises        -> Medium or Low
                (low stars, anger and friction issues point to "Stays open"; high stars, praise and "easy" point to "Settles quickly")
Only what the text says is called Stated or Signalled. An Inferred label is a prediction and is always shown as one.
Whatever has no cue at all (no rating, neutral wording, no issue raised) stays Insufficient Evidence.
The model supplies only `return_signal` (a reading of what the text says); the class itself is decided here, in code.
Field names (return_class, return_signal) are kept from the first engine version."""

CLASSES = ["Settles quickly", "Stays open", "Insufficient Evidence"]
SIGNALS = ["settled_quickly", "left_open", "generally_quick", "generally_slow", "none"]


def infer(sentiment=None, rating=None, friction=False, praise=False):
    """Prediction from cues. Returns (return_class, basis, confidence, reason). Points for 'open': rating 1-2, Negative, a friction issue;
    points for 'quick': rating 4-5, Positive, a praise issue. More points wins; on a tie a friction issue means open, else quick."""
    try:
        r = float(rating) if rating not in (None, "") else None
    except (TypeError, ValueError):
        r = None
    op = (r is not None and r <= 2) + (sentiment == "Negative") + bool(friction)
    fa = (r is not None and r >= 4) + (sentiment == "Positive") + bool(praise)
    if op == 0 and fa == 0:
        return "Insufficient Evidence", "None", "Low", "says nothing about how fast expenses get settled and gives no rating, tone or issue to predict from"
    if op > fa:
        return "Stays open", "Inferred", "Medium" if op - fa >= 2 else "Low", "predicted from low stars, negative tone or a friction issue (not stated)"
    if fa > op:
        return "Settles quickly", "Inferred", "Medium" if fa - op >= 2 else "Low", "predicted from high stars, positive tone or praise (not stated)"
    if friction:
        return "Stays open", "Inferred", "Low", "predicted from mixed cues, tipped by a friction issue (not stated)"
    return "Settles quickly", "Inferred", "Low", "predicted from mixed cues (not stated)"


def classify(signal, sentiment=None, rating=None, friction=False, praise=False):
    """Returns (return_class, basis, confidence, reason). What the text says (Stated, Signalled) always beats a prediction (Inferred)."""
    if signal == "settled_quickly":
        return "Settles quickly", "Stated", "High", "describes their own group settling within days or straight away"
    if signal == "left_open":
        return "Stays open", "Stated", "High", "describes their own group's balances staying unpaid for a long time"
    if signal == "generally_quick":
        return "Settles quickly", "Signalled", "Medium", "says in general that people settle quickly"
    if signal == "generally_slow":
        return "Stays open", "Signalled", "Medium", "says in general that people pay late, forget or avoid asking"
    return infer(sentiment, rating, friction, praise)


def summarise(classes, bases):
    n = len(classes)
    c = {k: sum(1 for x in classes if x == k) for k in CLASSES}
    b = {k: sum(1 for x, y in zip(classes, bases) if y == k and x != "Insufficient Evidence") for k in ("Stated", "Signalled", "Inferred")}
    classified = c["Settles quickly"] + c["Stays open"]
    pct = lambda v: round(100 * v / n, 1) if n else 0.0
    return {"reviews": n, "return": c["Settles quickly"], "non_return": c["Stays open"], "insufficient": c["Insufficient Evidence"], "classified": classified, "classified_pct": pct(classified),
            "return_pct": pct(c["Settles quickly"]), "non_return_pct": pct(c["Stays open"]), "insufficient_pct": pct(c["Insufficient Evidence"]), "by_basis": b}
