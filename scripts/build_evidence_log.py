"""Builds docs/Splitwise_AI_Evidence_Log.pdf (the AI Evidence Log) from the project's own data files.
Every figure is read from analysis/*.json or from the evaluated golden set, and the key counts are re-counted from the master dataset
before anything is written (the script stops if they disagree). Black and white only. Rendering uses headless Chrome or Edge.

The golden-set sections (4b and 9) appear when golden/ holds an evaluated primary set. The reasons shown under each rejected or
corrected comment are read from golden/why.json if it exists: {"<review_id>": ["Rejected" or "Corrected", "the reason, written by the project owner"]}.

Links point at SITE_URL. Without it the log carries no web links:
    SITE_URL=https://your-site .python/python.exe scripts/build_evidence_log.py"""
import html
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
SITE = os.environ.get("SITE_URL", "").rstrip("/")
A = lambda n: json.loads((ROOT / "analysis" / f"{n}.json").read_text(encoding="utf-8"))
E = html.escape
num = lambda n: f"{n:,}"
pct = lambda a, b: f"{100 * a / b:.0f}%"

ov, trust, beh, themes, opps, needs, lim = A("overview"), A("trust"), A("behaviour"), A("themes"), A("opportunities"), A("unmet_needs"), A("limitations")
D, S, V, FUN = ov["dataset"], beh["summary"], trust["validation"], trust["funnel"]
N = D["reviews_analysed"]

# ------------------------------------------------------------------ golden set (optional until it exists)
gdir = next((d for d in sorted((ROOT / "golden").glob("GS-*")) if json.loads((d / "meta.json").read_text(encoding="utf-8")).get("primary")
             and (d / "evaluation.json").exists()), None) if (ROOT / "golden").exists() else None
HAS_G = gdir is not None
if HAS_G:
    gev = json.loads((gdir / "evaluation.json").read_text(encoding="utf-8"))
    gs, rows = gev["summary"], gev["rows"]
    mc, n_g, sc, rc = gs["match_counts"], gs["rows"], gs["sentiment"], gs["return"]
else:
    print("note: no evaluated golden set yet; the golden-set sections are left out")
why_path = ROOT / "golden" / "why.json"
WHY = json.loads(why_path.read_text(encoding="utf-8")) if why_path.exists() else {}

# ------------------------------------------------------------------ re-count the key figures independently before writing
from sw_codes import ISSUE_RE  # the rule file itself
master = pd.read_csv(ROOT / "output" / "splitwise_discovery_master.csv", encoding="utf-8-sig", dtype=str, keep_default_na=False)
assert len(master) == N, "dataset size differs between the master file and the analysis"
assert {s["source"]: s["n"] for s in D["by_source"]} == master.platform.value_counts().to_dict(), "source counts differ from the master file"
sent = master.sentiment_label.value_counts().to_dict()
assert all(sent[k] == D["sentiment"][k]["n"] for k in sent), "sentiment counts differ from the master file"
assert S["return"] + S["non_return"] + S["insufficient"] == N, "settling classes do not add up to the dataset"
N_PRAISE = sum(1 for k in ISSUE_RE if k.startswith("pos_"))
N_CODES, N_PROBLEMS = len(ISSUE_RE), len(ISSUE_RE) - N_PRAISE
N_NEEDS, N_OPPS, N_THEMES = len(needs["unmet_needs"]), len(opps["opportunities"]), len(themes["themes"])
W = opps["opportunities"][0]["prioritisation"]["formula"]
assert all(w in W for w in ("0.25*frequency", "0.20*severity", "0.20*evidence", "0.20*metric relevance", "0.15*impact")), "scoring weights changed"
print("verified against the master file:", N, "items;", N_CODES, "codes;", N_NEEDS, "needs;", N_OPPS, "opportunities;", N_THEMES, "themes")


# ------------------------------------------------------------------ helpers
def table(head, body, cls=""):
    return f'<table class="{cls}"><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table>"


def bar(p):
    return f'<div class="bar"><i style="width:{p:.0f}%"></i></div>'


def conf_table(conf, labels):
    return table(["Human \\ Engine"] + labels, [[f"<b>{h}</b>"] + [f'<span class="{"hit" if h == e and conf[h][e] else ""}">{conf[h][e]}</span>' for e in labels] for h in labels if h in conf], "conf")


