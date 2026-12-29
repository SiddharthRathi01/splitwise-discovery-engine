# Splitwise Discovery Engine: notebook

> Markdown export of the notebook `Splitwise_Discovery_Engine.ipynb`. Code and markdown cells are in their original order. The embedded dataset (498 KB) is left out here and is inside the .ipynb file.

# Splitwise Discovery Engine, in a notebook

**Press Runtime → Run all** (Ctrl+F9). The notebook opens with the **2,837 public reviews, comments and articles about Splitwise and shared expenses** already inside it, so there is nothing to upload and nothing to set up.
To try the engine on **your own comments**, change `DATA_SOURCE` in Step 1 to *Upload my own CSV* and run all again.

It is the same six-step workflow you see on the website, written out so you can read and change every rule:

| Step | What the engine does | Result |
|---|---|---|
| **1 · Collect** | Loads the reviews and finds the columns | A tidy table of comments |
| **2 · Clean** | Removes empty rows and true duplicates | One row per comment |
| **3 · Read** | Reads sentiment, the problem raised and how fast a balance settles | Feeling, problem, Settles quickly / Stays open |
| **4 · Group** | Groups problems and unmet needs into five themes | Recurring patterns, not one-off complaints |
| **5 · Prioritise** | Scores nine product opportunities | A ranked list with a product brief for each |
| **6 · Prove** | Checks the evidence and builds the report | An HTML report plus two CSV files |

The metric behind it: the share of shared expenses that are **fully settled within 7 days of being added**.

## Step 1 · Collect
Choose where the comments come from. The default is the built-in Splitwise dataset; pick *Upload my own CSV* to use your own file.

### Notebook code cell 1

```python
import re, math, time, html, os, io, sys, json, gzip, base64, subprocess
from collections import Counter
import pandas as pd

# ---- Run settings ----
DATA_SOURCE = "Use preloaded Splitwise dataset"  #@param ["Use preloaded Splitwise dataset", "Upload my own CSV"]
CSV_PATH = ""            # optional: path to a CSV already in this Colab session (overrides DATA_SOURCE)
TEXT_COLUMN = ""         # leave empty to auto-detect the comment text column
OUTPUT_DIR = "discovery_output"

try:
    import vaderSentiment  # noqa: F401
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "vaderSentiment"])

STAGES = []
def stage(k, title, fn, io_, t0, note=None):
    s = {"k": k, "title": title, "fn": fn, "io": io_, "ms": int((time.time() - t0) * 1000)}
    if note: s["note"] = note
    STAGES.append(s)
```

### The built-in dataset
The Splitwise file (2,837 public Google Play reviews, YouTube comments, Reddit threads and articles, each with its own source link) is stored inside this notebook, so *Run all* works with no upload. Nothing to edit in the next cell.

### Notebook code cell 2

```python
PRELOADED_NAME = "splitwise_discovery_master.csv"
PRELOADED_CSV_B64 = "<compressed copy of the 2,837-item dataset, 498 KB, embedded in the .ipynb file>"

```

### Load the file

### Notebook code cell 3

```python
t0 = time.time()
try:
    from google.colab import files as colab_files
    IN_COLAB = True
except ImportError:
    IN_COLAB = False

if CSV_PATH:
    path = CSV_PATH
    print(f"Using CSV_PATH: {path}")
elif DATA_SOURCE.lower().startswith("upload"):
    if not IN_COLAB: raise RuntimeError("Upload is only available in Colab. Set CSV_PATH to your CSV file instead.")
    print("Choose your CSV file...")
    uploaded = colab_files.upload()
    if not uploaded: raise RuntimeError("No CSV file received. Upload a file, or set DATA_SOURCE to the preloaded dataset.")
    path = next(iter(uploaded))
else:
    path = PRELOADED_NAME
    with open(path, "wb") as f: f.write(gzip.decompress(base64.b64decode(PRELOADED_CSV_B64)))
    print("Using the preloaded Splitwise dataset. To analyse your own CSV, set DATA_SOURCE to 'Upload my own CSV' and run all again.")

raw = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig", engine="python", index_col=False).reset_index(drop=True)
headers = [h.strip() for h in raw.columns]
raw.columns = headers
if not headers or not len(raw): raise ValueError("The CSV has a header but no data rows.")
FILE_NAME = os.path.basename(path)
USING_PRELOADED = (path == PRELOADED_NAME) and not CSV_PATH
stage("ingest", "Collect: load the file", "read_csv()", f"{len(raw)} rows × {len(headers)} cols", t0)
print(f"Loaded {FILE_NAME}: {len(raw)} rows, columns: {headers}")
```

### Find the columns
Finds the comment text column and the optional columns (title, source, rating, date, link, an existing sentiment label). Only a text column is required.

### Notebook code cell 4

```python
t0 = time.time()
FIELD_RULES = {
    "id": [r"^(record[_ ]?id|review[_ ]?id|id|#|row)$", r"record|review_?id|\bid\b"],
    "title": [r"^(review[_ ]?title|title|headline|subject)$"],
    "text": [r"^(review[_ ]?text|text|review|comment|content|body|feedback|verbatim)$", r"review|comment|content|body|feedback|verbatim|text"],
    "platform": [r"^(platform|source|source[_ ]?platform|channel|store)$", r"source|platform|channel|store"],
    "rating": [r"^(rating|stars|score)$", r"rating|stars"],
    "date": [r"^(review[_ ]?date|date)$", r"date|time"],
    "url": [r"^source[_ ]?url$", r"url|link"],
    "sentiment": [r"^(sentiment[_ ]?label|sentiment)$"],
}
ORDER = ["text", "platform", "id", "title", "rating", "date", "url", "sentiment"]

def auto_map(headers, data):
    m, used = {}, set()
    for f in ORDER:
        hit = None
        for rule in FIELD_RULES[f]:
            for h in headers:
                if h in used or not re.search(rule, h, re.I): continue
                if f == "text" and re.search(r"url|title|insight|variant|original", h, re.I): continue
                hit = h; break
            if hit: break
        if hit: m[f] = hit; used.add(hit)
    if "text" not in m:  # fallback: the column with the longest average text
        best, bl = None, 0
        for h in headers:
            l = data[h].head(200).str.len().mean()
            if l > bl and h not in used: bl, best = l, h
        if best: m["text"] = best
    return m

MAP = auto_map(headers, raw)
if TEXT_COLUMN:
    if TEXT_COLUMN not in headers: raise ValueError(f'Column "{TEXT_COLUMN}" is not in the CSV. Columns found: {headers}')
    MAP["text"] = TEXT_COLUMN
if "text" not in MAP: raise ValueError(f"Could not find a comment text column. Set TEXT_COLUMN. Columns found: {headers}")
stage("map", "Collect: find the columns", "auto_map()", f"{len(MAP)} fields mapped", t0)
print("Column mapping:", MAP)
```

## Step 2 · Clean
Empty rows are dropped. A comment counts as a duplicate only when the text, the place and the day are all the same, because short reviews such as "good app" are often different people.

### Notebook code cell 5

```python
t0 = time.time()
def col(f, default=""):
    return raw[MAP[f]].astype(str).str.strip() if f in MAP else pd.Series([default] * len(raw), index=raw.index)

df = pd.DataFrame({
    "record_id": col("id"), "review_title": col("title"), "review_text": col("text"),
    "platform": col("platform", "Unknown source"), "source_url": col("url"), "review_date": col("date"),
    "rating": col("rating"), "sentiment_label": col("sentiment"),
})
df.loc[df.record_id == "", "record_id"] = [f"ROW-{i + 1:05d}" for i in df.index[df.record_id == ""]]
df.loc[df.platform == "", "platform"] = "Unknown source"
df["rating_f"] = pd.to_numeric(df.rating, errors="coerce")
df["text"] = (df.review_title + " " + df.review_text).str.replace(r"\s+", " ", regex=True).str.strip()
df = df[df.text.str.len() >= 1].reset_index(drop=True)
before = len(df)
# a duplicate is the same text from the same place on the same day (short reviews such as "good app" are often genuinely different people)
key = (df.text.str.lower().str.replace(r"[^a-z0-9ऀ-ॿ ]+", " ", regex=True).str.replace(r"\s+", " ", regex=True).str.strip()
       + "|" + df.platform + "|" + df.source_url + "|" + df.review_date)
df = df[~key.duplicated()].reset_index(drop=True)
dups = before - len(df)
N = len(df)
stage("clean", "Clean", "drop empty and duplicate rows", f"{len(raw)} → {N} rows", t0, f"{dups} exact duplicates removed")
print(f"{N} comments after cleaning ({dups} duplicates removed)")
```

## Step 3 · Read
Every comment is read three ways: how the person feels, what problem they raise, and what the words say about how fast a balance settles.

### Sentiment
The built-in dataset already carries sentiment labels. For your own CSV, a transparent text word list (VADER plus shared-expense terms) labels every comment as Positive, Negative, Neutral, Mixed or Uncertain. The star rating is used only as a tie-breaker when the words carry no feeling, and when it clearly disagrees with a Positive reading.

### Notebook code cell 6

```python
#@title Sentiment word list  { display-mode: "form" }
"""Text-first sentiment labelling for review text (Positive / Negative / Neutral / Mixed / Uncertain).

Method (documented in the workbook README):
 1. VADER lexicon extended with home-services domain terms scores each sentence/clause of title+text.
 2. Mixed  = at least one clearly positive AND one clearly negative sentence/clause.
 3. Positive / Negative = overall text polarity beyond a threshold with no strong opposing clause.
 4. Neutral = no clear polarity (questions, enquiries, factual statements).
 5. Star rating is used ONLY as a tie-breaker when the text itself carries no polarity (method says 'rating tie-break').
 6. Uncertain = text mostly non-English/Hinglish (lexicon unreliable) or text polarity strongly contradicts the rating.
"""
import re
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_an = SentimentIntensityAnalyzer()
_an.lexicon.update({
    # negative service-failure vocabulary VADER lacks or under-weights
    "noshow": -2.5, "scam": -3.0, "scammed": -3.0, "fraud": -3.0, "fraudulent": -3.0, "cheat": -2.8, "cheated": -2.8, "cheating": -2.8,
    "overcharge": -2.2, "overcharged": -2.2, "overcharging": -2.2, "overpriced": -2.0, "expensive": -1.2, "costly": -1.2, "exorbitant": -2.4,
    "pathetic": -3.0, "worst": -3.2, "rude": -2.4, "arrogant": -2.2, "unprofessional": -2.6, "unreliable": -2.4, "unresponsive": -2.2,
    "damaged": -2.2, "damage": -1.8, "broke": -1.8, "broken": -1.8, "ruined": -2.6, "delay": -1.4, "delayed": -1.6, "late": -1.2,
    "cancelled": -1.6, "canceled": -1.6, "cancels": -1.4, "cancelling": -1.4, "cancellation": -1.0, "reschedule": -0.8, "rescheduled": -1.0,
    "refund": -0.6, "waste": -2.0, "wasted": -2.0, "useless": -2.6, "horrible": -3.0, "terrible": -3.0, "disappointed": -2.4,
    "disappointing": -2.4, "unhappy": -2.0, "dissatisfied": -2.2, "harassment": -2.8, "harassed": -2.6, "misbehaved": -2.4, "misbehavior": -2.4,
    "unhelpful": -2.2, "incompetent": -2.6, "negligent": -2.4, "leaking": -1.4, "faulty": -2.0, "defective": -2.2, "unresolved": -2.0,
    "poor": -2.2, "bad": -2.4, "never": -0.8, "didn't": -0.4, "didnt": -0.4, "not": -0.3,
    # positive service vocabulary
    "punctual": 2.2, "polite": 2.0, "courteous": 2.2, "professional": 1.6, "thorough": 1.8, "neat": 1.6, "clean": 1.0, "cleaned": 1.0,
    "satisfied": 2.2, "satisfactory": 1.8, "recommend": 2.0, "recommended": 2.0, "excellent": 3.0, "amazing": 3.0, "awesome": 3.0,
    "helpful": 2.2, "prompt": 1.8, "promptly": 1.8, "efficient": 2.0, "reliable": 2.2, "convenient": 2.0, "hassle-free": 2.2, "smooth": 1.8,
    "seamless": 2.2, "affordable": 1.8, "wonderful": 3.0, "fantastic": 3.0, "brilliant": 2.8, "superb": 3.0, "lovely": 2.4, "delighted": 2.8,
    "hardworking": 2.0, "skilled": 2.0, "trained": 1.2, "trustworthy": 2.2, "genuine": 1.6, "friendly": 2.0, "responsive": 2.0, "quick": 1.4, "quickly": 1.4,
})
NEG_NO_SHOW = re.compile(r"(?:did(?:n't| not)|never|not|yet to|hasn't|haven't|hasn’t|didn’t)\s+(?:turn(?:ed)?\s*up|show(?:ed)?\s*up|come|came|arrive[d]?|reach(?:ed)?|visit(?:ed)?|call(?:ed)?|respond(?:ed)?|reply|replied|attend(?:ed)?)|no[- ]show|didn[’']t (?:turn|show)|never came|not (?:come|came|arrived)", re.I)
NEG_PHRASES = re.compile(r"(?:can[’']?t|cannot|unable to|not able to|couldn[’']?t|no way to|impossible to|difficult to)\s+(?:talk|speak|contact|reach|connect|book|get|cancel|find|change|use|login|log)|no (?:number|option|helpline|customer care|human|slot|way)|not (?:showing|working|opening|loading|available|serviceable)|doesn[’']?t work|isn[’']?t working|not (?:satisf|happy|good|worth|professional|well|clean|working|resolved|refunded|received|available|helpful|up to)|money (?:was )?(?:deducted|debited|taken)|(?:no|not getting) (?:refund|response|reply|help|support|slot|slots)|still (?:waiting|pending|not)|waste of (?:time|money)|too (?:high|costly|expensive|much)|not recommend|never again|don[’']t (?:book|use|go|waste|recommend)|do not (?:book|use|go|recommend)|stay away|avoid", re.I)
POS_PHRASES = re.compile(r"(?:highly |would |will |definitely )?recommend(?:ed)?|very good|really good|great (?:service|job|work|experience|app)|well done|on time|on-time|good (?:service|work|job|experience|app|quality)|satisfied with|happy with|thank(?:s| you)|best (?:service|app|experience)|love (?:it|the|this)|value for money|worth (?:it|the)", re.I)
CONTRAST = re.compile(r"\b(?:but|however|although|though|except|yet|unfortunately|only issue|only problem|one (?:issue|problem|complaint)|apart from|otherwise|still)\b", re.I)
QUESTION = re.compile(r"\?|\b(?:how (?:do|can|to)|is there|do you|does (?:it|anyone|urban)|can (?:i|you|we|someone)|any(?:one)? (?:know|recommend|suggest)|which is better|should i|looking for|need(?:ed)? (?:a|an|to)|want(?:ed)? to know|please (?:call|contact|help))", re.I)
HINGLISH = re.compile(r"\b(?:hai|hain|nahi|nahin|nhi|bahut|bohot|kya|kyu|kyun|karo|karna|kiya|mera|meri|aap|apka|aapka|achha|accha|bekar|bakwas|paisa|paise|wala|wale|toh|kaam|abhi|aur|lekin|mujhe|hum|ho|gaya|gayi|raha|rahi|tha|thi|ka|ki|ke)\b", re.I)

SENT_SPLIT = re.compile(r"(?<=[\.\!\?\n])\s+|\s*;\s*|\s+(?=but\b|however\b|although\b|though\b|unfortunately\b)", re.I)


def _score(s):
    c = _an.polarity_scores(s)["compound"]
    if NEG_NO_SHOW.search(s): c = min(c, 0) - 0.55
    if NEG_PHRASES.search(s): c -= 0.6
    if POS_PHRASES.search(s): c += 0.30
    return max(-1.0, min(1.0, c))


def _nonenglish(t):
    letters = re.findall(r"[^\W\d_]", t)
    if not letters: return True
    nonlatin = sum(1 for ch in letters if ord(ch) > 0x024F)
    if nonlatin / len(letters) > 0.3: return True
    words = re.findall(r"[A-Za-z']+", t.lower())
    return len(words) >= 4 and sum(1 for w in words if HINGLISH.fullmatch(w)) / len(words) > 0.22


def label(title, text, rating):
    """Return (label, method, score). rating may be None/NaN."""
    full = ((title or "") + ". " + (text or "")).strip()
    r = None if rating is None or rating != rating else float(rating)
    if not re.search(r"[A-Za-zऀ-ॿ]", full):
        return "Uncertain", "text has no readable words (emoji/symbols only)", 0.0
    if _nonenglish(full):
        return "Uncertain", "text mostly non-English/Hinglish - English lexicon unreliable; needs human/LLM read", 0.0
    parts = [p.strip() for p in SENT_SPLIT.split(full) if p and len(p.strip()) > 2]
    scores = [_score(p) for p in parts] or [0.0]
    overall = _score(full)
    avg = sum(scores) / len(scores)
    pos = [s for s in scores if s >= 0.35]; neg = [s for s in scores if s <= -0.35]
    strong_pos = max(scores) if scores else 0; strong_neg = min(scores) if scores else 0
    polarity = 0.5 * overall + 0.5 * avg
    if pos and neg and strong_pos >= 0.5 and strong_neg <= -0.5 and abs(polarity) < 0.45:
        lab, m = "Mixed", "text: positive and negative statements both present"
    elif polarity >= 0.25 and not (neg and strong_neg <= -0.55):
        lab, m = "Positive", "text lexicon"
    elif polarity <= -0.25 and not (pos and strong_pos >= 0.55):
        lab, m = "Negative", "text lexicon"
    elif neg and pos and abs(polarity) < 0.25:
        lab, m = "Mixed", "text: weaker positive and negative statements both present"
    else:
        # text carries no clear polarity
        if r is not None and not QUESTION.search(full) and len(re.findall(r"\w+", full)) <= 14:
            if r >= 4: lab, m = "Positive", "rating tie-break (text neutral)"
            elif r <= 2: lab, m = "Negative", "rating tie-break (text neutral)"
            else: lab, m = "Neutral", "text neutral; 3-star rating"
        elif r is not None and r <= 1 and not QUESTION.search(full):
            lab, m = "Negative", "rating tie-break (text neutral)"
        else:
            lab, m = "Neutral", "text: no clear polarity (enquiry/factual)"
    # contradiction with rating -> do not force a label
    if r is not None:
        if lab == "Positive" and r <= 1.5 and "text lexicon" == m and polarity < 0.6:
            lab, m = "Uncertain", "text reads positive but rating is 1 star (possible sarcasm / mis-rating)"
        elif lab == "Negative" and r >= 4.5 and "text lexicon" == m and polarity > -0.6:
            lab, m = "Uncertain", "text reads negative but rating is 5 stars (possible mis-rating)"
    return lab, m, round(polarity, 3)
```

