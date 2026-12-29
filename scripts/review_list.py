"""Review a custom list of queue indices. `show LIST.json off n` / `apply LIST.json off n keep=..|drop=..` (indices are positions inside the list slice)."""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
q = json.load(open("raw/review_queue.json", encoding="utf-8")); D = "raw/review_decisions.json"
dec = json.load(open(D, encoding="utf-8"))
cmd, lst, off, n = sys.argv[1], json.load(open(sys.argv[2])), int(sys.argv[3]), int(sys.argv[4])
sl = lst[off:off + n]
if cmd == "show":
    print(f"list slice {off}-{off+len(sl)-1} of {len(lst)}")
    for k, i in enumerate(sl):
        r = q[i]; tag = f"{r['rating']}*" if r["rating"] else r["meta"].get("publisher_type", r["meta"].get("group", "")[:6])
        print(f"{k}|{tag}|{r['text'].replace(chr(10), ' ')[:200]}")
else:
    mode, ids = sys.argv[5].split("=", 1); ids = {int(x) for x in ids.split(",") if x.strip()}
    for k, i in enumerate(sl):
        dec[q[i]["id"]] = {"keep": (k in ids) if mode == "keep" else (k not in ids), "batch": "list"}
    json.dump(dec, open(D, "w", encoding="utf-8"))
    print("decided", len(dec), "kept", sum(v["keep"] for v in dec.values()))