def sec(n, title):
    return f'<h2><span class="no">{n}</span>{title}</h2>'


def link(path, label):
    return f'<a href="{SITE}{path}">{label}</a>' if SITE else "Added after deployment"


FONTS = ROOT / "scripts" / "fonts" / "static"   # Manrope (headings) and Inter (text), SIL Open Font Licence; static files keep the PDF text sharp
font_face = "".join(f'@font-face{{font-family:"{fam}";src:url("{(FONTS / f"{fam}-{w}.ttf").as_uri()}") format("truetype");font-weight:{w};font-style:normal}}'
                    for fam, ws in (("Inter", (400, 500, 600, 700)), ("Manrope", (700, 800))) for w in ws if (FONTS / f"{fam}-{w}.ttf").exists())

CSS = font_face + """
@page { size: A4; margin: 15mm 14mm 17mm 14mm; @bottom-left { content: "AI Evidence Log  ·  Splitwise Discovery Engine"; font: 500 8.2pt Inter, Arial, sans-serif; color: #5d6f76; } @bottom-right { content: "Page " counter(page); font: 600 8.2pt Inter, Arial, sans-serif; color: #2E6B68; } }
:root { --teal:#2E6B68; --teal2:#5BA39D; --mint:#EAF2F0; --coral:#D9825A; --green:#20a464; --ink:#1d2b33; --soft:#5d6f76; --line:#D9E6E3; --paper:#FCFDFC; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font: 400 9.5pt/1.6 Inter, 'Segoe UI', Arial, sans-serif; color: var(--ink); margin: 0; }
h1, h2, h3, .kpi b, .tile b, .exh b { font-family: Manrope, Inter, Arial, sans-serif; }
.cover { margin: 0 0 7mm; padding: 10mm 10mm 9mm; color: #fff; border-radius: 5mm; background: linear-gradient(125deg, #234F4D 0%, #2E6B68 55%, #3E817B 100%); }
.cover .eb { font-size: 8.6pt; letter-spacing: .22em; text-transform: uppercase; color: #F6C9AD; font-weight: 700; }
.cover h1 { font-size: 32pt; line-height: 1.05; margin: 3mm 0 2mm; font-weight: 800; letter-spacing: -.02em; }
.cover h1 span { color: #F6C9AD; }
.cover p { margin: 0; color: #E6F1EF; font-size: 11pt; }
.cover .live { display: inline-block; margin-top: 4mm; padding: 1.4mm 4mm; border-radius: 99px; background: #FFFFFF; color: #2E6B68; font-weight: 700; font-size: 9.2pt; text-decoration: none; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3.2mm; margin-top: 7mm; }
.kpi { background: #FFFFFF; border-top: 1.4mm solid #D9825A; border-radius: 2.4mm; padding: 3.2mm 3.4mm 3.4mm; color: #1d2b33; }
.kpi b { display: block; font-size: 20pt; line-height: 1.1; font-weight: 800; letter-spacing: -.02em; color: #2E6B68; margin-bottom: 1mm; } .kpi small { display: block; color: #3f5359; font-size: 8.8pt; line-height: 1.35; font-weight: 500; }
h2 { display: flex; align-items: center; gap: 2.6mm; font-size: 14.4pt; font-weight: 800; color: var(--ink); margin: 8mm 0 2.6mm; padding-bottom: 1.8mm; border-bottom: 1.6px solid var(--line); break-after: avoid; letter-spacing: -.01em; }
h2 .no { display: inline-grid; place-items: center; width: 7mm; height: 7mm; border-radius: 2mm; color: #fff; font-size: 9.5pt; background: var(--coral); flex: none; }
h3 { font-size: 11.4pt; font-weight: 800; color: var(--teal); margin: 4.6mm 0 1.6mm; break-after: avoid; }
p { margin: 0 0 2.2mm; } ul { margin: 0 0 2.4mm; padding-left: 4.6mm; } li { margin-bottom: 1.4mm; } li::marker { color: var(--coral); }
table { width: 100%; border-collapse: separate; border-spacing: 0; margin: 2mm 0 3.6mm; font-size: 9.2pt; break-inside: avoid; border: 1px solid var(--line); border-radius: 2.6mm; overflow: hidden; }
th { background: var(--teal); color: #fff; text-align: left; padding: 2.3mm 2.8mm; font-weight: 600; font-size: 8.8pt; letter-spacing: .03em; }
td { padding: 2.3mm 2.8mm; border-top: 1px solid var(--line); vertical-align: top; } tbody tr:nth-child(even) td { background: #F3F8F7; } tbody tr:first-child td { border-top: 0; }
table.fun td:first-child { white-space: nowrap; }
.nn { font-family: Manrope, Inter, sans-serif; font-weight: 800; color: #2E6B68; font-size: 10.4pt; white-space: nowrap; }
.bar { height: 2.2mm; border-radius: 99px; background: var(--mint); min-width: 26mm; } .bar i { display: block; height: 100%; border-radius: 99px; background: linear-gradient(90deg, var(--teal), var(--teal2)); }
table.conf td, table.conf th { text-align: center; font-size: 8.8pt; } table.conf td:first-child, table.conf th:first-child { text-align: left; } .hit { display: inline-block; min-width: 6mm; border-radius: 1.4mm; background: #dcf3e6; color: var(--green); font-weight: 800; }
.seg { display: flex; height: 7mm; border-radius: 99px; overflow: hidden; margin: 2.2mm 0 3mm; gap: .6mm; } .seg span { display: grid; place-items: center; font-weight: 800; font-size: 9pt; font-family: Manrope, Inter, sans-serif; }
.box { background: var(--mint); border-left: 1.4mm solid var(--teal); border-radius: 0 2.6mm 2.6mm 0; padding: 3mm 4mm; margin: 2.6mm 0 3.4mm; break-inside: avoid; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; break-inside: avoid; } .three { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; margin: 2mm 0 3mm; }
.tile { border: 1px solid var(--line); border-radius: 3mm; padding: 3mm 3.4mm; background: var(--paper); break-inside: avoid; } .tile b { display: block; font-size: 15pt; font-weight: 800; letter-spacing: -.02em; }
.three .tile:nth-child(1) b { color: var(--green); } .three .tile:nth-child(2) b { color: #c98a10; } .three .tile:nth-child(3) b { color: var(--coral); } .tile small { color: var(--soft); font-size: 8.7pt; }
.lab { font-size: 7.8pt; text-transform: uppercase; letter-spacing: .1em; color: var(--soft); font-weight: 700; margin: 2.4mm 0 .8mm; } .soft { color: var(--soft); font-size: 9pt; } .note { color: var(--soft); font-size: 8.9pt; margin: 1mm 0 .6mm; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }
.ex { border: 1px solid var(--line); border-radius: 3.2mm; padding: 3.2mm 4mm 2.2mm; margin: 0 0 3.6mm; break-inside: avoid; background: var(--paper); } .exh { display: flex; justify-content: space-between; align-items: center; }
.qt { color: #24434a; font-size: 9.6pt; }
.pill { display: inline-block; padding: .6mm 2.6mm; border-radius: 99px; font-size: 8.1pt; font-weight: 700; } .pill.ok { background: #dcf3e6; color: var(--green); } .pill.mid { background: #fff0cf; color: #a86f00; } .pill.low { background: #fde3dd; color: #c4462f; }
.keep { break-inside: avoid; } table.split { break-inside: auto; } table.split tr { break-inside: avoid; } thead { display: table-header-group; }
td a { white-space: nowrap; } a { color: var(--teal); font-weight: 700; text-decoration: none; border-bottom: 1px solid #a6d8d3; } code { font-family: Consolas, monospace; font-size: 8.1pt; background: var(--mint); padding: 0 1.2mm; border-radius: 1mm; }
.llm { display: inline-block; font-size: 7.4pt; font-weight: 700; color: #c4462f; background: #fde3dd; border-radius: 99px; padding: .4mm 2.4mm; margin-left: 1.5mm; }
"""