### Notebook code cell 7

```python
t0 = time.time()
def word_list_label(text, rating):
    """Word-list sentiment, then the star rating decides where it clearly disagrees (the word list over-reads polite feature requests as positive)."""
    r = None if rating is None or pd.isna(rating) else rating
    l = label("", text, r)[0]
    if r is not None:
        if l == "Positive" and r <= 3: l = "Mixed"
        elif l == "Neutral" and r <= 2: l = "Negative"
    return l

VALID = {"Positive", "Negative", "Neutral", "Mixed", "Uncertain"}
have = df.sentiment_label.isin(VALID)
if have.all():
    sent_method = "labels supplied in the file" + (" (the preloaded dataset's labels)" if USING_PRELOADED else "")
else:
    todo = df.index[~have]
    df.loc[todo, "sentiment_label"] = [word_list_label(df.at[i, "text"], df.at[i, "rating_f"]) for i in todo]
    sent_method = f"text word list for {len(todo)} comments" + (f", file labels for {int(have.sum())}" if have.any() else "")
sc = df.sentiment_label.value_counts()
stage("sentiment", "Read: sentiment", "label()", " · ".join(f"{k} {v}" for k, v in sc.items()), t0, sent_method)
print(sent_method); print(sc.to_dict())
```

### The problem the person raises
Phrase rules flag **24 codes**: 20 problems people raise and 4 kinds of praise (a comment can have several). Fourteen **unmet-need** types are flagged separately, and so are group types, payment methods and the other apps people mention. The rules are written out below; edit them to fit your own product.

### Notebook code cell 8

```python
#@title Sentiment corrections for the built-in dataset  { display-mode: "form" }
# 13 labels the word list got wrong were corrected after reading them
SENT_FIX = {'AR-0002': 'Negative',
 'GP-0075': 'Mixed',
 'GP-0242': 'Neutral',
 'GP-0661': 'Mixed',
 'GP-0674': 'Mixed',
 'GP-0882': 'Mixed',
 'GP-1030': 'Negative',
 'GP-1341': 'Positive',
 'GP-1349': 'Neutral',
 'GP-1433': 'Neutral',
 'GP-1633': 'Negative',
 'GP-1748': 'Negative',
 'GP-2129': 'Negative'}
```

### Notebook code cell 9

```python
#@title Hand-read settling statements for the built-in dataset  { display-mode: "form" }
# record_id -> [class, basis, reason]; every one was read in full by hand
HAND_READ = {'AR-0001': ['Stays open', 'Signalled', 'a roommate leaves a shared bill unpaid for weeks'],
 'AR-0002': ['Stays open', 'Signalled', 'unpaid bills end friendships'],
 'AR-0005': ['Stays open', 'Signalled', 'someone is consistently late with their share'],
 'AR-0006': ['Stays open', 'Signalled', 'one person pays and then chases everyone'],
 'AR-0034': ['Stays open', 'Signalled', 'someone pays first and others settle later'],
 'AR-0035': ['Stays open', 'Signalled', 'roommates delay paying their share'],
 'AR-0036': ['Stays open', 'Signalled', 'roommates delay paying shared bills'],
 'AR-0038': ['Stays open', 'Signalled', 'roommates delay payments, often for emotional reasons'],
 'AR-0039': ['Stays open', 'Signalled', 'roommates avoid conversations and ignore reminders'],
 'AR-0040': ['Stays open', 'Signalled', 'roommates procrastinate on bills'],
 'AR-0042': ['Stays open', 'Signalled', 'some roommates routinely delay paying'],
 'AR-0044': ['Stays open', 'Signalled', 'a roommate delays shared bills'],
 'AR-0045': ['Stays open', 'Signalled', 'friends are slow to pay back group expenses'],
 'AR-0046': ['Stays open', 'Signalled', 'most people who cover a group expense are never fully repaid'],
 'AR-0064': ['Stays open', 'Signalled', 'only 28% of people who borrow for shared expenses repay immediately; many take months'],
 'AR-0065': ['Stays open', 'Signalled', 'people delay, ignore or avoid the money conversation instead of paying'],
 'AR-0067': ['Stays open', 'Signalled', 'friends say they will pay back and it just delays and delays'],
 'AR-0069': ['Stays open', 'Stated', 'former roommates did not cover their share of house expenses'],
 'AR-0075': ['Stays open', 'Signalled', 'people do not ask for small amounts they are owed'],
 'AR-0084': ['Stays open', 'Signalled', 'friends often fail to pay back group trip costs'],
 'AR-0087': ['Stays open', 'Signalled', 'each roommate repays on their own schedule, and late ones are chased for weeks'],
 'GP-0140': ['Stays open', 'Signalled', 'people who do not pay on time'],
 'GP-0189': ['Stays open', 'Stated', 'forget to collect and to pay'],
 'GP-0326': ['Stays open', 'Stated', 'a long-standing debt'],
 'GP-0483': ['Stays open', 'Signalled', 'people dislike asking, so balances wait'],
 'GP-0538': ['Stays open', 'Stated', 'debts piled on one person end up as delayed payments'],
 'GP-0671': ['Stays open', 'Stated', 'small amounts are not claimed and pile up'],
 'GP-0694': ['Stays open', 'Stated', 'recurring rent shows settled but ends up paid late'],
 'GP-0712': ['Stays open', 'Signalled', 'slow payers need friendly reminders'],
 'GP-0786': ['Stays open', 'Signalled', 'stubborn friends do not give money'],
 'GP-0947': ['Stays open', 'Signalled', 'people avoid seeing what they owe'],
 'GP-1054': ['Stays open', 'Signalled', 'reminding someone they owe is an awful situation'],
 'GP-1120': ['Stays open', 'Stated', 'a roommate is not expected to pay right away; it evens out over days'],
 'GP-1203': ['Stays open', 'Signalled', "saying 'you owe me' out loud is awkward"],
 'GP-1226': ['Settles quickly', 'Signalled', 'trip groups pay each person once at the end of the weekend'],
 'GP-1242': ['Stays open', 'Signalled', 'people feel bad asking for money'],
 'GP-1243': ['Settles quickly', 'Stated', 'settled at the end of the trip'],
 'GP-1265': ['Settles quickly', 'Signalled', 'trip groups enter expenses as they go and settle once at the end'],
 'GP-1310': ['Stays open', 'Signalled', 'people not comfortable asking for money back'],
 'GP-1312': ['Stays open', 'Stated', 'a group member does not pay back'],
 'GP-1321': ['Stays open', 'Stated', 'loses money because chasing is hard'],
 'GP-1440': ['Stays open', 'Stated', 'repayment is not expected to be immediate'],
 'GP-1465': ['Stays open', 'Signalled', 'people who do not pay back on time'],
 'GP-1498': ['Stays open', 'Signalled', 'friends forget and the lender does not want to bother them'],
 'GP-1682': ['Settles quickly', 'Stated', 'settled with a few transfers at the end of the trip'],
 'GP-1694': ['Stays open', 'Signalled', 'asking people to pay you back is awkward'],
 'GP-1698': ['Stays open', 'Stated', 'takes weeks to settle after trips'],
 'GP-1712': ['Stays open', 'Stated', 'balances left open for years'],
 'GP-1778': ['Settles quickly', 'Stated', 'settled every month'],
 'GP-1779': ['Settles quickly', 'Stated', 'a trip group settles once at the end of the trip'],
 'GP-1791': ['Stays open', 'Stated', 'friends forget to pay up'],
 'GP-1804': ['Stays open', 'Stated', 'payments from a changing group are always owed'],
 'GP-1920': ['Settles quickly', 'Stated', 'settled at the end of the trip'],
 'GP-1995': ['Stays open', 'Stated', 'a payment through the app takes many days to arrive'],
 'GP-2027': ['Settles quickly', 'Stated', 'settled at the end of the trip'],
 'GP-2054': ['Settles quickly', 'Signalled', 'paying friends quickly'],
 'GP-2055': ['Settles quickly', 'Stated', 'a travelling group settles at the end of the trip'],
 'GP-2103': ['Settles quickly', 'Stated', 'settled in one go at the end'],
 'GP-2133': ['Settles quickly', 'Stated', 'a trip group of 11 settled up after the trip'],
 'GP-2135': ['Settles quickly', 'Stated', 'paid at the end of the trip, nobody forgets'],
 'GP-2147': ['Stays open', 'Signalled', 'unpaid shares need personal reminders'],
 'GP-2157': ['Settles quickly', 'Signalled', 'trip groups record as they go and settle at the end'],
 'GP-2179': ['Stays open', 'Signalled', 'collecting after the trip is awkward'],
 'GP-2227': ['Stays open', 'Stated', 'a payment through the app took almost two weeks to arrive'],
 'GP-2291': ['Settles quickly', 'Signalled', 'trip groups settle once at the end'],
 'GP-2293': ['Settles quickly', 'Signalled', 'trip groups enter expenses and settle at the end'],
 'GP-2299': ['Stays open', 'Signalled', 'reminders about who owes whom cause anxiety'],
 'GP-2303': ['Settles quickly', 'Stated', 'settled soon after a long trip'],
 'GP-2367': ['Stays open', 'Stated', 'a payment through the app took three days to clear'],
 'RD-0001': ['Stays open', 'Stated', 'most friends pay in weeks or months, a few have not paid in over a year'],
 'RD-0003': ['Settles quickly', 'Stated', 'money came back within minutes after an urgent message'],
 'RD-0004': ['Stays open', 'Signalled', 'after more than a week people forget and only remember being asked for money'],
 'RD-0009': ['Stays open', 'Stated', 'kept paying bills expecting repayment, the amount keeps adding up'],
 'RD-0012': ['Stays open', 'Stated', 'balances are simplified and only settled about once a quarter'],
 'RD-0013': ['Stays open', 'Signalled', 'with people who do not want to pay the debt keeps rising on the app'],
 'RD-0021': ['Stays open', 'Stated', 'paid a bill and nobody returned it'],
 'RD-0022': ['Settles quickly', 'Stated', 'pays own share within five minutes of the bill'],
 'RD-0025': ['Settles quickly', 'Stated', 'friends send the money right away because they know they will be asked'],
 'RD-0029': ['Settles quickly', 'Stated', 'everyone pays eagerly, a few pay at month end when salary arrives'],
 'RD-0031': ['Settles quickly', 'Stated', 'the group settles by UPI on the spot before going home'],
 'RD-0032': ['Settles quickly', 'Stated', 'most pay back in a day or two, sometimes before the payer gets home'],
 'RD-0035': ['Settles quickly', 'Stated', 'shares sometimes arrive before the payer has paid'],
 'RD-0037': ['Stays open', 'Stated', 'the group says they will pay later'],
 'RD-0039': ['Stays open', 'Signalled', 'do not expect even friends to pay back immediately'],
 'RD-0040': ['Stays open', 'Signalled', 'friends are laid back and often pay later or not at all'],
 'RD-0042': ['Settles quickly', 'Stated', 'sometimes forgets to pay for a day or so'],
 'RD-0044': ['Settles quickly', 'Stated', 'at the end of the trip they send what they owe and repay the first time asked'],
 'RD-0049': ['Stays open', 'Stated', '60k of added expenses over three months, flatmates keep putting off settling'],
 'RD-0050': ['Settles quickly', 'Stated', 'settles as soon as the balance crosses 150 rupees'],
 'RD-0057': ['Stays open', 'Stated', 'a roommate has not repaid for weeks'],
 'RD-0059': ['Stays open', 'Stated', 'two close friends never gave the money back'],
 'RD-0061': ['Stays open', 'Signalled', "a roommate's friend repaid part of 2.5k and the rest is still owed"],
 'RD-0062': ['Settles quickly', 'Stated', 'a house of six settles by the end of each week'],
 'RD-0071': ['Settles quickly', 'Stated', 'people pay on the instant or within the agreed time'],
 'RD-0073': ['Stays open', 'Stated', 'colleagues have not paid for a week'],
 'RD-0074': ['Stays open', 'Signalled', 'colleagues pay only after their next salary, if at all'],
 'RD-0081': ['Stays open', 'Stated', 'debt of over 15k even with a ledger set up'],
 'RD-0086': ['Settles quickly', 'Signalled', 'in Germany you get a message minutes after lunch about what you owe'],
 'RD-0088': ['Stays open', 'Stated', 'was always chasing friends to be repaid'],
 'RD-0093': ['Stays open', 'Stated', 'a friend has stopped paying his share'],
 'RD-0096': ['Settles quickly', 'Stated', 'a friend paid two days later, after being reminded'],
 'RD-0100': ['Stays open', 'Stated', 'had to beg for his own money for amounts of 3 to 4 thousand'],
 'RD-0103': ['Stays open', 'Stated', 'two of four pay on the spot, the third never pays'],
 'RD-0105': ['Stays open', 'Stated', 'new friends did not pay even after the breakup was sent twice'],
 'RD-0106': ['Settles quickly', 'Stated', 'for big expenses everyone sends their share without being asked'],
 'RD-0107': ['Stays open', 'Stated', 'friends do not send their share even when asked'],
 'RD-0109': ['Settles quickly', 'Stated', 'sends own share right away or before the payer pays'],
 'RD-0112': ['Settles quickly', 'Stated', 'clears the share within a few days'],
 'RD-0114': ['Stays open', 'Stated', 'balances are added on the app but nobody pays up'],
 'RD-0115': ['Stays open', 'Stated', 'most take turns paying, a couple never did'],
 'RD-0124': ['Stays open', 'Signalled', 'most repay, some never pay their split'],
 'RD-0125': ['Stays open', 'Stated', 'flatmates owe about 60k and the writer does not ask'],
 'RD-0126': ['Stays open', 'Stated', 'three months after booking, no one has paid into the Splitwise'],
 'RD-0133': ['Settles quickly', 'Stated', 'settles up before the trip begins so the group starts at zero'],
 'RD-0134': ['Stays open', 'Stated', 'paid only the day before flying home'],
 'RD-0136': ['Stays open', 'Stated', 'one friend is slow to pay'],
 'RD-0140': ['Stays open', 'Stated', 'six housemates pay on time, one always puts it off and pays last minute or late'],
 'RD-0151': ['Stays open', 'Stated', 'a friend has not sent the money after the trip'],
 'RD-0156': ['Stays open', 'Stated', 'waited two weeks after a trip, paid a week after asking'],
 'RD-0157': ['Stays open', 'Stated', 'chased friends for months for a hotel share'],
 'RD-0161': ['Stays open', 'Stated', 'a coworker has owed a small amount for a month'],
 'RD-0162': ['Stays open', 'Stated', 'even friends need to be reminded several times'],
 'RD-0166': ['Settles quickly', 'Stated', 'sends the share right after booking for fixed bookings'],
 'RD-0178': ['Settles quickly', 'Stated', 'totals up and evens out in cash at the end of each day'],
 'YT-0015': ['Stays open', 'Stated', 'company reimbursement arrives a month later'],
 'YT-0026': ['Stays open', 'Stated', 'partners never settle, just keep paying for each other'],
 'YT-0027': ['Stays open', 'Stated', 'chooses not to settle, expects it to even out'],
 'YT-0028': ['Stays open', 'Stated', 'plans weekly, in practice every other week'],
 'YT-0044': ['Stays open', 'Stated', 'avoids confrontation and lets the bill go'],
 'YT-0050': ['Stays open', 'Stated', 'people never pay or intend to pay'],
 'YT-0089': ['Stays open', 'Stated', 'some friends never pay each other back'],
 'YT-0106': ['Stays open', 'Signalled', 'roommates who do not pay up'],
 'YT-0110': ['Stays open', 'Signalled', 'the person who paid has to chase the others'],
 'YT-0142': ['Stays open', 'Signalled', 'before payment apps, getting money back from friends was slow and hard'],
 'YT-0146': ['Settles quickly', 'Stated', 'the group pays the payer straight after leaving the restaurant'],
 'YT-0151': ['Settles quickly', 'Stated', 'friends and family pay straight after dinner'],
 'YT-0152': ['Stays open', 'Stated', 'friends agreed to pay back but were broke when it was time'],
 'YT-0155': ['Stays open', 'Stated', 'the payer was short and had to chase people down'],
 'YT-0156': ['Settles quickly', 'Stated', 'friends paid straight after the card was swiped']}
```

