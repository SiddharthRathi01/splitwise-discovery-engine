"""Manual relevance review. `show N` prints batch N of the review queue; `apply N keep=1,2,3` or `apply N drop=4,5` records decisions.
Relevance test (from the brief): the item must say something about the group-expense journey: adding/recording shared expenses,
balances / who owes whom, settling or not settling, reminders, awkwardness or trust between people, or app features that help or block these."""
import json, os, random, sys
sys.stdout.reconfigure(encoding="utf-8")
Q, D, BS = "raw/review_queue.json", "raw/review_decisions.json", 140
if not os.path.exists(Q):
    c = json.load(open("raw/prefiltered.json", encoding="utf-8"))
    rnd = random.Random(2026)
    order = {("Google Play Store", "A"): 0, ("Google Play Store", "B"): 1, ("Google Play Store", "L"): 2, ("YouTube comment", "A"): 3, ("YouTube comment", "B"): 3,
             ("YouTube comment", "L"): 3, ("Article / blog", "A"): 4, ("Article / blog", "B"): 4}
    rnd.shuffle(c)
    c.sort(key=lambda r: order[(r["source"], r["tier"])])
    json.dump(c, open(Q, "w", encoding="utf-8"), ensure_ascii=False)
q = json.load(open(Q, encoding="utf-8"))
dec = json.load(open(D, encoding="utf-8")) if os.path.exists(D) else {}
cmd, lo = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0
cnt = int(sys.argv[3]) if len(sys.argv) > 3 and cmd == "show" else (int(sys.argv[3]) if len(sys.argv) > 4 else BS)
hi = min(lo + cnt, len(q))
n = lo
if cmd == "show":
    print(f"range {lo}-{hi-1} of {len(q)}  tier mix: {sorted(set(r['source'][:2]+r['tier'] for r in q[lo:hi]))}")
    for i in range(lo, hi):
        r = q[i]; t = r["text"].replace("\n", " ")
        tag = (f"{r['rating']}*" if r["rating"] else r["meta"].get("publisher_type", r["meta"].get("group", "")[:6]))
        print(f"{i-lo}|{tag}|{t[:210]}")
elif cmd == "apply":
    spec = sys.argv[-1]; mode, ids = spec.split("=", 1)
    ids = {int(x) for x in ids.split(",") if x.strip()}
    for i in range(lo, hi):
        keep = (i - lo in ids) if mode == "keep" else (i - lo not in ids)
        dec[q[i]["id"]] = {"keep": keep, "batch": n}
    json.dump(dec, open(D, "w", encoding="utf-8"))
    kept = sum(1 for i in range(lo, hi) if dec[q[i]["id"]]["keep"])
    print(f"range {lo}-{hi-1}: kept {kept} of {hi-lo}; total decided {len(dec)}, total kept {sum(v['keep'] for v in dec.values())}")
elif cmd == "status":
    print(len(q), "in queue;", len(dec), "decided;", sum(v["keep"] for v in dec.values()), "kept")