# ------------------------------------------------------------------ content blocks
KIND = {t["source"]: t["kind"] for t in trust["sources"]}
mx = max(s["n"] for s in D["by_source"])
SENT_BY = {t["source"]: t["sentiment_pct"] for t in trust["sources"]}
src_rows = [[f"<b>{E(s['source'])}</b>", KIND.get(s["source"], ""), num(s["n"]), f'{s["pct"]:.1f}%', f'{SENT_BY[s["source"]]["Positive"]:.0f}%', f'{SENT_BY[s["source"]]["Negative"]:.0f}%'] for s in D["by_source"]]
src_rows.append(["<b>Total</b>", "", f"<b>{num(N)}</b>", "<b>100%</b>", f'{D["sentiment"]["Positive"]["pct"]:.0f}%', f'{D["sentiment"]["Negative"]["pct"]:.0f}%'])
assert len(FUN) == 7, "the collection funnel changed; update the plain-language steps below"
FUNNEL_TEXT = [("Collected", "Public Play Store reviews, YouTube comments, article paragraphs and Reddit posts, before any filtering."),
               ("Cleaned", "Duplicates, very short and symbol-only items removed. Only items that could be about expenses, owing, settling or groups kept."),
               ("Read one by one", "Those items plus more Play Store reviews with looser matches, each read in full."),
               ("Relevant", "Kept only if the item talks about adding expenses, balances, settling, reminders, awkwardness or trust."),
               ("Link checked", "Items whose page no longer opens were removed."),
               ("Added later", "A second round of YouTube comments, articles and Reddit threads, each read in full."),
               ("Final dataset", "Every item has its own source link.")]