### Notebook code cell 10

```python
#@title Problem, theme and unmet-need rules  { display-mode: "form" }
"""Codebook for the Splitwise discovery analysis: phrase rules for themes, problems, unmet needs, alternatives, group types, settling methods,
and the round-trip between them. Rules are deterministic; matched text is then read and curated (see build_splitwise.py)."""
import re

I = re.I


def rx(p):
    return re.compile(p, I)


# ---------------------------------------------------------------------------------------------- issue codes (problems + praise)
ISSUE_RE = {
    # --- adding and recording (T1)
    "add_effort": rx(r"(?:too|so|very|really) (?:many|much) (?:taps|clicks|steps)|(?:tedious|cumbersome)\b[^.]{0,40}\b(?:add\w*|enter\w*|entr(?:y|ies)|expense\w*|record\w*|input\w*)|(?:add\w*|enter\w*|entr(?:y|ies)|expense\w*|record\w*|input\w*)\b[^.]{0,40}\b(?:tedious|cumbersome)|(?:add\w*|enter\w*|entr(?:y|ies))\b[^.]{0,30}\btakes? (?:too )?(?:long|forever|ages)|slow to (?:add|enter)|hard to (?:add|enter) (?:an? |the |my )?(?:non-group |new |single )?(?:expense|bill|entry|transaction|amount)|lot of (?:steps|typing|work)|quick(?:ly)? add|faster way to add|adding (?:expenses?|bills?) (?:is|was|takes)|bulk add|copy (?:an )?expense|duplicate expense"),
    "split_rules": rx(r"unequal|uneven|percent(?:age)?s?\b|by shares|(?:set|change|custom|different|specify|enter|adjust)\w* (?:the )?shares?\b|exact amounts?|custom split|\bratio\b|split (?:between|among) (?:only|specific|some|selected)|not (?:everyone|all)\b[^.]{0,20}(?:participat\w*|involved|part of|there|share)|exclud\w+ (?:a |some |specific )?(?:member|person|people)|specific (?:people|members|persons)|different (?:amounts|shares)|itemi[sz]e|per[- ]item"),
    "receipt_itemise": rx(r"(?:scan\w*|photo|picture|pic|upload\w*|attach\w*|itemi[sz]\w*|split\w*)\b[^.]{0,25}\breceipts?\b|\breceipts?\b[^.]{0,25}(?:scan\w*|photo|picture|itemi[sz]\w*|ocr|split\w*|attach\w*|upload\w*)|scan(?:ner|ning)?\b|\bocr\b|photo of (?:the )?bill|itemi[sz]ed? (?:bill|split|receipt)|bill splitting|receipts? (?:feature|scanning)"),
    "currency": rx(r"currenc|exchange rate|\bforeign (?:currency|exchange|money)|multi[- ]currency|\b(?:usd|inr|eur|gbp)\b|\beuros?\b|convert\w* (?:the )?(?:amounts?|currenc\w+|to)"),
    "non_user_friction": rx(r"(?:friends?|others?|everyone|they|he|she|people) (?:who )?(?:do(?:n.t| not)|doesn.t|does not|didn.t) (?:have|use|want|install)|not (?:on|using) (?:the )?(?:app|splitwise)|non[- ]?users?|invite (?:friends?|them|people|others?|via|by|through)|must (?:install|sign|register|download|have)|(?:everyone|all|each) (?:has|have|needs?) to (?:install|sign|download|have|use|join|register)|force(?:d|s)? (?:them|everyone|friends) to|without (?:an? )?(?:account|the app|signing)|sign[- ]?up (?:to|for|is|required)|ask (?:them|everyone|friends) to (?:install|download|sign|join)"),
    "caps_paywall": rx(r"\b3 (?:expenses?|entries|transactions)|three (?:expenses?|entries|transactions)|(?:daily|per[- ]day) limit|limit(?:ed|s|ing)?\b[^.]{0,40}\b(?:expenses?|entries|per day|a day|daily)|paywall|pro (?:version|tier|plan|subscription)|splitwise pro|subscription|premium|paid (?:version|tier|plan)|(?:\d+|five|ten) (?:bucks|dollars|rs|₹)\b|\bads?\b|advert"),
    "multi_group": rx(r"multiple groups|many groups|same (?:people|friends)|different groups|across groups|one[- ]on[- ]one|non[- ]?group|outside (?:a )?group|friends? (?:list|tab)|\bpersonal expenses?\b|my own expenses"),
    # --- balances and trust (T2)
    "balance_wrong": rx(r"wrong (?:amount|total|balance|calculations?|numbers?|person|value|info\w*|sum|figures?|math|split)|(?:calculations?|totals?|balances?|amounts?|numbers?|math|sums?) (?:is|are|was|were|go|goes|went|come|comes|came|show\w*|look\w*|appear\w*)\b[^.]{0,14}wrong|\bwrongly\b|incorrect|not accurate|inaccura\w+|doesn.t (?:add up|match|calculate)|(?:don.t|doesn.t|didn.t|not) (?:divide|split|calculate|show|add)\b[^.]{0,30}\b(?:correct|right|properly|accurately)|rounding|round(?:ed)? (?:off|up|down)|discrepanc\w+|off by|miscalculat\w+|error in|balance (?:is|was|shows?|showed) (?:wrong|off)|sums? that didn.t"),
    "sync_issue": rx(r"sync|offline|no internet|duplicate[sd]?\b|disappear\w*|vanish\w*|missing expenses?|lost (?:my )?(?:data|expenses?|groups?)|not (?:updat|load|refresh)\w*|fail(?:s|ed|ing)? to (?:load|save|add|update|sync)|(?<!no )(?<!any )(?<!without )(?:crash\w*|bug(?:gy|s)?\b|glitch\w*)|freez\w+"),
    "edit_control": rx(r"(?:any ?one|everyone|anybody|other members?|group members?) (?:can|could) (?:edit|delete|change|modify|remove)|edit(?:ed|ing)? (?:or|and) delet\w+|delet(?:e|ed|ing) (?:an? |my |the |someone|others?)(?:expenses?|entr\w+)|permission|admin(?:s|istrator)?\b|approval|approve|privacy|audit|history|(?:edit|change) log|who (?:edited|changed|deleted|added)|trail|restore|undo|undelete|recover"),
    "simplify_confusion": rx(r"simplif\w+ (?:group )?(?:debts?|settl\w+|payments?|balances?)|debt simplif\w+|simplified (?:debts?|settl\w+|payments?|balances?)|minimi[sz]e (?:the )?(?:transactions?|payments?)|fewer (?:transactions?|payments?)|(?:pay|owe)s? (?:to )?(?:someone|a person) (?:i|you|we) (?:never|didn.t|don.t|did not)|owe (?:money )?to (?:someone|a person|people) (?:i|you) (?:never|didn.t|don.t|have not)|(?:cross|circular) (?:debt|payment)|settle(?:s|d)? (?:with|to) (?:the )?wrong|confus\w+[^.]{0,40}\b(?:balances?|debts?|owe\w*|amounts?|settle\w*|who pays)|(?:balances?|debts?|owe\w*|settle\w*)\b[^.]{0,40}confus\w+"),
    "dispute_fairness": rx(r"dispute|argu(?:e|ment|ments|ing)|fight\w*|conflict|quarrel|trust|transparen\w+|fair(?:ly|ness)?\b|accountab\w+|proof|evidence|cheat\w*|\bmisunderstand\w*|blame|resent\w*|tension|disagree\w*"),
    "group_overview": rx(r"who owes (?:whom|who|what)|overview|dashboard|summary|total (?:owed|balance|spent|due)|net balance|(?:group|overall) balance|clear(?:er|ly)? (?:view|picture|breakdown)|breakdown|see (?:at a glance|all|everything)|at a glance|activity (?:feed|page|log)|statistics|insights?|\bgraphs?\b|charts?"),
    # --- settling (T3)
    "settle_flow": rx(r"settle(?:d|s|ing|ment|ments)?[- ]?(?:up|it|all|with|the|a|an|only|partial\w*|process|button|option|feature|flow)?|record(?:ing|ed)? (?:a )?(?:payment|cash)|mark(?:ed|ing)? (?:as )?(?:paid|settled)|partial (?:payment|settle\w+)|part[- ]payment|pay(?:ing)? (?:in )?(?:parts|instalments|installments)|clear(?:ing)? (?:the )?(?:balance|dues?|debts?|all)"),
    "upi_gap": rx(r"\bupi\b|google ?pay|\bgpay\b|phone ?pe\b|paytm|bhim|razorpay|\bpaypal\b|venmo|zelle|cash ?app|bank transfer|\bneft\b|\bimps\b|direct(?:ly)? (?:from|through|in|via|within) (?:the )?app|pay (?:inside|within|from|through|via|using|in) (?:the )?(?:app|splitwise)|in[- ]app (?:payment|pay|settle\w*)|integrat\w+ (?:with )?(?:payment|upi|bank)|payment (?:options?|methods?|integration|gateway|link)"),
    "settle_bug": rx(r"(?:auto(?:matically)?|automatic|randomly|suddenly) (?:settled|marked|cleared|removed|deleted|reset)|(?:settle|payment)s? (?:didn.t|did not|doesn.t|does not|won.t|isn.t|not) (?:work|go through|show|reflect|register|record|appear|update)|can.?t (?:settle|undo|cancel|delete|reverse|edit) (?:a |the |my )?(?:settle\w*|payment)|(?:reappear\w*|came back|restored|reverted)|still (?:shows?|showing|showed)\b[^.]{0,30}\b(?:owe|balance|amount|debt|unsettled)|(?:settled|paid)\b[^.]{0,30}\b(?:still|but|yet) (?:shows?|showing|appear\w*|owe)|after (?:settl\w+|paying)[^.]{0,40}(?:still|again)|splitwise pay\b[^.]{0,60}\b(?:slow|days|delay\w*|lock\w*|held|hold|not|n.t|never|fail\w*|stuck|pending|wait\w*)|(?:slow|days|delay\w*|lock\w*|held|stuck|pending|wait\w*)\b[^.]{0,40}splitwise pay"),
    "confirm_settle": rx(r"(?:accept|reject|confirm\w*|approv\w*|acknowledg\w+|verify|verif\w+)\b[^.]{0,40}\b(?:payment|settle\w*|paid|receiv\w+)|(?:payment|settle\w*|receipt)\b[^.]{0,40}\b(?:accept|reject|confirm\w*|approv\w*|acknowledg\w+)|(?:receiver|recipient|payee|person receiving)|proof of payment|payment (?:proof|status)|not (?:received|get(?:ting)? (?:the )?money)"),
    # --- chasing and awkwardness (T4)
    "reminder_request": rx(r"remind\w*|nudg\w+|notif\w+|alert(?:s|ed)?\b|\bping(?:ed|s)?\b|follow[- ]?up|automatic(?:ally)? (?:message|send|text|email|whatsapp)|(?:send|sent|sending)\b[^.]{0,30}\b(?:message|msg|text|whatsapp|email|sms)|(?:request|ask for|demand)\b[^.]{0,20}\b(?:money|payment|amount)|payment request|due date|deadline"),
    "awkward_ask": rx(r"(?:awkward\w*|embarrass\w*|uncomfortable)\b[^.]{0,40}\b(?:ask\w*|remind\w*|chas\w+|collect\w*|money|owe[sd]?\b|pay(?:ing)? (?:me |us |them )?back|request\w*|conversation\w*|talk\w*)|(?:ask\w*|remind\w*|chas\w+|collect\w*|money|owe[sd]?\b|pay(?:ing)? back)\b[^.]{0,40}\b(?:awkward\w*|embarrass\w*|uncomfortable)|(?:rude|shy|hesitat\w+|reluctan\w+|feel(?:s|ing)? bad|bad to|guilty|petty|cheap|stingy|greedy)\b[^.]{0,30}\b(?:ask\w*|remind\w*|chas\w+|request\w*|money|payment)|(?:ask\w*|remind\w*|chas\w+|request\w*)\b[^.]{0,25}\b(?:money|payment|them to pay|him to pay|her to pay|to pay)[^.]{0,30}\b(?:awkward|rude|uncomfortable|embarrass\w*|bad|spoil|ruin|hurt|damage|strain)|spoil\w* (?:the )?(?:relation\w*|friendship|mood)|ruin\w* (?:the )?(?:relation\w*|friendship|mood|vibe)|\bnag(?:ging|ged|s)?\b|chas(?:e|ing|ed) (?:them|him|her|friends?|people|money|payments?)|hate (?:asking|chasing|reminding)|don.t like (?:asking|to ask)|money talk|talk(?:ing)? about money|discuss(?:ing)? money"),
    "slow_payer": rx(r"slow payers?|late payers?|\bfreeload\w*|deadbeat|free[- ]?rid\w+|never (?:pay|paid) (?:me |us )?back|don.t pay (?:me |us )?back|not paying (?:me |us )?back|forget\w* (?:to )?pay\b|haven.t paid (?:me|us)|hasn.t paid|(?:people|friends?|roommates?|flatmates?|someone|colleagues?)\b[^.]{0,20}\b(?:never|don.t|doesn.t|won.t|didn.t|forget|forgot|refus\w+)\b[^.]{0,12}\b(?:pay|settle|repay)\b(?!\s+(?:for\s+)?(?:\$|pro\b|premium|subscription|the app|a monthly))"),
    # --- praise
    "pos_clarity": rx(r"(?:keeps?|keep|helps? (?:me|us|to)? ?(?:to )?keep|helps? (?:me|us)? ?(?:to )?track|tracks?|tracking|track of|trac(?:k)?ing)\b[^.]{0,40}\b(?:expenses?|spending|who owes|owes?|balances?|bills?|money|costs?)|who owes (?:whom|who|what|me)|(?:know|see|clear|knowing|seeing)\b[^.]{0,25}\b(?:who owes|how much|who paid|what (?:i|we) owe|balance)|organi[sz]ed|organi[sz]e (?:the )?(?:expenses?|bills?)|no (?:more )?(?:confusion|calculat\w+|maths?|mental math|headache)|calculat\w+ for (?:us|you|me)|does (?:all )?the (?:math|maths|calculation|work)"),
    "pos_fewer_arguments": rx(r"no (?:more )?(?:arguments?|fights?|awkward\w*|disputes?|conflicts?|tension|misunderstandings?|drama|hassle|hassles|stress)|avoid\w* (?:arguments?|fights?|awkward\w*|disputes?|conflicts?|tension|misunderstandings?|drama)|(?:saves?|saved|saving|prevents?) (?:us |me )?(?:from )?(?:any |the )?(?:arguments?|fights?|awkward\w*|disputes?|conflicts?|tension|hassle|stress|drama)|stress[- ]free|maintaining the peace|peacemaker|take(?:s)? the (?:awkwardness|stress|pain)|(?:without|no) (?:the )?(?:awkward\w*|arguments?|fuss|pain|stress)|stopped us from arguing"),
    "pos_easy": rx(r"easy to (?:use|split|add|track|understand|manage)|(?:very |super |so |really )?(?:easy|simple|convenient|handy|smooth|intuitive|user[- ]friendly|seamless|effortless|painless)\b|life[- ]?saver|godsend|must[- ]have|best (?:app|way)|love (?:this|the) app|great app|excellent|awesome|amazing|fantastic|brilliant|perfect|(?:highly|strongly|definitely|totally|would|will|do) recommend"),
    "pos_settle_easy": rx(r"(?:easy|simple|quick|convenient|smooth|painless|effortless|nice|great|good|handy)\b[^.]{0,30}\b(?:to )?(?:settle|pay back|payback|clear (?:dues|the balance)|squar\w+ up|settling)|settl\w+ (?:is|was|became|made)\b[^.]{0,20}\b(?:easy|simple|quick|smooth|painless|effortless|a breeze)|settle(?:s|d)? up (?:easily|quickly|instantly|smoothly)|(?:makes?|made|helps?|helped) (?:it )?(?:easy|easier|simple|simpler) to (?:settle|pay|square|clear)|end of (?:the )?(?:trip|month|week)[^.]{0,30}settl\w+|settl\w+[^.]{0,30}end of (?:the )?(?:trip|month|week)"),
}
ISSUE_RE = {k: v for k, v in ISSUE_RE.items()}

NEG_ISSUES = [k for k in ISSUE_RE if not k.startswith("pos_")]
# issue code -> theme
THEMES = {
    "T1": ("Adding and recording expenses", ["add_effort", "split_rules", "receipt_itemise", "currency", "non_user_friction", "caps_paywall", "multi_group"]),
    "T2": ("Trusting the balance", ["balance_wrong", "sync_issue", "edit_control", "simplify_confusion", "dispute_fairness", "group_overview"]),
    "T3": ("Settling up in practice", ["settle_flow", "upi_gap", "settle_bug", "confirm_settle"]),
    "T4": ("Chasing, reminders and awkwardness", ["reminder_request", "awkward_ask", "slow_payer"]),
    "T5": ("What already works", ["pos_clarity", "pos_fewer_arguments", "pos_easy", "pos_settle_easy"]),
}

# These codes only count as a *problem* when the review is not praising them (e.g. "settle up" in a sentence of praise). Where a code is a topic
# word (settle_flow, upi_gap, group_overview, dispute_fairness, reminder_request, slow_payer), it marks that the review talks about the topic,
# and the sentiment tells whether it is a problem or praise. Subtheme counts therefore say "reviews that talk about", with negative share shown.

# ---------------------------------------------------------------------------------------------- unmet needs
NEED_RE = {
    "Reminders or follow-up on unpaid balances": rx(r"(?:send|sending|sent|set|setting|add|auto\w*|schedule\w*|custom|push|email|whatsapp|sms|gentle|friendly|polite|payment|repeat\w*|weekly|monthly|daily|periodic\w*|default) (?:\w+ ){0,2}reminders?\b|reminders? (?:\w+ ){0,3}(?:pay|settle|owe|due|pending|unpaid|everyone|all|friend|member|group|whatsapp|message|sms|text|email|button|feature|option)|\bremind (?:them|him|her|friends?|people|everyone|members?|others?)\b|(?:no|without|lack of|missing|need|want|feature for) (?:a |an |the |any )?(?:\w+ ){0,2}reminders?\b|nudg\w+|follow[- ]?up|automatic(?:ally)? (?:message|send|text|email|whatsapp)|(?:send|sent|sending) (?:a )?(?:message|msg|text|whatsapp|email|sms|request)|payment request|request (?:money|payment|the money)|due date|auto[- ]?(?:charge|debit|pay)"),
    "Pay inside the app with UPI or local payment methods": rx(r"\bupi\b|google ?pay|\bgpay\b|phone ?pe\b|paytm|bhim|(?:more|other|local|indian|additional|different|multiple) payment (?:options?|methods?|modes?)|payment (?:options?|methods?|integration|gateway|link)|(?:pay|settle) (?:directly )?(?:in|inside|within|from|through|via|using) (?:the )?(?:app|splitwise)|in[- ]app (?:payment|pay|settle\w*)|integrat\w+ (?:with )?(?:payment|upi|bank|wallet)|\bneft\b|\bimps\b|(?:add|include|support|integrate|allow|enable)\w* (?:\w+ ){0,3}(?:paypal|venmo|zelle|cash ?app|bank transfer)|(?:paypal|venmo|zelle|cash ?app) (?:option|integration|support|payment|link)s?|(?:only|just) (?:\w+ )?(?:paypal|venmo)"),
    "Receiver can confirm or reject a payment": rx(r"(?:accept|reject|confirm\w*|approv\w*|acknowledg\w+|verif\w+)\b[^.]{0,40}\b(?:payment|settle\w*|paid|receiv(?:e|ed|er|ing) (?:the )?(?:payment|amount|money|settle\w*))|(?:payment|settle\w*|settle up)\b[^.]{0,40}\b(?:accept|reject|confirm\w*|approv\w*|acknowledg\w+)|(?:receiver|recipient|payee|lender)\b[^.]{0,40}\b(?:accept|reject|confirm\w*|approv\w*|permission|verify)|(?:without|no) (?:my |the )?(?:confirmation|approval|consent|acknowledg\w+)|proof of payment|payment proof"),
    "Part payments and per-expense settling": rx(r"\bpartial(?!ly\b)\w*(?! purpose)|\bpartially paid|part[- ]?pay\w*|(?:pay|settle)\w* (?:in )?(?:parts|instalments?|installments?|pieces)|(?:settle|clear|pay|mark)\w* (?:up )?(?:\w+ ){0,2}(?:individual|specific|selected|single|separate|each|one by one|only (?:the |some )?|just (?:the |some )?)\s?(?:\w+ )?(?:expenses?|bills?|items?|entries|transactions?|activit\w+)|mark (?:an? )?(?:single |one )?(?:expense|bill|entry) (?:as )?(?:paid|settled)"),
    "Control over who can edit or delete expenses": rx(r"(?:any ?one|everyone|anybody|other members?|group members?|members?|someone|somebody|others?|friends?) (?:can|could|may|should not be able to|shouldn.t be able to|is able to|are able to) (?:edit|delete|change|modify|remove)|(?:permission|approval|consent|confirmation)s? (?:system|to (?:edit|delete|add|change)|before|from (?:the )?(?:admin|creator|owner|group))|(?:edit|delete|remove)\w* (?:\w+ ){0,4}(?:without|with(?:out)? (?:my|the|any)) (?:my |the |any )?(?:permission|approval|consent|knowledge|confirmation)|require (?:an )?approval|group admin|admin (?:control|option|role|rights?|power|feature|setting)s?|(?:edit|change) (?:log|history)|history of (?:edit|change)|who (?:edited|changed|deleted)|lock(?:ed|ing)? (?:the )?(?:group|expenses?|balance|receipts?)|undelete|restore (?:a |the |my )?(?:deleted|expenses?|group)"),
    "Balances that stay accurate and in sync": rx(r"(?<!contact )(?<!gmail )(?<!email )\bsyn(?:c|ch)\w*|offline|no internet|wrong (?:amount|balance|total|share|calculation|number|figure|sum|split)s?|(?:balances?|amounts?|totals?|shares?|calculations?|sums?|numbers?) (?:\w+ ){0,3}(?:wrong|incorrect|inaccurate|off|different)|incorrect|inaccura\w+|mismatch|doesn.t (?:add up|match)|rounding|discrepanc\w+|miscalculat\w+|duplicate[sd]? (?:expenses?|entr\w+|addition|transactions?)|duplicate addition|disappear\w*|vanish\w*|(?:auto(?:matically)?|randomly|suddenly) (?:settled|cleared|removed|deleted)|reappear\w*"),
    "Flexible splits: shares, percentages, items, exclusions": rx(r"unequal|uneven|percent(?:age)?s?\b|(?:split|splitting|divide|dividing) (?:\w+ ){0,2}(?:by|in|into) shares|by shares|\bshares?\b[^.]{0,20}\b(?:option|feature|split)|exact amount|custom (?:split|amount)|\bratio\b|itemi[sz]\w+|per[- ]item|\bocr\b|line items?|(?:split|divide|share) (?:\w+ ){0,3}(?:between|among|with) (?:only|just|specific|some|selected)|(?:exclude|exclusion|opt out)\w* (?:\w+ ){0,3}(?:member|person|people|someone|expense|split)|(?:member|person|people|someone) (?:\w+ ){0,3}(?:exclude|opt out)|adjust(?:ment)? (?:the |a |an )?(?:\w+ ){0,2}(?:split|portion|share|amount)|(?:split|divide) (?:the )?(?:bill|expense)s? (?:by|according)|scan(?:ning)? (?:\w+ ){0,2}(?:receipt|bill)"),
    "Include people who do not use the app": rx(r"non[- ]?users?|(?:friends?|others?|everyone|they|he|she|people|members?) (?:who )?(?:do(?:n.t| not)|doesn.t|does not|didn.t) (?:have (?!to\b|an?\b|the\b|any\b)|use|want (?!to\b|you\b)|install|sign)|not (?:on|using) (?:the )?(?:app|splitwise)|invit\w+ (?:every|all|each|people|friends|members|someone|users?)|(?:have|had|must|need|force\w*|required|without) (?:to )?(?:\w+ ){0,2}invit\w+|sms invites?|invite (?:text|message|sms|email|link)s?|must (?:install|register|download|sign)|(?:everyone|all|each) (?:has|have|needs?) to (?:install|sign|download|have|use|join|register)|without (?:an? )?(?:account|the app|signing)|sign[- ]?up (?:to|for|is|required)"),
    "Free use for regular groups (no daily cap)": rx(r"\b3 (?:expenses?|entries|transactions)|three (?:expenses?|entries|transactions)|(?:daily|per[- ]day) (?:limit|cap)|limit(?:ed|s|ing)?\b[^.]{0,40}\b(?:expenses?|entries|per day|a day|daily)|paywall|pro (?:version|tier|plan|subscription)|splitwise pro|subscription|premium|paid (?:version|tier|plan)|(?:one[- ]time|lifetime|one off|one-off) (?:fee|payment|purchase)|too expensive|pricing|\bads?\b|advert"),
    "Several currencies on one trip": rx(r"currenc|exchange rate|foreign|dollars?|euros?|convert|multi[- ]currency"),
    "Recurring bills and shared subscriptions": rx(r"recurring (?:expenses?|bills?|rent|entr\w+|transactions?|charges?|costs?|items?|reminders?|payments? (?:for|of) (?:rent|bills?))|repeat(?:ing)? (?:expense|bill|payment|entry|transaction)|(?:monthly|weekly) (?:bills?|recurring)|auto[- ]?(?:add|fill|post)|(?:schedule|scheduled|template)s? (?:expense|bill|payment|entr)|standing (?:order|expense)|set(?:ting)? up (?:monthly|weekly)|scheduled payments?"),
    "A clearer group view of who owes whom": rx(r"(?:visual\w*|explain\w*|show\w*|see|understand\w*) (?:\w+ ){0,4}simplif\w+|simplif\w+ (?:view|display|summary|breakdown|explanation|log)|minimi[sz]e|fewer (?:transactions?|payments?)|who owes (?:whom|who|what)|overview|dashboard|net balance|at a glance|(?:group|overall|total) (?:balance|owed|spent)|(?:clear(?:er)?|better) (?:view|picture|breakdown|display|summary)|breakdown|cross[- ]?group|across groups|consolidat\w+|close (?:a |the )?group|archive|final (?:summary|closure)"),
    "Export, reports and personal expense tracking": rx(r"\bexport\w*|\bcsv\b|(?:pdf|excel|spreadsheet|csv) (?:export|report|file|download|statement|format|summary)|(?:export|download|get|generate)\w* (?:\w+ ){0,2}(?:pdf|excel|spreadsheet|report|statement)|reports? (?:feature|option|per|of|by|view|section)|(?:monthly|yearly|annual) (?:report|statement|summary)|personal (?:expense|budget|finance)|(?:budget(?:ing)?|categor(?:y|ies)) (?:feature|option|tracking|report|view|wise|filter)|(?:add|need|want|no|lack|without|missing|wish|include)\w* (?:\w+ ){0,4}(?:search|filter|budget\w*|categor(?:y|ies)|tags?)\b|(?:search|filter)(?:s|ing)? (?:option|function|feature|bar|expenses?|by|for)"),
    "A less awkward way to ask for money": rx(r"(?:awkward\w*|embarrass\w*|uncomfortable)\b[^.]{0,60}\b(?:ask\w*|remind\w*|chas\w+|collect\w*|money|owe\w*|debts?|pay\w*|request\w*|conversations?|talk\w*)|(?:ask\w*|remind\w*|chas\w+|collect\w*|money|owe\w*|debts?|pay back|conversations?|talk\w*)\b[^.]{0,60}\b(?:awkward\w*|embarrass\w*|uncomfortable)|(?:rude|shy|hesitat\w+|reluctan\w+|feel(?:s|ing)? bad|guilty|petty|cheap|stingy)\b[^.]{0,30}\b(?:ask\w*|remind\w*|chas\w+|request\w*|money|payment)|(?:ask\w*|remind\w*|chas\w+|request\w*)\b[^.]{0,25}\b(?:money|payment|to pay)[^.]{0,30}\b(?:awkward|rude|uncomfortable|embarrass\w*|bad|spoil|ruin|hurt)|spoil\w* (?:the )?(?:relation\w*|friendship)|ruin\w* (?:the )?(?:relation\w*|friendship)|\bnag(?:ging|ged|s)?\b|chas(?:e|ing|ed) (?:them|him|her|friends?|people|money)|hate (?:asking|chasing|reminding)|don.t like (?:asking|to ask)|(?:polite|gentle|soft|friendly) (?:reminder|message|way|nudge)|anonymous\w*"),
}

# a need only counts when the review asks for something or complains (not when it only praises the topic)
REQUEST_RE = rx(r"\bshould\b|would be (?:nice|great|good|better|useful|helpful|perfect|awesome|amazing|ideal)|\bwish\b|\bneeds?\b|\bplease\b|\bpls\b|\bplz\b|\badd\b|\bmissing\b|\black(?:s|ing)?\b|no (?:option|way|feature|setting|support)|(?:can.?t|cannot|can not|couldn.?t|unable to|not able to|won.?t let|doesn.?t (?:let|allow|have|support|show|work)|don.?t (?:let|allow|have|support)|isn.?t (?:possible|available|supported)|not (?:possible|available|supported|working|allowed))|\bwhy (?:can.?t|isn.?t|doesn.?t|don.?t|is there no|no)\b|\bhope\b|\bsuggest\w*|\brequest\w*|\bhope\b|\bwould love\b|\blove to (?:see|have)\b|\bfix\b|\bimprove\w*|\bannoying\b|\bfrustrat\w+|\bdisappoint\w+|\bnot (?:good|great|working|useful|helpful)\b|\bproblem\b|\bissue\b|\bhate\b|\bworst\b|\bterrible\b|\bconfus\w+")

# ---------------------------------------------------------------------------------------------- alternatives (what people use instead or next to Splitwise)
ALT_RE = {
    "Other splitting apps (Splid, Tricount, Settle Up, Splitkaro and similar)": rx(r"tricount|\bsplid\b|(?-i:Settle ?[Uu]p app|SettleUp|Settle Up\b(?! (?:the|all|my|with|your|for|at|every|each|when|after|before)))|splitkaro|splito\b|spliit|splitser|splitpay|splitwiser|\bsplitr\b|billsplit|\bbillr\b|splitmint|\bwalnut\b|okcredit|khatabook|spendee|clear ?split|trip ?splitter|\bsplittr\b|\bpaymate\b|\bsplitit\b"),
    "Payment apps (UPI, Google Pay, PhonePe, Paytm, PayPal, Venmo, bank transfer)": rx(r"google ?pay|\bgpay\b|phone ?pe\b|paytm|bhim|\bupi\b|paypal|venmo|zelle|cash ?app|\bsplit\b[^.]{0,20}\b(?:in|on|with|using) (?:gpay|google pay|phonepe|paytm)|(?:gpay|google pay|phonepe|paytm)[^.]{0,30}\bsplit"),
    "Spreadsheets, notes and chat groups (Excel, Sheets, WhatsApp)": rx(r"\bexcel\b|spreadsheets?|google (?:sheets?|docs)|whatsapp|notes? app|notepad|pen and paper|(?:phone |manual )?calculator|group chat|telegram|remember(?:ing)? (?:who|what)"),
    "Cash and settling on the spot, or one person fronting everything": rx(r"(?:in|with|pay\w*|paid|settle\w*|hand\w*|using|by) cash\b|cash (?:payments?|transactions?|settle\w*|in hand|only)|face to face|on the spot|then and there|there and then|(?:one person|someone|i|he|she) (?:pays?|paid|covers?|covered|fronts?|fronted) (?:for )?(?:everything|everyone|all|the whole)|(?:take|took|taking) turns|whose (?:turn|round)"),
}
ALT_WHY = {
    "cheaper / free": rx(r"free|cheap\w*|no (?:cost|fee|subscription|limit|ads?)|unlimited|without (?:a )?(?:limit|ads?|subscription)|no ads"),
    "simpler / faster": rx(r"simpl\w+|easy|easier|quick\w*|fast\w*|less (?:clutter|hassle|steps)|clean\w*|lightweight"),
    "works without everyone installing": rx(r"no (?:sign|login|account|install|registration)|without (?:sign|login|account|install|registration)|no need (?:to|for) (?:sign|log|install|register)|(?:friends?|everyone|others) (?:don.t|do not|doesn.t) (?:need|have) (?:to )?(?:install|the app|sign)"),
    "pays in-app": rx(r"pay (?:in|inside|within|from|through|via|using)|in[- ]app (?:payment|pay)|\bupi\b|payment (?:options?|integration|link)"),
    "better features": rx(r"features?|currenc\w+|itemi[sz]\w+|receipt|offline|web|export|ocr|scan\w*|better"),
}

# ---------------------------------------------------------------------------------------------- group types, settling methods, expense types
GROUP_RE = {
    "Trips and holidays": rx(r"\btrips?\b|travel\w*|vacation\w*|holiday\w*|\btours?\b|getaway|weekend (?:away|trip)|road ?trip|backpack\w*|hostel|airbnb|\bgoa\b|manali|ladakh|hotel|flight|cruise|camping|trek\w*|bachelor\w*|bachelorette|wedding|honeymoon"),
    "Flatmates and shared homes": rx(r"flat ?mates?|room ?mates?|house ?mates?|house ?sharing|shared (?:house|housing|flat|apartment|home|room|accommodation)|\brent\b|\bpg\b|hostel|dorm\w*|landlord|utilit\w+|electricity|wifi|internet bill|groceries|grocery|household|tenant\w*|apartment|\bflat\b"),
    "Couples and partners": rx(r"\bpartners?\b|\bwife\b|\bhusband\b|girlfriend|boyfriend|spouse|(?-i:\bSO\b)|significant other|fianc\w+|\bhubby\b|\bbf\b|\bgf\b|\bcouples?\b(?! of)|my (?:other )?half|better half|\bmarried\b|newlywed"),
    "Colleagues and office groups": rx(r"colleagues?|co-?workers?|\boffice\b|work (?:friends?|lunch|mates?|team|group|outing|trip)|team (?:lunch|dinner|outing|party|trip|members?)|(?:with|my|our) (?:the |my |our )?team\b|lunch (?:group|bill|club)|canteen|corporate|at work"),
    "Family": rx(r"\bfamily\b|\bfamilies\b|\bparents?\b|siblings?|\bbrothers?\b|\bsisters?\b|\bmom\b|\bdad\b|\bmother\b|\bfather\b|in-?laws?|cousins?|\bkids?\b|children|grand(?:ma|pa|mother|father|parents?)"),
    "Friends (general)": rx(r"\bfriends?\b|buddy|buddies|\bpals?\b|\bguys\b|\bgang\b|\bcrew\b|\bparty\b|dinner|\bouting|hang ?out|night out|\bdrinks?\b|\bpubs?\b|\bbars?\b|\bmovies?\b"),
}
SETTLE_RE = {
    "UPI and Indian payment apps": rx(r"\bupi\b|google ?pay|\bgpay\b|phone ?pe\b|paytm|bhim|amazon pay|\bpaisa\b"),
    "PayPal, Venmo and international apps": rx(r"paypal|venmo|zelle|cash ?app|\bwise\b|revolut|apple pay"),
    "Cash": rx(r"\bcash\b|in person|hand(?:ed)? (?:over|it)"),
    "Bank transfer": rx(r"bank transfer|\bneft\b|\bimps\b|bank account|direct deposit|wire transfer|\bsepa\b|\bach\b"),
    "Recorded as paid in the app": rx(r"record(?:ing|ed)? (?:a )?(?:payment|cash)|mark(?:ed|ing)? (?:as )?(?:paid|settled)|settle(?:d)? (?:up )?(?:in|inside|within|on) (?:the )?(?:app|splitwise)|splitwise pay|settle up (?:button|option|feature)|\bsettle ?up\b"),
}
EXPENSE_RE = {
    "Rent, bills and groceries": rx(r"\brent\b|utilit\w+|electricity|wifi|internet bill|groceries|grocery|household|gas bill|water bill|maid|cook\b|cleaning|furniture"),
    "Meals, drinks and outings": rx(r"dinners?|lunch\w*|breakfast|meals?|restaurants?|\bcafes?\b|coffee|\bdrinks?\b|\bpubs?\b|\bbars?\b|\bmovies?\b|party|parties|takeaway|pizza|zomato|swiggy|\bfood\b|\btab\b|\bbill\b"),
    "Travel, stays and transport": rx(r"\btrips?\b|cab\b|uber|\bola\b|taxi|fuel|petrol|diesel|flight|train|\bbus\b|hotel|airbnb|stay\b|hostel|car hire|rental|tickets?|toll"),
    "Gifts, events and one-off buys": rx(r"gifts?|present|wedding|birthday|surprise|farewell|event|celebrat\w+|\bpooling\b|pool(?:ed)? (?:money|funds)|contribut\w+|collect\w* money|whip[- ]?round"),
}
SIZE_RE = {
    "Two people": rx(r"\b(?:just |only )?(?:2|two) (?:of us|people|persons|friends|members)|between (?:the )?two|\bcouple\b|(?:me|i) and (?:my )?(?:partner|wife|husband|girlfriend|boyfriend|friend|roommate|flatmate|sister|brother)"),
    "Three to six people": rx(r"\b(?:3|4|5|6|three|four|five|six) (?:of us|people|persons|friends|members|guys|flatmates|roommates)|group of (?:3|4|5|6|three|four|five|six)\b"),
    "Seven or more": rx(r"\b(?:7|8|9|1\d|2\d|seven|eight|nine|ten|twelve|twenty) (?:of us|people|persons|friends|members|guys|flatmates|roommates)|group of (?:7|8|9|1\d|2\d|seven|eight|nine|ten|twelve|twenty)\b|large(?:r)? groups?|big groups?|many (?:people|friends|members)|lots? of (?:people|friends|members)"),
}

# ---------------------------------------------------------------------------------------------- settle-speed signals (first-person / general statements)
OPEN_RE = rx(r"(?:months?|weeks?|years?|ages|long time|forever)\b[^.]{0,50}\b(?:owe\w*|unpaid|pending|outstanding|not paid|haven.t paid|hasn.t paid|didn.t pay|never paid|still)|(?:never|doesn.t|don.t|won.t|didn.t|refuses? to|forgets?|forgot to|fail\w* to)\s+(?:pay|settle|repay|return|reimburse)\w*|(?:owe\w*|owing|unpaid|pending|outstanding|dues?)\b[^.]{0,40}\b(?:months?|weeks?|years?|since|ages|forever)|(?:friends?|people|members?|everyone|flatmates?|roommates?|colleagues?) (?:who )?(?:don.t|never|won.t|forget|fail|refuse)\b[^.]{0,15}\b(?:pay|settle|return)|don.t pay (?:me )?back|not paying (?:me )?back|chas\w+ (?:friends|people|them|him|her|money|payments?)|still (?:owes?|owing|haven.t paid|hasn.t paid|pending|unpaid|outstanding)|pending (?:balance|amount|dues?|payments?|settlements?)")
FAST_RE = rx(r"(?:settl\w+|pay\w*|paid|clear\w*|square\w*)\b[^.]{0,40}\b(?:immediately|right away|instantly|same day|straight away|quickly|promptly|then and there|on the spot|at the end of (?:the|each|every) (?:trip|month|week|day|night)|every (?:month|week)|monthly|weekly|end of (?:the )?(?:month|trip|week)|before (?:we|leaving|going|the trip ends))|(?:immediately|right away|quickly|promptly|instantly|straight away)\b[^.]{0,30}\b(?:settl\w+|pay\w*|paid)|(?:at|by) the end of (?:the )?(?:trip|month|week)[^.]{0,30}\b(?:settl\w+|pay\w*|paid|clear\w*|square\w*)|keep(?:s|ing)? (?:everyone|us|people|them) (?:from )?(?:forgetting|paying late)|everyone (?:pays|paid|settles|settled) (?:up )?(?:quickly|promptly|on time|right away)")
```

