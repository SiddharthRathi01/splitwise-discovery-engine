"""Collect public articles / blog posts / forum threads about splitting shared expenses (India-focused, a few global pieces).
Rules: public pages only, robots.txt respected, no logins. Each paragraph that talks about shared expenses becomes one item
with a link back to the page (plus a text-fragment link that jumps to the paragraph in Chrome/Edge).
Output: raw/articles.json (gitignored)."""
import json
import re
import sys
import time
import urllib.parse
import urllib.robotparser

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (compatible; coursework-research-bot; +public pages only)"

# (url, publisher_type, region). publisher_type: vendor = written by a company that sells a split/payment product,
# editorial = news / magazine / independent blog, forum = user questions and answers, guide = housing/finance guide.
PAGES = [
    ("https://1finance.co.in/magazine/?p=2371", "editorial", "India"),
    ("https://www.billcut.com/blogs/cashless-friendships-borrowing-ruins-bonds", "vendor", "India"),
    ("https://www.billcut.com/blogs/roommates-shared-bills", "vendor", "India"),
    ("https://www.billcut.com/blogs/bill-splitter-apps-for-roommates-in-indian-cities", "vendor", "India"),
    ("https://medium.com/chillr/settling-with-friends-made-easy-with-chillr-43cd39aea814", "vendor", "India"),
    ("https://www.deccanchronicle.com/lifestyle/culture-and-society/110122/money-etiquette-with-acquaintances-and-friends.html", "editorial", "India"),
    ("https://www.indiehackers.com/post/are-apps-like-splitwise-enough-for-real-world-expense-sharing-2e9cc3c8e9", "forum", "Global"),
    ("https://www.stanzaliving.com/blog/splitting-expenses-with-roommates-the-complete-guide-to-shared-living-finances", "guide", "India"),
    ("https://housing.com/news/renting-with-roommates/", "guide", "India"),
    ("https://www.hexahome.in/blog/guides/room-sharing-in-bangalore-guide/", "guide", "India"),
    ("https://www.nobroker.in/forum/how-to-split-rent-with-roommates", "forum", "India"),
    ("https://www.nobroker.in/blog/how-to-split-bills-with-roommate-or-married-couples-or-live-in-couples", "guide", "India"),
    ("https://www.flatx.co/blog/shared-flat-costs-bengaluru-2025", "guide", "India"),
    ("https://www.shriramfinance.in/bbps/articles/upi-split-bills", "guide", "India"),
    ("https://paytm.com/blog/payment-gateway/going-on-a-trip-with-friends-try-paytm-split-bills/", "vendor", "India"),
    ("https://paytm.com/blog/payment-gateway/splitting-rent-and-bills-with-roommates-try-paytm-split-bills/", "vendor", "India"),
    ("https://paytm.com/blog/payments/keeping-your-group-finances-transparent-the-paytm-way-to-split-bills", "vendor", "India"),
    ("https://tricount.com/blog/how-do-you-split-travel-expenses-with-friends-in-india-goa-manali-jaipur", "vendor", "India"),
    ("https://tricount.com/blog/top-splitwise-alternatives-in-india-2025-which-app-should-you-switch-to", "vendor", "India"),
    ("https://www.smartprix.com/bytes/top-bill-splitting-apps-to-divide-expenses-in-india/", "editorial", "India"),
    ("https://www.smartprix.com/bytes/the-best-bill-splitting-apps-for-android-and-ios-to-share-expenses/", "editorial", "India"),
    ("https://www.smartprix.com/bytes/how-to-use-google-pay-to-split-bills-other-expenses/", "editorial", "India"),
    ("https://www.techlusive.in/how-to/split-bills-like-a-pro-using-google-pay-phonepe-and-paytm-heres-how-1341498/", "editorial", "India"),
    ("https://www.phonepe.com/blog/design/phonepes-split-expenses-streamlining-group-transactions-with-ease/", "vendor", "India"),
    ("https://beebom.com/how-split-bills-google-pay", "editorial", "India"),
    ("https://www.finanjo.com/personal-finance/splitwise-alternatives-apps-free-and-paid", "editorial", "Global"),
    ("https://www.hdfcergo.com/blogs/travel-insurance/how-to-split-vacation-costs-with-your-friends", "vendor", "India"),
    ("https://www.refinery29.com/en-au/friendship-money-transactional", "editorial", "Global"),
    ("https://theeverygirl.com/friendship-money-rules/", "editorial", "Global"),
    ("https://stacker.com/stories/personal-finance-investing/when-friends-dont-pay-you-back-money-and-friendship-dilemma", "editorial", "Global"),
    ("https://dc.fortune.com/2025/07/08/gen-z-millennials-debt-group-trips/", "editorial", "Global"),
    ("https://www.scrippsnews.com/politics/economy/friends-owe-you-money-gen-z-goes-into-debt-covering-group-expenses-survey-finds", "editorial", "Global"),
    ("https://www.nerdwallet.com/article/travel/surviving-group-travel-tips", "editorial", "Global"),
    ("https://mic.com/articles/192816/how-to-manage-group-trip-finances-without-nickel-and-diming-your-friends", "editorial", "Global"),
    ("https://use.expensify.com/resource-center/guides/how-to-split-travel-expenses-with-friends", "vendor", "Global"),
    ("https://paypal.com/us/money-hub/article/paying-friends-after-group-trip", "vendor", "Global"),
    ("https://www.ctvnews.ca/canada/article/financial-hiccups-with-roommates-are-inevitable-heres-how-to-minimize-the-drama/", "editorial", "Global"),
]