funnel_rows = [[f"<b>{i + 1}. {FUNNEL_TEXT[i][0]}</b>", num(f["n"]), FUNNEL_TEXT[i][1]] for i, f in enumerate(FUN)]
theme_rows = [[f'<b>{t["theme_id"]}</b>', E(t["name"]), num(t["review_count"]), f'{t["pct_of_dataset"]}%'] for t in sorted(themes["themes"], key=lambda t: -t["review_count"])]
bs = S["by_basis"]
set_rows = []
for c in beh["distribution"]:
    if c["class"] == "Insufficient Evidence":
        set_rows.append([f"<b>{c['class']}</b>", num(c["n"]), f'{c["pct_of_dataset"]}%', "–", "–", "–"])
    else:
        b = c["by_basis"]
        set_rows.append([f"<b>{c['class']}</b>", num(c["n"]), f'{c["pct_of_dataset"]}%', str(b.get("Stated", 0)), str(b.get("Signalled", 0)), num(b.get("Inferred", 0))])
set_rows.append(["<b>Given a reading</b>", f"<b>{num(S['classified'])}</b>", f"<b>{S['classified_pct']}%</b>", f"<b>{bs['Stated']['n']}</b>", f"<b>{bs['Signalled']['n']}</b>", f"<b>{num(bs['Inferred']['n'])}</b>"])
opp_rows = [[str(o["priority_rank"]), E(o["title"]), o["priority"], f'{o["prioritisation"]["score"] * 100:.0f}'] for o in opps["opportunities"][:5]]
prec = sorted(V["rule_precision"], key=lambda r: -r["precision_pct"])
prec_rows = [[E(r["issue"]), f'<code>{r["code"]}</code>', f'<b>{r["precision_pct"]}%</b>', bar(r["precision_pct"])] for r in prec]
need_name = {n["unmet_need_id"]: n["name"] for n in needs["unmet_needs"]}
need_prec = json.loads((ROOT / "scripts" / "sw_precision.json").read_text(encoding="utf-8"))
need_rows = sorted([[E(need_name[k[5:]]), f'<code>{k[5:]}</code>', f"<b>{round(100 * v)}%</b>", bar(100 * v)] for k, v in need_prec.items() if k.startswith("need:") and k[5:] in need_name], key=lambda r: -int(r[2][3:-5]))
weak = [r for r in prec if r["precision_pct"] < 80]
LM = lim["dataset_characteristics"]
SE = LM["settling_evidence"]

PREC_HTML = "" if HAS_G else f"""<h3>Rule precision</h3>
<p>For every phrase rule, randomly chosen matches were read to see how many really showed the topic. The result is the share that did. This is a spot-check by the analyst, not a full accuracy test.</p>
{table(["Problem or praise rule", "Code", "Precision", ""], prec_rows, "split")}
{table(["Unmet need", "Code", "Precision", ""], need_rows, "split")}
{"<div class='box'><b>Weakest rules.</b> " + "; ".join(f"{E(r['issue'])} ({r['precision_pct']}%)" for r in weak) + ". Items matched by these rules are the most likely to be wrongly counted.</div>" if weak else ""}
"""

