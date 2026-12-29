"""Turns the Reddit threads saved by hand (research/reddit_saved/*.txt) into dataset items.

Reddit's API access was not granted, so threads were opened in a browser and copied by hand.
Each saved file has the thread link on line 1 and a one-line description on line 2; the post and the kept
comments are separated by a line holding only '---'. Usernames, votes, ads and jokes were removed when saving.

Run:  python scripts/reddit_import.py "<folder with the .txt files>"
Writes raw/reddit.json (everything copied) and adds the selected items to raw/final_verified.json.
The selection below was made by reading every saved piece: only pieces that describe how someone
paid, waited, reminded, settled, tracked or felt about it are kept; one-line app tips and jokes are not.
Safe to run again: items already in final_verified.json are skipped."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDED = "2026-12-29"

# thread number -> indexes of the pieces kept (0 is the post itself)
KEEP = {
    "001": [0, 3, 15, 18, 19],
    "002": [0, 1, 4, 5, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 27, 28, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 41],
    "003": [0, 3, 4, 5, 8, 10, 11, 12, 14, 15, 16, 17],
    "004": [0, 1, 2, 3, 4, 6, 7, 9],
    "005": [0, 2, 3, 5, 6, 7, 9],
    "006": [0, 1, 5, 6, 9, 12, 15, 18, 23],
    "007": [0, 2, 5, 6, 8, 9, 11, 14, 15, 17, 19, 21, 22, 24, 25, 26, 28, 30, 31, 34],
    "008": [0, 2, 4, 5, 6, 7, 8, 9, 12, 16, 17, 19, 20, 21],
    "009": [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 16, 17, 19, 20, 21],
    "010": [0, 1, 3, 4, 5, 6, 7, 10, 11, 12, 13, 15, 16, 17],
    "011": [0, 1, 2, 5, 6, 7, 9, 10, 11, 12, 13],
    "012": [0, 1, 2, 6, 7, 8, 9, 10, 13, 14, 15],
    "013": [0, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20],
}


def parse(folder):
    pieces = []
    for f in sorted(Path(folder).glob("0*.txt")):
        num = f.name[:3]
        lines = f.read_text(encoding="utf-8").split("\n")
        url = next(re.sub(r"^URL:\s*", "", ln).strip() for ln in lines[:4] if "https://www.reddit.com/" in ln)
        d_i = next(i for i, ln in enumerate(lines[:6]) if re.match(r"r/\w+", ln))
        sub = re.match(r"(r/\w+)", lines[d_i]).group(1)
        body = "\n".join(lines[d_i + 1:]).strip()
        for i, p in enumerate(p.strip() for p in re.split(r"\n---\n", body)):
            if not p:
                continue
            op = p.startswith("[OP]")
            text = re.sub(r"^\[OP\]\s*", "", p).strip()
            pieces.append({"thread": num, "i": i, "url": url, "subreddit": sub, "op_reply": op, "type": "post" if i == 0 else "comment", "text": text})
    return pieces


def main():
    folder = sys.argv[1]
    pieces = parse(folder)
    (ROOT / "raw" / "reddit.json").write_text(json.dumps(pieces, ensure_ascii=False, indent=0), encoding="utf-8")
    fv_path = ROOT / "raw" / "final_verified.json"
    fv = json.loads(fv_path.read_text(encoding="utf-8"))
    have = {x["id"] for x in fv}
    add = []
    for p in pieces:
        if p["i"] not in KEEP.get(p["thread"], []):
            continue
        rid = f"rd_{p['thread']}_{p['i']:02d}"
        if rid in have:
            continue
        add.append({"id": rid, "source": "Reddit", "text": p["text"], "date": "", "rating": None, "url": p["url"],
                    "meta": {"subreddit": p["subreddit"], "type": p["type"], "op_reply": p["op_reply"], "link_level": "thread"},
                    "tier": "B", "added": ADDED})
    fv.extend(add)
    fv_path.write_text(json.dumps(fv, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(pieces), "pieces copied;", len(add), "added; total items", len(fv))


if __name__ == "__main__":
    main()