### Notebook code cell 11

```python
t0 = time.time()
b = df.copy()
# the rules read the word-list label; the 13 corrected labels count only in the charts and scores
S = b.sentiment_label.copy()
if USING_PRELOADED:
    for rid in SENT_FIX:
        m_ = b.record_id == rid
        S[m_] = [word_list_label(t, r) for t, r in zip(b.text[m_], b.rating_f[m_])]
for c, r in ISSUE_RE.items():
    b["i_" + c] = b.text.map(lambda t, r=r: bool(r.search(t)))
if USING_PRELOADED:    # hand-read statements that a balance stays open count as a slow-payer signal
    b["i_slow_payer"] = b["i_slow_payer"] | b.record_id.isin({k for k, v in HAND_READ.items() if v[0] == "Stays open"})
for c in ISSUE_RE:      # praise cannot sit in a Negative comment
    if c.startswith("pos_"):
        b["i_" + c] = b["i_" + c] & (S != "Negative")
for t, (_, codes_) in THEMES.items():
    b["th_" + t] = b[["i_" + c for c in codes_]].any(axis=1)
b["asks"] = b.text.map(lambda t: bool(REQUEST_RE.search(t))) | S.isin(["Negative", "Mixed"])
for name, r in NEED_RE.items():
    b["nd_" + name] = b.text.map(lambda t, r=r: bool(r.search(t))) & b.asks
for name, r in GROUP_RE.items():
    b["grp_" + name] = b.text.map(lambda t, r=r: bool(r.search(t)))
for name, r in SETTLE_RE.items():
    b["set_" + name] = b.text.map(lambda t, r=r: bool(r.search(t)))
b["open_rule"] = b.text.map(lambda t: bool(OPEN_RE.search(t)))
b["fast_rule"] = b.text.map(lambda t: bool(FAST_RE.search(t)))
flagged = int(b[[c for c in b.columns if c.startswith("i_")]].any(axis=1).sum())
stage("problems", "Read: problems and needs", "ISSUE_RE, NEED_RE", f"{flagged} of {N} comments raise at least one coded problem or praise", t0,
      f"{len(ISSUE_RE)} problem and praise codes · {len(NEED_RE)} need types")
print(f"{flagged} of {N} comments match at least one problem or praise code")
```