body = f"""
<div class="cover">
  <div class="eb">Splitwise Discovery Engine</div>
  <h1>AI <span>Evidence Log</span></h1>
  <p>How the engine reads public feedback about sharing and settling expenses, what it found, and how that was checked.</p>
  {f'<a class="live" href="{SITE}">Live app: {SITE.replace("https://", "")}</a>' if SITE else ''}
  <div class="kpis">
    <div class="kpi"><b>{num(FUN[0]['n'])}</b><small>public records collected</small></div>
    <div class="kpi"><b>{num(N)}</b><small>kept and analysed after cleaning</small></div>
    <div class="kpi"><b>{len(D['by_source'])}</b><small>sources, every item linked to its page</small></div>
    <div class="kpi"><b>{f"{mc['Full match']} of {n_g}" if HAS_G else f"{S['classified_pct']}%"}</b><small>{"golden-set items matched on every label" if HAS_G else "given a settling-speed reading"}</small></div>
  </div>
</div>

{sec(1, "Objective")}
<p>The Discovery Engine reads public feedback about Splitwise and about splitting costs with friends, flatmates and colleagues. It looks at how people add, split and settle shared expenses, why some balances are cleared within days while others stay open for months, and which product opportunities could raise the share of shared expenses that are <b>fully settled within 7 days of being added</b>. Every finding stays attached to the original review, comment or article, so it can be opened and checked at its source.</p>

{sec(2, "Data collection: sources and volume")}
<p>We collected <b>{num(FUN[0]["n"])} public records</b>, read them one by one, and kept <b>{num(N)}</b> that talk about adding, splitting and settling shared expenses. They come from four public sources, and each one has its own source link.</p>
{table(["Source", "Type", "Items", "Share", "Positive", "Negative"], src_rows)}
<div class="keep"><h3>From collection to the final dataset</h3>
{table(["Step", "Items", "What happened"], [[a, f"<span class='nn'>{b}</span>", c] for a, b, c in funnel_rows], "fun")}</div>
<ul>
<li><b>Traceability.</b> An item is kept only if it has its own source page, so any finding can be opened and checked. {num(V['urls']['individually_verified'])} pages were checked one by one. The other {V['urls']['reddit_permalinks_unverified']} items are Reddit posts that link to their thread.</li>
<li><b>Privacy.</b> Only public pages were used. No usernames, phone numbers, payment details or screenshots are stored.</li>
<li><b>Mood labels.</b> A word list gave each item a first mood label (Positive, Negative, Neutral or Mixed). The unclear ones were read one by one and {V['sentiment']['labels_changed_by_analyst']} labels were corrected. A random sample of {V['sentiment']['sample']} labels was then re-read, and {V['sentiment']['agreed']} agreed ({V['sentiment']['agreement_pct']}%).</li>
<li><b>Not collected.</b> Apple App Store reviews, Trustpilot and social media.</li>
<li><b>Group and payment tags.</b> Group type is mentioned in {pct(D['group_type_stated'], N)} of items and payment method in {pct(D['settle_method_stated'], N)}. Group size and amounts are almost never mentioned.</li>
</ul>

{sec(3, "How the engine works")}
<p>The engine follows the six steps shown on the website: collect, clean, read, group, prioritise and prove. Every result keeps the ID and source of the items behind it, and every count, percentage and score is worked out in code.</p>

<h3>Reading every item</h3>
<p>Every item is read in three ways.</p>
<ul>
<li><b>Sentiment:</b> Positive, Negative, Neutral, Mixed or Uncertain.</li>
<li><b>Problems and needs:</b> {N_CODES} phrase rules ({N_PROBLEMS} problems people raise and {N_PRAISE} kinds of praise) and {N_NEEDS} unmet-need types. Each rule was spot-checked to see how often it is right (section 4).</li>
<li><b>Settling speed:</b> each item is placed as <b>Settles quickly</b>, <b>Stays open</b> or <b>Insufficient Evidence</b>, together with how it was decided. <i>Stated</i> means the writer described their own group. <i>Signalled</i> means a general remark about how people behave. <i>Inferred</i> means a prediction from the stars, the tone and the problems raised.</li>
</ul>
{table(["Settling-speed reading", "Items", "Share", "Stated", "Signalled", "Inferred"], set_rows)}
<p class="soft">{S['read_n']} items ({S['read_pct']}%) say outright how fast a balance settled, so the Stated and Signalled groups are the firmest evidence.</p>

<div class="keep"><h3>Grouping into themes</h3>
<p>The rules are grouped into {N_THEMES} themes. An item can belong to more than one theme, so the shares add up to more than 100%.</p>
{table(["Theme", "What it covers", "Items", "Share"], theme_rows)}</div>

<h3>Prioritising opportunities</h3>
<p>{N_OPPS} product opportunities are scored from 0 to 100. The score combines how many items mention the problem (25%), how unhappy they are (20%), how strong the evidence is (20%), how close the topic is to settling, owing, asking or reminding (20%) and an impact judgement (15%). Each opportunity comes with a short product brief. The top five:</p>
{table(["Rank", "Opportunity", "Priority", "Score"], opp_rows)}

<div class="keep"><h3>The live engine <span class="llm">LLM</span></h3>
<p>When a CSV is uploaded, the engine processes the feedback directly, with the LLM reading every comment in small batches to identify the sentiment, underlying problem, resolution speed, and an exact supporting quote. It then organizes the findings into themes and generates insights and actionable opportunities based on the uploaded data.</p>
<p>The LLM handles the interpretation of individual comments and generates the written insights, while all counts, percentages, and scores are calculated programmatically to ensure numerical accuracy.</p></div>

{sec(4, "Validation: human labels and engine results")}
{PREC_HTML}
"""