# Second round (28 Dec): more public pages found by search, including surveys on how fast friends repay. Run with:  python scripts/collect_articles.py more
PAGES_MORE = [
    ("https://fortune.com/2026/07/27/genz-zelle-avoidance-economy-debt-group-expenses/", "editorial", "Global"),
    ("https://www.blackenterprise.com/gen-z-friends-loan-money-group-trips/", "editorial", "Global"),
    ("https://www.moneycrashers.com/roommate-bills-one-payer/", "editorial", "Global"),
    ("https://www.moneycrashers.com/splitwise-review/", "editorial", "Global"),
    ("https://www.moneycrashers.com/managing-money-with-roommates/", "editorial", "Global"),
    ("https://experian.com/blogs/ask-experian/how-to-split-bills-with-roommates", "editorial", "Global"),
    ("https://www.cbsnews.com/news/sharing-expenses-with-roommates-heres-how-to-make-it-work", "editorial", "Global"),
    ("https://www.moneygeek.com/financial-planning/money-management-tips-for-roommates/", "editorial", "Global"),
    ("https://www.bustle.com/life/how-to-ask-someone-to-pay-you-back-without-being-awkward", "editorial", "Global"),
    ("https://www.yahoo.com/now/one-in-four-brits-is-owed-money-by-a-friend-research-shows-092342822.html", "editorial", "Global"),
    ("https://blog.kelley.iu.edu/?p=5192", "editorial", "Global"),
    ("https://blog.turbotax.intuit.com/life/split-bill-with-friends-166701/", "vendor", "Global"),
    ("https://www.yahoo.com/lifestyle/4-readers-reveal-money-ruined-195046739.html", "editorial", "Global"),
    ("https://credit.com/blog/tips-for-splitting-bills-with-roommates-175596", "editorial", "Global"),
    ("https://www.zumper.com/blog/best-apps-splitting-bills-with-roommates/", "vendor", "Global"),
    ("https://homes.ksl.com/blog/why-you-should-use-bill-splitting-apps-to-share-roommate-expenses", "editorial", "Global"),
    ("https://liv.rent/guides/students/roommates/how-to-split-rent-and-utilities-with-roommates", "guide", "Global"),
    ("https://pally.com/guides/split-rent-and-utilities-with-roommates", "vendor", "Global"),
    ("https://www.businessinsider.in/i-never-fight-with-roommates-over-bills-because-of-this-genius-expense-splitting-app/articleshow/57619621.cms", "editorial", "Global"),
    ("https://www.producthunt.com/products/splitwise/reviews", "forum", "Global"),
    ("https://www.producthunt.com/products/splitwise/reviews?page=2", "forum", "Global"),
    ("https://www.wsbtv.com/news/when-friends-dont/NVLI7VQCXA3LJAAU3AURX7KMEY/", "editorial", "Global"),
]
MORE = len(sys.argv) > 1 and sys.argv[1] == "more"
if MORE:
    PAGES = PAGES_MORE