### How fast a balance settles
Every comment is placed as **Settles quickly**, **Stays open** or **Insufficient Evidence**, together with *how* that was decided:
**Stated** (the writer describes their own group), **Signalled** (a general statement about how people behave) or **Inferred** (a prediction from the star rating, the sentiment and the issues raised).
Only Stated and Signalled are what the text says; an Inferred label is a prediction and is always shown as one. **None of this is an observed settling rate.**
For the preloaded dataset the hand-read statements are used where they exist (139 of them); for your own CSV the phrase rules and the cues decide.

### Notebook code cell 12

```python
#@title Settling-speed decision rule  { display-mode: "form" }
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
```

### Notebook code cell 13

```python
t0 = time.time()
FRICTION = ["i_balance_wrong", "i_sync_issue", "i_settle_bug", "i_slow_payer", "i_awkward_ask", "i_reminder_request", "i_dispute_fairness", "i_upi_gap", "i_confirm_settle", "i_simplify_confusion", "i_settle_flow", "i_edit_control"]
PRAISE = [c for c in b.columns if c.startswith("i_pos_")]
b["friction"] = b[FRICTION].any(axis=1)
b["praise"] = b[PRAISE].any(axis=1)

def settle_row(r):
    if USING_PRELOADED and r.record_id in HAND_READ:                      # hand-read statements win
        cl, ba, why = HAND_READ[r.record_id]
        return cl, ba, ("High" if ba == "Stated" else "Medium"), why
    if not USING_PRELOADED:                                               # your own CSV: the phrase rules read what the text says
        if r.open_rule: return "Stays open", "Signalled", "Medium", "text says balances stay unpaid or people forget or avoid paying"
        if r.fast_rule: return "Settles quickly", "Signalled", "Medium", "text says balances are settled straight away"
    rt = None if pd.isna(r.rating_f) else r.rating_f
    return infer(r.sentiment_label, rt, bool(r.friction), bool(r.praise))

_sr = [settle_row(r) for r in b.itertuples()]
b["return_class"], b["return_basis"], b["return_confidence"], b["return_reason"] = ([x[i] for x in _sr] for i in range(4))
b["open_flag"] = (b.return_class == "Stays open") & b.return_basis.isin(["Stated", "Signalled"])
b["fast_flag"] = (b.return_class == "Settles quickly") & b.return_basis.isin(["Stated", "Signalled"])
b["settle_topic"] = b[["i_settle_flow", "i_slow_payer", "i_reminder_request", "i_awkward_ask", "i_confirm_settle", "i_upi_gap"]].any(axis=1)
rcn = b.return_class.value_counts()
classified = int(rcn.get("Settles quickly", 0) + rcn.get("Stays open", 0))
stage("settling", "Read: settling speed", "settle_row()", f"{rcn.get('Settles quickly', 0)} settles quickly · {rcn.get('Stays open', 0)} stays open · {rcn.get('Insufficient Evidence', 0)} insufficient", t0,
      f"{100 * classified / N:.1f}% of comments classified")
print(rcn.to_dict(), f"({100 * classified / N:.1f}% classified)")
print(pd.crosstab(b.return_class, b.return_basis))
```