if HAS_G:
    sent_labels = ["Positive", "Negative", "Neutral", "Mixed"]
    ret_labels = ["Settles quickly", "Stays open", "Insufficient Evidence"]
    both_agree = sum(rc["confusion"][k][k] for k in ("Settles quickly", "Stays open") if k in rc["confusion"])
    seg = "".join(f'<span style="flex:{n};background:{c};color:{t}">{n}</span>' for n, c, t in ((mc["Full match"], "#20a464", "#fff"), (mc["Partial match"], "#f5b83d", "#3a2a00"), (mc["Non-match"], "#e2694f", "#fff")) if n)
    body += f"""
<p>To test the engine against human judgement, a golden set of {n_g} items from the dataset was labelled by hand: sentiment, settling speed and a short problem label. The engine analysed the same {n_g} items and its answers were compared with the hand labels, item by item.</p>
<div class="keep"><div class="seg">{seg}</div>
<div class="three">
  <div class="tile"><b>{mc['Full match']}</b><small>Full match: every label agrees</small></div>
  <div class="tile"><b>{mc['Partial match']}</b><small>Partial match: some labels agree</small></div>
  <div class="tile"><b>{mc['Non-match']}</b><small>Non-match: no label agrees</small></div>
</div></div>
{table(["Measure", "Agreement", "Detail"], [["Sentiment", f'<b>{sc["agree"]} of {sc["compared"]} ({sc["agreement_pct"]:.0f}%)</b>', f'{sc["kappa"]} agreement beyond chance; {sc["agreement_pct_excluding_mixed"]:.0f}% when items the human labelled Mixed are left out'], ["Settling speed", f'<b>{rc["agree"]} of {rc["compared"]} ({rc["agreement_pct"]:.0f}%)</b>', f'{rc["kappa"]} agreement beyond chance'], ["Settling speed, where both made a call", f'<b>{both_agree} of {rc["both_classified"]} ({rc["agreement_pct_when_both_classified"]:.0f}%)</b>', "Items where neither the human nor the engine said Insufficient Evidence"]])}
<div class="box"><b>How to read this.</b> {mc["Full match"]} of {n_g} items ({pct(mc["Full match"], n_g)}) matched on every label, and {mc["Full match"] + mc["Partial match"]} of {n_g} ({pct(mc["Full match"] + mc["Partial match"], n_g)}) matched on at least one. <i>Agreement beyond chance</i> is a score where 0 means no better than guessing and 1 means perfect agreement. The set is small and labelled by one person, so it shows where the engine and a reader agree and differ rather than giving an accuracy figure for every item.</div>
<div class="grid2"><div><p class="lab">Sentiment: human (rows) and engine (columns)</p>{conf_table(sc["confusion"], sent_labels)}</div><div><p class="lab">Settling speed: human (rows) and engine (columns)</p>{conf_table(rc["confusion"], ret_labels)}</div></div>
"""

