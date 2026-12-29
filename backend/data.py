"""Quote verification: a quote is shown only if it is word-for-word in the review."""
import re


def _n(s):
    return re.sub(r"\s+", " ", s or "").strip()


def verify_quote(quote, text):
    """True if the quote is verbatim in the review text (whitespace-normalised, case-sensitive).
    A quote may contain '…' or '...' to skip text; every segment (>= 6 chars) must appear verbatim and in order."""
    if not quote or not _n(quote):
        return False
    t = _n(text)
    pos = 0
    segs = [s.strip() for s in re.split(r"…|\.\.\.", quote) if len(s.strip()) >= 6]
    if not segs:
        return False
    for s in segs:
        i = t.find(_n(s), pos)
        if i < 0:
            return False
        pos = i + len(_n(s))
    return True