## Step 4 · Group
The problem codes are grouped into **five themes**, so recurring patterns stand out from one-off complaints. A comment can belong to more than one theme, so the shares overlap.

### Notebook code cell 14

```python
t0 = time.time()
TH = list(THEMES)
SRC = list(b.platform.value_counts().index)
SRC_N = {p: int((b.platform == p).sum()) for p in SRC}
th_n = {t: int(b["th_" + t].sum()) for t in TH}
maxn = max(th_n.values()) or 1
rows = []
for t in TH:
    s = b[b["th_" + t]]; n = len(s)
    neg_share = s.sentiment_label.isin(["Negative", "Mixed"]).mean() if n else 0
    breadth = sum(1 for p in SRC if SRC_N[p] and (s.platform == p).sum() / SRC_N[p] >= 0.05) / len(SRC)
    link = float(s.settle_topic.mean()) if n else 0
    score = 0.40 * n / maxn + 0.30 * neg_share + 0.15 * breadth + 0.15 * link
    rows.append(dict(theme=t, name=THEMES[t][0], comments=n, share=f"{100 * n / N:.1f}%", negative_or_mixed=f"{100 * neg_share:.0f}%", score=round(score, 3)))
theme_table = pd.DataFrame(rows).sort_values("score", ascending=False).reset_index(drop=True)
need_n = {k: int(b["nd_" + k].sum()) for k in NEED_RE}
needs_table = pd.DataFrame([dict(unmet_need=k, comments=v, share=f"{100 * v / N:.1f}%") for k, v in sorted(need_n.items(), key=lambda kv: -kv[1])])
stage("themes", "Group into themes", "THEMES", f"{len(TH)} themes · {sum(1 for v in need_n.values() if v)} unmet needs found", t0, "; ".join(f"{t} {n}" for t, n in th_n.items()))
print("Most frequent unmet needs:", ", ".join(f"{k} ({v})" for k, v in sorted(need_n.items(), key=lambda kv: -kv[1])[:4]))
try:
    from IPython.display import display
except ImportError:
    display = print
display(theme_table)
display(needs_table)
```

## Step 5 · Prioritise
Nine product opportunities are defined from the problems and needs above. Score (0 to 1) = **25%** how many comments mention it, **20%** how unhappy they are, **20%** how strong the evidence is (volume and number of sources), **20%** how close it is to settling, owing, asking or reminding, **15%** an analyst impact judgement on the 7-day metric (a hypothesis). Each opportunity carries a product brief; its counts come from the data, its proposals and root causes are hypotheses. Nothing in the briefs sends reminders to people who owe, changes how payments or UPI work, or rewards anyone.

### Notebook code cell 15