if HAS_G:
    sd = [r for r in rows if r["sentiment_match"] is False]
    more_neg = [r for r in sd if r["engine_sentiment"] in ("Negative", "Mixed") and r["human_sentiment"] in ("Neutral", "Positive")]
    pred = [r for r in rows if r["return_match"] is False and r["human_return"] == "Insufficient Evidence" and r["engine_return_basis"] == "Inferred"]
    said = [r for r in rows if r["engine_return_basis"] in ("Stated", "Signalled") and r["human_return"] and r["engine_return"]]
    said_ok = sum(1 for r in said if r["human_return"] == r["engine_return"])
    obs = []
    if sd:
        obs.append(f"The engine and the labeller read the mood differently on {len(sd)} of {n_g} items. {"In all of them" if len(more_neg) == len(sd) else f"In {len(more_neg)} of them"} the engine read the item as more negative than the labeller did.")
    if pred:
        obs.append(f"On {len(pred)} items the labeller said Insufficient Evidence for settling speed, because the text does not say how fast money was settled. The engine still gave a prediction from the stars and tone (Inferred).")
    if said:
        obs.append(f"When the text itself says how fast money was settled, the engine agreed with the labeller on {said_ok} of {len(said)} items.")
    body += f"""
<h3>Key observations</h3><ul>{"".join(f"<li>{E(o)}</li>" for o in obs)}</ul>
"""

body += f"""
{sec(5, "Safeguards built into the engine")}
<ul>
<li><b>Traceable by design.</b> Every theme, score and quote links back to an item ID, its source and its URL, so a reader can open the original.</li>
<li><b>Quotes checked word for word.</b> All {V['quotes']['total']} quotes shown on the website were tested to appear exactly in the original ({V['quotes']['verified']} of {V['quotes']['total']} passed). In live answers and uploaded files, a quote that is not word for word is replaced by the opening of the item itself, and citations that cannot be verified are dropped.</li>
<li><b>Numbers come from code.</b> Counts, percentages and sentiment totals are calculated in code and never written by the model; any generated sentence that contains a number is discarded.</li>
<li><b>Evidence kept apart.</b> Stated, Signalled and Inferred readings are shown separately with a confidence, so the strongest evidence is never blended with the weakest.</li>
<li><b>Evidence and hypotheses kept apart.</b> Root causes, proposals and mechanisms are labelled as hypotheses.</li>
<li><b>Honest answers.</b> Answers in Ask Questions cite items that were retrieved and verified; when none can be verified, or the question is outside the data, the engine says so.</li>
<li><b>Secure and monitored.</b> Credentials stay on the backend and are removed from logs. AI usage is tracked per request, and {V['tests']['automated_tests']} automated tests cover data integrity, the API and uploads.</li>
</ul>

{sec(6, "Improvements identified")}
<p>Based on the golden-set results, these are the next improvements. They are planned, and will be reported as complete only after they are built and retested.</p>
<ul>
{"<li>Make the engine more willing to answer Insufficient Evidence for settling speed when the text does not say how fast money was settled, instead of predicting from stars and tone.</li><li>Treat feature requests and questions as neutral unless the writer shows a feeling.</li>" if HAS_G else "".join(f"<li>Tighten the rule for “{E(r['issue'])}” (precision {r['precision_pct']}%), then re-read a fresh sample of its matches.</li>" for r in weak)}
<li>Have a second person re-read the settling-speed statements, roles and quotes that one analyst labelled.</li>
<li>Enlarge the golden set and add a second labeller, to measure agreement between people as well.</li>
<li>Retest the same {n_g if HAS_G else 20} items after every change to confirm the results improve.</li>
<li>Join the findings with primary research (a survey and interviews) to reach the people who settled quietly and left no post.</li>
</ul>

{sec(7, "Limitations")}
<ul>
<li><b>What the sample represents.</b> Google Play supplies {LM['google_play_dominance']['pct']:.0f}% of the items. {E(LM['google_play_dominance']['note'])}</li>
<li><b>Public posts lean to strong feeling.</b> {E(LM['negative_representation']['note'])}</li>
<li><b>Tags are keywords.</b> {E(LM['missing_group_and_method']['note'])}</li>
<li><b>Reddit.</b> {E(LM['reddit_text']['note'])}</li>
<li><b>One reader.</b> {E(lim['method_limitations']['not_validated'])}</li>
</ul>

{sec(8, "Supporting artifacts")}
{table(["Artifact", "What it is", "Open"], [
    ["<b>Live app</b>", "The Discovery Engine website: overview, analysis, AI Evidence Log, golden data set, workflow and Ask Questions", f'<a href="{SITE}">Open the app</a>' if SITE else "Added after deployment"],
    ["<b>Dataset</b>", f"splitwise_discovery_master.csv: {num(N)} items, each with its source link", link("/downloads/dataset", "Download CSV")],
    *([["<b>Golden set</b>", f"golden_data_set.csv: the {n_g} items labelled by hand (results: {mc['Full match']} full, {mc['Partial match']} partial, {mc['Non-match']} non-match)", link("/downloads/golden-set", "Download CSV")]] if HAS_G else []),
    ["<b>This log</b>", "AI Evidence Log (PDF)", link("/downloads/evidence-log.pdf", "Open PDF")],
])}
"""