REL = re.compile(r"\b(split|splitting|owe|owes|owed|settle|settled|settling|pay(?:ing)? back|repay|reimburse|share of|"
                 r"flatmates?|roommates?|friends?|trip|group|bill|bills|expenses?|rent|upi|reminder|awkward)\b", re.I)
SKIP = re.compile(r"(cookie|subscribe|newsletter|sign up|privacy policy|all rights reserved|follow us|download the app|terms and conditions)", re.I)

session = requests.Session()
session.headers["User-Agent"] = UA
robots = {}


def allowed(url):
    p = urllib.parse.urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = session.get(base + "/robots.txt", timeout=15)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception:  # noqa: BLE001
            rp.parse([])
        robots[base] = rp
    return robots[base].can_fetch(UA, url)


def fragment_link(url, text):
    words = re.findall(r"[A-Za-z0-9']+", text)[:7]
    if len(words) < 4:
        return url
    return url.split("#")[0] + "#:~:text=" + urllib.parse.quote(" ".join(words))


out, report = [], []
for url, ptype, region in PAGES:
    row = {"url": url, "status": None, "items": 0}
    try:
        if not allowed(url):
            row["status"] = "blocked by robots.txt"
            report.append(row)
            print(row, flush=True)
            continue
        r = session.get(url, timeout=25)
        row["status"] = r.status_code
        if r.status_code != 200:
            report.append(row)
            print(row, flush=True)
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        for t in soup(["script", "style", "nav", "footer", "header", "aside", "form", "noscript"]):
            t.decompose()
        title = (soup.title.get_text(" ", strip=True) if soup.title else "")[:160]
        date = ""
        m = soup.find("meta", {"property": "article:published_time"}) or soup.find("meta", {"name": "date"})
        if m and m.get("content"):
            date = m["content"][:10]
        paras = []
        for el in soup.find_all(["p", "li", "blockquote"]):
            tx = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
            w = len(tx.split())
            if 25 <= w <= 160 and REL.search(tx) and not SKIP.search(tx):
                paras.append(tx)
        seen, kept = set(), []
        for tx in paras:
            k = tx[:80].lower()
            if k not in seen:
                seen.add(k)
                kept.append(tx)
        domain = urllib.parse.urlparse(url).netloc.replace("www.", "")
        for i, tx in enumerate(kept[:18]):
            out.append(dict(source="Article / blog / forum", publisher=domain, publisher_type=ptype, region=region,
                            title=title, date=date, text=tx, url=fragment_link(url, tx), page_url=url,
                            review_id=f"art_{'m' if MORE else ''}{len(out)+1:05d}"))
        row["items"] = min(len(kept), 18)
    except Exception as e:  # noqa: BLE001
        row["status"] = "error " + str(e)[:60]
    report.append(row)
    print(row, flush=True)
    time.sleep(1.2)

json.dump(out, open("raw/articles_more.json" if MORE else "raw/articles.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(report, open("raw/articles_more_report.json" if MORE else "raw/articles_report.json", "w", encoding="utf-8"), indent=1)
print("saved", len(out), "paragraphs from", sum(1 for r in report if r["items"]), "pages", flush=True)