```python
#@title Opportunity definitions and product briefs  { display-mode: "form" }
"""Text that goes with the Splitwise analysis: theme and subtheme names, unmet-need definitions, opportunity briefs and the vetted alternatives.
Customer evidence (counts, quotes) is computed from the dataset at build time. Everything in PM and OPP is a hypothesis or a judgement, and is labelled so."""

THEME_DEF = {
    "T1": ("Adding and recording expenses: effort, split rules, who must be in the app, and the free-tier cap",
           "What it takes to get a shared expense into the app: entering it, splitting it the way the group really splits it, getting every person into the group, and the daily cap and paywall on the free tier."),
    "T2": ("Trusting the balance: wrong totals, sync, edits and unclear debts",
           "Whether people can believe the number they see: totals that look wrong, expenses that do not sync, anyone being able to edit or delete, simplified debts that confuse, and disputes about what is fair."),
    "T3": ("Settling up in practice: how the money actually moves and gets recorded",
           "The step where the balance meets a real payment: the settle-up flow, paying through UPI, PayPal, Venmo or cash, recording that a payment happened, confirming it, and settlements that go wrong."),
    "T4": ("Chasing, reminders and awkwardness: who asks, who pays late",
           "What happens between 'added' and 'paid': asking for money, wishing the app would remind people, people who forget or delay, and the awkwardness of raising it."),
    "T5": ("What already works: a clear record, fewer arguments, easy settling",
           "What people value and would not want to lose: tracking who owes whom, avoiding arguments, doing the maths for them, and an easy way to settle."),
}
SUB = {
    "add_effort": "Entering expenses takes too many steps or too long", "split_rules": "Splits that need unequal shares, percentages or only some people",
    "receipt_itemise": "Receipts and itemised bills", "currency": "Several currencies on one trip", "non_user_friction": "Friends who are not on the app, and inviting them",
    "caps_paywall": "Free-tier daily cap, Pro paywall and ads", "multi_group": "Many groups, personal and one-to-one expenses",
    "balance_wrong": "Totals that look wrong or do not add up", "sync_issue": "Sync, offline, duplicates and bugs", "edit_control": "Anyone can edit or delete; no history or approval",
    "simplify_confusion": "Simplified debts and confusing balances", "dispute_fairness": "Fairness, trust and arguments", "group_overview": "Wanting a clearer overview of who owes whom",
    "settle_flow": "The settle-up flow itself", "upi_gap": "Payment methods: UPI, PayPal, Venmo, bank transfer", "settle_bug": "Settlements that disappear, reverse or do not register",
    "confirm_settle": "The person paid cannot confirm or reject a payment", "reminder_request": "Reminders and notifications",
    "awkward_ask": "Awkwardness of asking for money", "slow_payer": "People who pay late, forget or never pay",
    "pos_clarity": "A clear record of who owes whom (praise)", "pos_fewer_arguments": "Fewer arguments and less awkwardness (praise)", "pos_easy": "Easy and simple to use (praise)",
    "pos_settle_easy": "Settling up is easy (praise)",
}
# which codes are praise rather than problems
POS = ("pos_clarity", "pos_fewer_arguments", "pos_easy", "pos_settle_easy")

NEED_META = {
    "Reminders or follow-up on unpaid balances": ("N01", "People ask the app to remind or message the person who owes. Some ask for automatic reminders, which this brief rules out as a solution; the need underneath is that asking should not fall on the person owed.", "O1"),
    "Pay inside the app with UPI or local payment methods": ("N02", "People ask for UPI, Google Pay, PhonePe, bank transfer or other local ways to pay from the settle-up screen. This brief rules out changing how payments or UPI work, so it is evidence of friction, not a solution.", "O2"),
    "Receiver can confirm or reject a payment": ("N03", "The person who is paid wants to confirm it arrived, and not have the other person mark a balance settled alone.", "O3"),
    "Part payments and per-expense settling": ("N04", "Paying in parts, settling one expense and not another, and seeing which items are paid or unpaid.", "O3"),
    "Control over who can edit or delete expenses": ("N05", "Permissions, an admin, approval before changes, and a history of who changed what.", "O4"),
    "Balances that stay accurate and in sync": ("N06", "Totals that match the manual sum, update for everyone, and do not flip, vanish or auto-settle.", "O4"),
    "Flexible splits: shares, percentages, items, exclusions": ("N07", "Splitting the way the group actually splits: by shares or percentage, by item from a receipt, or leaving some people out.", "O6"),
    "Include people who do not use the app": ("N08", "Adding someone without making them install, sign up or give an email or phone number.", "O7"),
    "Free use for regular groups (no daily cap)": ("N09", "A free tier that lets a group log a whole trip or month without a daily limit, or a one-time price.", "O8"),
    "Several currencies on one trip": ("N10", "Entering costs in several currencies and settling in one, with a rate people can set.", "O6"),
    "Recurring bills and shared subscriptions": ("N11", "Rent, utilities and subscriptions that repeat every month without being re-entered.", "O6"),
    "A clearer group view of who owes whom": ("N12", "A group total, who still owes what, which expenses are open, and a clear way to close a group.", "O9"),
    "Export, reports and personal expense tracking": ("N13", "Export, summaries, categories and a personal spending view.", "O9"),
    "A less awkward way to ask for money": ("N14", "A way to ask that does not feel like asking: gentle wording, a note from the app, or something that does not name the person owed.", "O1"),
}

# ----------------------------------------------------------------------------------------------------------------- opportunities
# (id, title, customer problem, supporting segment, expected benefit, impact judgement 1-5, issue codes, theme, need names)
OPP = [
    ("O1", "Help the person who is owed to ask, without it feeling like asking",
     "Getting paid back depends on someone raising it. People describe dreading the conversation, avoiding it, and wishing the app would do it. The brief rules out automated nudges, so the need is a way for the person owed to ask that is easy and does not feel personal.",
     "People who paid first: trips, flatmates, couples", "The person owed can close a balance without an awkward chat.", 5,
     ["awkward_ask", "slow_payer", "reminder_request"], "T4", ["Reminders or follow-up on unpaid balances", "A less awkward way to ask for money"]),
    ("O2", "Make 'who pays whom, how much, and how' unmistakable at the end",
     "The balance is visible, but the step to turn it into a payment is clumsy: unclear amounts, several people to pay, and a hop to another app, so people put it off.",
     "Trips and larger groups", "One clear instruction per person: pay this person this amount.", 4,
     ["settle_flow", "upi_gap", "simplify_confusion"], "T3", ["Pay inside the app with UPI or local payment methods", "A clearer group view of who owes whom"]),
    ("O3", "Let the person paid confirm it, and let people pay in parts",
     "Anyone can mark a balance settled, the person paid cannot confirm it, and part payments or one-expense-at-a-time settling do not fit the flow. The balance then stays open or turns wrong.",
     "Flatmates and couples, who settle repeatedly", "A balance closes only when both sides agree it is paid.", 4,
     ["confirm_settle", "settle_bug"], "T3", ["Receiver can confirm or reject a payment", "Part payments and per-expense settling"]),
    ("O4", "Balances people can trust: no silent changes, wrong totals or lost payments",
     "Totals that do not match a manual sum, expenses that vanish, auto-settled debts and anyone editing or deleting make people doubt the number, and a doubted balance is not paid.",
     "Larger groups and long-running groups", "A balance people believe, with a visible history of changes.", 4,
     ["balance_wrong", "sync_issue", "edit_control"], "T2", ["Control over who can edit or delete expenses", "Balances that stay accurate and in sync"]),
    ("O5", "Make recording an expense quick enough to do in the moment",
     "Expenses entered late are entered wrong or never. Many steps, a daily cap and photo or receipt features behind the paywall push people to log in batches.",
     "Trips, where many small expenses happen fast", "Expenses are in the app while people still remember them.", 3,
     ["add_effort", "receipt_itemise", "caps_paywall"], "T1", ["Free use for regular groups (no daily cap)"]),
    ("O6", "Splits that match how the group really splits",
     "Equal splits do not match real life: shares, percentages, some people only, several currencies, recurring rent and bills. When the app cannot say it, people split elsewhere and the record drifts.",
     "Flatmates and international trips", "A balance that matches what each person thinks they owe.", 3,
     ["split_rules", "currency", "multi_group"], "T1", ["Flexible splits: shares, percentages, items, exclusions", "Several currencies on one trip", "Recurring bills and shared subscriptions"]),
    ("O7", "Bring people who are not on the app into the group",
     "A friend who will not install the app, sign up or share an email or phone cannot be added, so their share lives outside the record.",
     "Friend groups and colleagues with one or two outsiders", "Everyone's share is in one place.", 3,
     ["non_user_friction"], "T1", ["Include people who do not use the app"]),
    ("O8", "The free-tier cap pushes groups to log late or leave",
     "A cap of a few expenses a day, and a paid plan that every member needs, leads people to enter expenses in batches, abandon the group or move to another app.",
     "Trip organisers and monthly bill keepers", "Regular groups can record everything without paying per member.", 2,
     ["caps_paywall"], "T1", ["Free use for regular groups (no daily cap)"]),
    ("O9", "A group view of what is still open, and a clear way to close it",
     "People want to see at a glance which expenses are still open, which are paid, and to close or archive a group when it is done. Without that, old balances stay on the screen for years.",
     "Groups that run for months: flatmates, couples", "A clear picture of what is open, and a way to say 'done'.", 4,
     ["group_overview", "simplify_confusion"], "T2", ["A clearer group view of who owes whom", "Export, reports and personal expense tracking", "Part payments and per-expense settling"]),
]

PM = {
    "O1": {
        "problem": "The balance is visible to everyone, yet the person who paid first still has to raise it. People describe avoiding the conversation, letting small amounts go, and wishing the app would 'say it for them'. Automatic reminders to the person who owes are out of scope, so any answer must be started by the person who is owed.",
        "who": "The person who paid first or lent money, in trips, flatmates and couples.",
        "why_it_happens": ["Asking feels like accusing a friend, so it is put off.", "A plain message from the app names the person owed, so it still feels personal.", "The right words depend on the person and the amount, and people do not want to compose them."],
        "proposal": [
            {"title": "Help me word it", "what": "The person owed taps once and gets a message in their own tone, based on what they tell the app (who, how much, how well they know the person). They choose whether and where to send it; the app never sends anything itself."},
            {"title": "Choose the channel the group already uses", "what": "Offer the text for WhatsApp, SMS or a spoken line, because reviewers ask for reminders through WhatsApp, not email."},
            {"title": "Say what is owed and why", "what": "Attach the list of open expenses so the message is factual, not a vague nudge."}],
        "repeat_mechanism": "Fewer balances wait for someone to find the courage to ask, so more are cleared inside seven days (hypothesis: compare time-to-settle for balances where the owner used the helper and where they did not).",
        "success": "More open balances cleared within 7 days after the person owed uses the helper; fewer balances older than 30 days.",
        "watch_out": "Must stay user-initiated: no sending on the user's behalf and no automatic nudges. Wording must not read as pressure or shame.",
        "effort": "M", "effort_note": "A prompted language-model step plus a small interface; no change to payments.",
    },
    "O2": {
        "problem": "A group balance can mean paying several people, in amounts nobody has checked, through an app that is not Splitwise. People put it off because the step is not obvious.",
        "who": "Everyone who owes, especially in larger groups and after trips.",
        "why_it_happens": ["Simplified debts can tell you to pay someone you did not deal with, which looks wrong.", "Payment happens in another app, so the balance and the payment are two separate tasks.", "The settle-up screen does not say what exactly to pay and to whom in plain words."],
        "proposal": [
            {"title": "One line per person", "what": "Show 'Pay Ravi 640 by UPI' style instructions in plain words, with the reason the amount is what it is."},
            {"title": "Explain simplified debts", "what": "A short explanation of why you are asked to pay a person you never bought from."},
            {"title": "Mark paid from the instruction", "what": "After paying elsewhere, one tap records it, without changing how the payment itself works."}],
        "repeat_mechanism": "A balance that is clearly actionable is paid sooner than one that needs working out (hypothesis).",
        "success": "Share of balances settled within 7 days of the first view of the settle-up screen.",
        "watch_out": "Must not move money or alter payment flows; wording of amounts must be exact.",
        "effort": "S", "effort_note": "Mostly interface and copy.",
    },
    "O3": {
        "problem": "A balance can be marked settled by the person who owes without the person who is owed agreeing, and part payments or one-expense-at-a-time settling do not fit. Balances then flip back, stay open or look wrong.",
        "who": "Flatmates and couples who settle repeatedly, and anyone paid in cash.",
        "why_it_happens": ["Settling is recorded by one side only.", "There is no state between 'open' and 'settled' for part payments.", "Cash and transfers made outside the app have to be recorded by hand."],
        "proposal": [
            {"title": "Confirm on receipt", "what": "The person paid sees 'Ravi says he paid 640' and confirms or disputes it."},
            {"title": "Part payments", "what": "Record any amount against a balance and show what is left."},
            {"title": "Paid / unpaid per expense", "what": "Mark single expenses as paid, so the group sees what remains open."}],
        "repeat_mechanism": "A confirmed payment closes the balance for both sides, so it stops reappearing as owed (hypothesis).",
        "success": "Fewer reopened settlements; more balances closed with confirmation inside 7 days.",
        "watch_out": "Confirmation adds a step for the person paid; dispute states need care.",
        "effort": "M", "effort_note": "Product and data-model change.",
    },
    "O4": {
        "problem": "When totals do not match what people can work out, or an expense disappears, people stop trusting the balance and a balance that is doubted is not paid.",
        "who": "Larger and long-running groups.",
        "why_it_happens": ["Anyone in the group can edit or delete an expense without a trace.", "Simplified debts hide how a number was reached.", "Sync problems and rounding make the totals drift."],
        "proposal": [
            {"title": "A history of changes", "what": "Who edited or deleted what, and when, visible to the group."},
            {"title": "Show the working", "what": "A plain breakdown of how a balance was reached."},
            {"title": "Approval for edits on settled expenses", "what": "Changes to an expense that others have already acted on need agreement."}],
        "repeat_mechanism": "A balance everyone trusts is paid without argument (hypothesis).",
        "success": "Fewer balances disputed; fewer edits after settlement.",
        "watch_out": "More friction on editing; the group can still disagree.",
        "effort": "M", "effort_note": "Mostly product and data work.",
    },
    "O5": {
        "problem": "Expenses entered late are entered wrong or never. Reviewers say they used to add expenses in batches and now cannot, or that entry takes many steps.",
        "who": "Trip groups, where many small expenses happen in a short time.",
        "why_it_happens": ["Many steps per expense.", "A free-tier cap per day.", "Receipt scanning and photos sit behind a paywall."],
        "proposal": [
            {"title": "Add from a sentence", "what": "Type or paste 'dinner 3200, Asha paid, all but Kiran' and get a ready entry to confirm."},
            {"title": "Several expenses at once", "what": "Paste a list or a chat and get all entries to review in one go."}],
        "repeat_mechanism": "Expenses recorded in the moment are fewer to argue over later (hypothesis).",
        "success": "Share of expenses added within a day of being spent.",
        "watch_out": "Parsing mistakes on amounts and names; every entry must be confirmed by the user.",
        "effort": "M", "effort_note": "A prompted language-model step with structured output.",
    },
    "O6": {
        "problem": "Real splits are unequal or partial, in several currencies or repeating monthly. When the app cannot express them, people split elsewhere and the record drifts away from what they think they owe.",
        "who": "Flatmates, international trips.",
        "why_it_happens": ["Equal split is the easy default.", "Shares, percentages and receipt itemising are harder or paid.", "Currencies and recurring items need extra setup."],
        "proposal": [
            {"title": "Say the split in words", "what": "'Rent 60/40, internet equal' becomes a structured split to confirm."},
            {"title": "Recurring items", "what": "Repeat monthly bills without re-entry."}],
        "repeat_mechanism": "A balance that matches what people expect gets paid without discussion (hypothesis).",
        "success": "Fewer manual corrections per group; balances accepted without edits.",
        "watch_out": "Misread splits create wrong balances.",
        "effort": "M", "effort_note": "A prompted step with structured output, plus product work for recurring items.",
    },
    "O7": {
        "problem": "A friend who will not install the app, sign up, or give an email or phone cannot be added, so their share lives outside the record.",
        "who": "Friend groups and colleagues with one or two people who refuse.",
        "why_it_happens": ["Invites require an account.", "Some features exist only on the website."],
        "proposal": [{"title": "Add by name", "what": "Track someone by name only and attach an account later."}, {"title": "Shareable statement", "what": "A read-only summary the person can open without an account."}],
        "repeat_mechanism": "Their share is in the record, so it is asked for and paid like everyone else's (hypothesis).",
        "success": "Share of group expenses with every participant recorded.",
        "watch_out": "Privacy of the shared statement.",
        "effort": "M", "effort_note": "Product work.",
    },
    "O8": {
        "problem": "A small daily cap and a paid plan each member needs lead people to log in batches, abandon the group or move to another app.",
        "who": "Trip organisers and monthly bill keepers.",
        "why_it_happens": ["The business model limits the free tier.", "Pro is priced per person."],
        "proposal": [{"title": "Group-level plan", "what": "One person's plan covers the whole group."}, {"title": "Per-trip pass", "what": "A one-time option for a trip."}],
        "repeat_mechanism": "More expenses stay in the app, where they can be settled (hypothesis).",
        "success": "Expenses per active group; groups that stay on the app.",
        "watch_out": "Revenue impact; outside the scope of a growth experiment on settling.",
        "effort": "L", "effort_note": "Pricing and business decision.",
    },
    "O9": {
        "problem": "People cannot easily see what is still open, what is paid, or close a group. Old balances sit on the screen for years.",
        "who": "Long-running groups.",
        "why_it_happens": ["No clear closed state for a group.", "Settled and open items mix in lists."],
        "proposal": [{"title": "Open items first", "what": "Show what is still open and for how long."}, {"title": "Close or archive a group", "what": "A clear way to say it is done."}],
        "repeat_mechanism": "Seeing how long a balance has been open makes it harder to ignore (hypothesis).",
        "success": "Median age of open balances.",
        "watch_out": "Showing how long someone has owed can feel like shaming; it must stay private to the person.",
        "effort": "S", "effort_note": "Interface work.",
    },
}
```

### Notebook code cell 16