if HAS_G:
    non_full = [r for r in rows if r["match_status"] != "Full match"]

    def card(r, n):
        txt = " ".join(r["review_text"].split())
        w = WHY.get(r["review_id"])
        why_html = f'<div class="box"><b>{E(w[0])}, and why.</b> {E(w[1])}</div>' if w else ""
        tone = {"Partial match": "mid", "Non-match": "low"}.get(r["match_status"], "ok")
        basis_txt = f' ({E(r["engine_return_basis"])})' if r["engine_return_basis"] not in (None, "None") else ""
        return f'''<div class="ex"><div class="exh"><b>{n}. {E(r["review_id"])}</b><span class="pill {tone}">{E(r["match_status"])}</span></div>
<p class="lab">Original text</p><p class="qt">“{E(txt[:330])}{"…" if len(txt) > 330 else ""}”</p>
<div class="two"><div><p class="lab">Human labels</p><p>Sentiment <b>{E(r["human_sentiment"] or "–")}</b><br>Settling speed <b>{E(r["human_return"] or "–")}</b></p></div>
<div><p class="lab">Engine</p><p>Sentiment <b>{E(r["engine_sentiment"] or "–")}</b><br>Settling speed <b>{E(r["engine_return"] or "–")}</b>{basis_txt}<br><span class="soft">Themes: {E(", ".join(r["engine_themes"]) or "–")}</span></p></div></div>
<p class="note">Sentiment {"matched" if r["sentiment_match"] else "differed"} · Settling speed {"matched" if r["return_match"] else "differed"}</p>{why_html}</div>'''

    body += f"""
{sec(9, "Where we rejected or corrected the AI, and why")}
<p>These are the {len(non_full)} golden-set items where the AI’s reading differed from the hand label. Where the AI was rejected or corrected, the human reading was kept and the reason is given under the item.</p>
{"".join(card(r, i) for i, r in enumerate(non_full, 1))}
"""

doc = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>AI Evidence Log: Splitwise Discovery Engine</title><style>{CSS}</style></head><body>{body}</body></html>'
out_dir = ROOT / "docs"
out_dir.mkdir(exist_ok=True)
html_path = out_dir / "_evidence_log.html"
pdf_path = out_dir / "Splitwise_AI_Evidence_Log.pdf"
html_path.write_text(doc, encoding="utf-8")
chrome = next((p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if Path(p).exists()), None)
if not chrome:
    sys.exit("Chrome or Edge is needed to print the PDF.")
subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf_path}", html_path.as_uri()], check=True, timeout=120, capture_output=True)
if os.environ.get("KEEP_HTML"):
    Path(os.environ["KEEP_HTML"]).write_text(doc, encoding="utf-8")
html_path.unlink()
print("written", pdf_path, pdf_path.stat().st_size, "bytes")