```python
t0 = time.time()
pct = lambda n, d, nd=1: round(100.0 * n / d, nd) if d else 0.0
opps = []
for oid, name, problem, seg, benefit, impact, codes_, theme_id, need_names in OPP:
    m = b[["i_" + c for c in codes_]].any(axis=1)
    for nn in need_names:
        m = m | b["nd_" + nn]
    m = m & b.asks                      # a comment counts only if it asks for something or complains (not plain praise)
    s = b[m]; n = len(s)
    if n == 0:
        continue
    sev = s.sentiment_label.isin(["Negative", "Mixed"]).sum() / n
    sources = sum(1 for p in SRC if (s.platform == p).sum() >= 5)
    mr = float(s.settle_topic.mean())
    scale = min(1.0, N / 2837)          # volume thresholds are set for 2,837 comments; smaller files scale down (with a floor)
    freq = min(1.0, pct(n, N) / 15.0)
    evid = min(1.0, 0.6 * sources / 3 + 0.4 * min(1.0, n / max(8, 80 * scale)))
    rel = min(1.0, 2 * mr)
    score = 0.25 * freq + 0.20 * sev + 0.20 * evid + 0.20 * rel + 0.15 * impact / 5.0
    conf = "High" if evid >= 0.9 and n >= 100 * scale else ("Medium" if evid >= 0.6 and n >= 40 * scale else "Low")
    opps.append(dict(id=oid, title=name, problem=problem, segment=seg, benefit=benefit, comments=n, pct=pct(n, N), negative_or_mixed=pct(s.sentiment_label.isin(["Negative", "Mixed"]).sum(), n),
                     stays_open=int(s.open_flag.sum()), settles_quickly=int(s.fast_flag.sum()), talks_about_settling=pct(s.settle_topic.sum(), n),
                     sources=sources, score=round(score, 3), impact=impact, confidence=conf, ids=list(s.record_id), codes=codes_, needs=need_names))
opps.sort(key=lambda o: -o["score"])
for i, o in enumerate(opps, 1):
    pm = PM[o["id"]]
    o["rank"] = i
    o["priority"] = "High" if i <= 3 else ("Medium" if i <= 6 else "Low")
    o["recommendation"] = "Validate first" if o["confidence"] == "Low" else ("Start now" if i <= 3 else ("Quick win" if pm["effort"] == "S" else "Plan next"))
stage("opportunities", "Prioritise: score opportunities", "score formula", f"{len(opps)} opportunities", t0, "; ".join(f"{o['title']} ({o['score']:.2f})" for o in opps[:3]))
t0 = time.time()
# a few verbatim quotes per opportunity: each is checked to appear word for word in the original comment
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
norm = lambda s: re.sub(r"\s+", " ", s or "").strip()
def sentence(text, rx, lo=40, hi=260):
    for p in (norm(x) for x in SENT_SPLIT.split(text) if norm(x)):
        if rx.search(p) and lo <= len(p) <= hi: return p
    return None
by_id = b.set_index("record_id")
quotes_checked = quotes_ok = 0
for o in opps:
    rxs = [ISSUE_RE[c] for c in o["codes"]] + [NEED_RE[n] for n in o["needs"]]
    s = b[b.record_id.isin(o["ids"])].copy()
    s["_pref"] = s.sentiment_label.map({"Negative": 0, "Mixed": 1}).fillna(9)
    out, seen = [], set()
    by_src = {}
    for r in s.sort_values(["_pref", "record_id"]).itertuples():
        q = next((sentence(r.text, rx) for rx in rxs if sentence(r.text, rx)), None)
        if q: by_src.setdefault(r.platform, []).append((r.record_id, r.platform, r.source_url, q))
    i = 0
    while len(out) < 3 and any(i < len(v) for v in by_src.values()):
        for p in by_src:
            if i < len(by_src[p]) and len(out) < 3: out.append(by_src[p][i])
        i += 1
    o["quotes"] = []
    for rid, plat, url, q in out:
        quotes_checked += 1
        if norm(q) in norm(by_id.at[rid, "text"]):
            quotes_ok += 1; o["quotes"].append(dict(id=rid, source=plat, url=url, quote=q))
stage("quotes", "Prove: verbatim quotes", "sentence()", f"{quotes_ok} of {quotes_checked} quotes match word for word", t0)
print(f"{quotes_ok} of {quotes_checked} quotes appear word for word in the original comment")
try:
    from IPython.display import display
except ImportError:
    display = print
display(pd.DataFrame([dict(rank=o["rank"], opportunity=o["title"], comments=o["comments"], share_pct=o["pct"], negative_or_mixed_pct=o["negative_or_mixed"], score=o["score"], priority=o["priority"], recommendation=o["recommendation"]) for o in opps]))
```

## Step 6 · Prove
### Evidence checks
Plain checks on the file itself: how much can be traced to a source, how much is stated rather than inferred, and whether the sample is large enough to lean on.

### Notebook code cell 17

```python
t0 = time.time()
n_rated = int(b.rating_f.notna().sum()); n_url = int(b.source_url.str.startswith("http").sum())
by_basis = b[b.return_class != "Insufficient Evidence"].return_basis.value_counts()
checks = [
    ("Comments with a source link", f"{n_url} of {N}", pct(n_url, N), "Each finding can be opened at its source" if n_url / N > 0.9 else "Add a source link per row so findings can be checked"),
    ("Comments with a star rating", f"{n_rated} of {N}", pct(n_rated, N), "Ratings help the Inferred settling reading" if n_rated else "No ratings: the settling reading relies on wording"),
    ("Sources represented", str(b.platform.nunique()), None, ", ".join(b.platform.value_counts().head(5).index)),
    ("Settling speed stated by the writer", f"{int(by_basis.get('Stated', 0))} of {N}", pct(by_basis.get("Stated", 0), N), "Only these are first-person statements; the rest are signalled or inferred"),
    ("Comments with a settling reading", f"{classified} of {N}", pct(classified, N), "Insufficient Evidence is kept apart, never forced into a class"),
    ("Quotes that match the original word for word", f"{quotes_ok} of {quotes_checked}", pct(quotes_ok, quotes_checked), "A quote that cannot be found in its comment is dropped"),
    ("Sentiment labels", sent_method, None, ""),
]
if SRC_N and max(SRC_N.values()) / N > 0.6:
    top_src = max(SRC_N, key=SRC_N.get)
    checks.append(("One source dominates", f"{top_src}: {pct(SRC_N[top_src], N)}%", None, "Read the charts per source, not only the total"))
if N < 200: checks.append(("Sample size", f"{N} comments", None, "Small file: treat rankings as directions to test, not conclusions"))
stage("audit", "Prove: evidence checks", "checks()", f"{len(checks)} checks", t0)
pd.DataFrame(checks, columns=["check", "result", "share_%", "note"])
```

### The report
Builds the self-contained HTML report and the two CSV files, shows the report inline, and downloads all three in Colab.

### Notebook code cell 18

```python
t0 = time.time()
esc = lambda s: html.escape("" if s is None else str(s), quote=True)
P = lambda x: f"{x:.1f}%"
SENTS = ["Positive", "Negative", "Neutral", "Mixed", "Uncertain"]
sc = b.sentiment_label.value_counts()
top3 = [o for o in opps if o["recommendation"] == "Start now"][:3]
brief = []
if top3: brief.append(("Start now", "; ".join(f"{o['title']} (score {o['score']:.2f}, {o['comments']} comments)" for o in top3) + "."))
if opps: brief.append(("Biggest evidence base", f"{max(opps, key=lambda o: o['comments'])['title']}: {max(opps, key=lambda o: o['comments'])['comments']} comments ({P(max(opps, key=lambda o: o['comments'])['pct'])} of the file)."))
brief.append(("Settling speed", f"{P(pct(rcn.get('Settles quickly', 0), N))} of comments read as Settles quickly and {P(pct(rcn.get('Stays open', 0), N))} as Stays open; {P(pct(rcn.get('Insufficient Evidence', 0), N))} are Insufficient Evidence. These are readings of what people wrote, not observed settling rates."))

CSS = """:root{--bg:#f3f8f6;--ink:#10263a;--ink2:#41566b;--ink3:#5b6f80;--line:#dae6e2;--card:#fff;--indigo:#2347c6;--teal:#0e9f76;--peach:#ee7d5c;--pos:#1f9d7e;--neg:#d6456a;--neu:#8d8cab;--mix:#e8913a}
*{box-sizing:border-box}body{margin:0;color:var(--ink);background:var(--bg);font:14.5px/1.6 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;padding:0 18px 70px}
.w{max-width:1000px;margin:0 auto}h1,h2,h3{margin:0;line-height:1.2}h1{font-size:32px;padding-top:26px}h1 span{color:var(--teal)}h2{font-size:21px;margin:38px 0 6px}h3{font-size:15.5px}.m{color:var(--ink2)}.f{color:var(--ink3)}
.eb{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--indigo);font-weight:700}
.k{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-top:18px}.kp{background:var(--card);border:1px solid var(--line);border-top:3px solid var(--peach);border-radius:14px;padding:12px 16px}.kp b{display:block;font-size:25px}.kp small{color:var(--ink3);font-size:12px}
.c{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px 18px;margin-top:12px}
.stack{display:flex;gap:2px;height:12px;border-radius:99px;overflow:hidden;background:#e8f1ee;margin-top:10px}.stack span{display:block}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:14px;background:var(--card);margin-top:12px}table{border-collapse:collapse;width:100%;font-size:13.5px}th,td{padding:9px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}th{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#fff;background:var(--teal)}tr:last-child td{border-bottom:0}td.n,th.n{text-align:right}
.pl{display:inline-block;font-size:11px;font-weight:700;padding:2px 10px;border-radius:99px;background:#e8f1ee;color:var(--ink2);margin-right:5px}.pl.hi{background:#fde3dc;color:#b8472d}
details{background:var(--card);border:1px solid var(--line);border-radius:14px;margin-top:10px}summary{cursor:pointer;padding:12px 16px;font-weight:600}.bd{padding:2px 16px 14px;border-top:1px solid var(--line)}.bd p{margin:8px 0}
.q{border-left:3px solid var(--teal);padding:2px 0 2px 12px;margin:9px 0}.q small{display:block;color:var(--ink3)}a{color:var(--indigo)}"""

def sbar(counts, total):
    col = {"Positive": "#1f9d7e", "Negative": "#d6456a", "Neutral": "#8d8cab", "Mixed": "#e8913a", "Uncertain": "#b9b8cf"}
    return '<div class="stack">' + "".join(f'<span style="width:{100 * counts.get(s, 0) / total:.2f}%;background:{col[s]}" title="{s} {counts.get(s, 0)}"></span>' for s in SENTS) + "</div>"

parts = [f'<div class="w"><p class="eb">Splitwise Discovery Engine</p><h1>Insights from <span>{esc(FILE_NAME)}</span></h1>',
         f'<p class="m">{N} comments read. Counts and shares are computed in code from the rules in this notebook.</p>',
         '<div class="k">' + "".join(f'<div class="kp"><small>{a}</small><b>{b_}</b></div>' for a, b_ in [("Comments", f"{N:,}"), ("Sources", b.platform.nunique()), ("Themes", len(TH)), ("Opportunities", len(opps)), ("Settling reading", P(100 * classified / N))]) + "</div>",
         '<h2>Summary</h2><div class="c">' + "".join(f"<p><b>{esc(a)}.</b> {esc(t)}</p>" for a, t in brief) + "</div>",
         "<h2>How people feel</h2><div class=\"c\">" + sbar(sc.to_dict(), N) + '<p class="f">' + " · ".join(f"{s} {int(sc.get(s, 0))} ({P(pct(sc.get(s, 0), N))})" for s in SENTS) + "</p></div>",
         "<h2>Themes</h2><div class=\"tw\"><table><tr><th>Theme</th><th class=\"n\">Comments</th><th class=\"n\">Share</th><th class=\"n\">Negative or mixed</th></tr>" +
         "".join(f"<tr><td>{esc(r.name)}</td><td class=\"n\">{r.comments}</td><td class=\"n\">{r.share}</td><td class=\"n\">{r.negative_or_mixed}</td></tr>" for r in theme_table.itertuples()) + "</table></div>",
         "<h2>Unmet needs</h2><div class=\"tw\"><table><tr><th>Need</th><th class=\"n\">Comments</th><th class=\"n\">Share</th></tr>" +
         "".join(f"<tr><td>{esc(r.unmet_need)}</td><td class=\"n\">{r.comments}</td><td class=\"n\">{r.share}</td></tr>" for r in needs_table.head(10).itertuples()) + "</table></div>",
         "<h2>Ranked opportunities</h2>"]
for o in opps:
    pm = PM[o["id"]]
    parts.append(f'<details {"open" if o["rank"] <= 3 else ""}><summary>#{o["rank"]} {esc(o["title"])} <span class="pl{" hi" if o["priority"] == "High" else ""}">{o["priority"]}</span> <span class="f">score {o["score"]:.2f} · {o["comments"]} comments ({P(o["pct"])})</span></summary><div class="bd">'
                 f'<p><b>What people said.</b> {esc(o["problem"])}</p><p><b>Why it matters.</b> {esc(o["benefit"])}</p>'
                 f'<p><b>Proposal (hypothesis).</b> ' + " ".join(f"({i + 1}) {esc(x['title'])}: {esc(x['what'])}" for i, x in enumerate(pm["proposal"])) + f'</p><p><b>Success looks like.</b> {esc(pm["success"])}</p>'
                 + "".join(f'<div class="q">“{esc(q["quote"])}”<small>{esc(q["id"])} · {esc(q["source"])}' + (f' · <a href="{esc(q["url"])}" target="_blank" rel="noopener">open source</a>' if q["url"].startswith("http") else "") + "</small></div>" for q in o["quotes"]) + "</div></details>")
parts.append("<h2>Evidence checks</h2><div class=\"tw\"><table><tr><th>Check</th><th>Result</th><th>Note</th></tr>" + "".join(f"<tr><td>{esc(a)}</td><td>{esc(r)}</td><td>{esc(n)}</td></tr>" for a, r, s_, n in checks) + "</table></div><p class=\"f\" style=\"margin-top:26px;max-width:80ch\">Results come from fixed rules inside this notebook, not a language model, so they are traceable and repeatable.</p></div>")
REPORT = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Splitwise Discovery Engine</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>' + "".join(parts) + "</body></html>"

os.makedirs(OUTPUT_DIR, exist_ok=True)
rep_path = os.path.join(OUTPUT_DIR, "discovery_report.html")
open(rep_path, "w", encoding="utf-8").write(REPORT)
keep = ["record_id", "platform", "review_date", "rating", "source_url", "text", "sentiment_label", "return_class", "return_basis", "return_confidence"]
out = b[keep + [c for c in b.columns if c.startswith(("i_", "th_", "nd_"))]].rename(columns={"text": "review_text", "return_class": "settling_speed", "return_basis": "settling_basis", "return_confidence": "settling_confidence"})
out.to_csv(os.path.join(OUTPUT_DIR, "reviews_analysed.csv"), index=False, encoding="utf-8-sig")
pd.DataFrame([dict(rank=o["rank"], opportunity=o["title"], comments=o["comments"], share_pct=o["pct"], negative_or_mixed_pct=o["negative_or_mixed"], stays_open=o["stays_open"], settles_quickly=o["settles_quickly"],
                   score=o["score"], priority=o["priority"], recommendation=o["recommendation"], evidence_confidence=o["confidence"]) for o in opps]).to_csv(os.path.join(OUTPUT_DIR, "opportunities.csv"), index=False, encoding="utf-8-sig")
stage("report", "Prove: build the report", "REPORT", "1 HTML + 2 CSV files", t0)
print("Wrote:", os.listdir(OUTPUT_DIR))
try:
    from IPython.display import HTML, display
    display(HTML(REPORT))
except Exception:
    pass
if IN_COLAB:
    for f in os.listdir(OUTPUT_DIR): colab_files.download(os.path.join(OUTPUT_DIR, f))
```
