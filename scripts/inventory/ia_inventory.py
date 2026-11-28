"""Volume-level inventory of exchange annual reports on the Internet Archive.

Uses only the public search (scrape) and metadata APIs on archive.org:
    python3 scripts/inventory/ia_inventory.py > data/interim/ia_volumes.csv
No item files are downloaded.
"""
import csv, json, re, sys, os, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exchanges import SERIES_TITLE, EXCLUDE_TITLE, match_exchange

API = "https://archive.org/services/search/v1/scrape"
FIELDS = "identifier,title,creator,date,year,volume,imagecount,publisher,contributor,possible-copyright-status"
QUERY = ('mediatype:texts AND (title:("board of trade" OR "chamber of commerce" OR "grain exchange" '
         'OR "merchants exchange" OR "produce exchange" OR "trade and commerce" OR "commercial exchange") '
         'OR creator:("board of trade" OR "chamber of commerce" OR "grain exchange" OR "merchants exchange" '
         'OR "produce exchange" OR "commercial exchange"))')
YEAR = re.compile(r"(?<!\d)(1[89]\d\d)(?!\d)")


def scrape():
    cursor = None
    while True:
        params = {"q": QUERY, "fields": FIELDS, "count": 5000}
        if cursor:
            params["cursor"] = cursor
        url = API + "?" + urllib.parse.urlencode(params)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "historical-futures-inventory/0.1"}), timeout=60) as r:
            d = json.load(r)
        yield from d.get("items", [])
        cursor = d.get("cursor")
        if not cursor:
            return
        time.sleep(1)


def s(v):
    return "; ".join(v) if isinstance(v, list) else (v or "")


def main():
    w = csv.writer(sys.stdout)
    w.writerow(["exchange", "identifier", "title", "creator", "volume", "year_start", "year_end",
                "year_source", "imagecount", "rights", "url"])
    for it in scrape():
        title, creator = s(it.get("title")), s(it.get("creator"))
        code = match_exchange(creator + " " + title + " " + s(it.get("publisher")))
        if not code or EXCLUDE_TITLE.search(title):
            continue
        if not (SERIES_TITLE.search(title) or re.search(r"annual|report|statement", title, re.I)):
            continue
        # Report year: prefer years named in title/volume (the year reported on), else item year.
        ys = [int(y) for y in YEAR.findall(title + " " + s(it.get("volume")))]
        src = "title/volume"
        if not ys and it.get("year"):
            ys, src = [int(str(it["year"])[:4])], "item_year"
        y0, y1 = (min(ys), max(ys)) if ys else (None, None)
        w.writerow([code, it["identifier"], title, creator, s(it.get("volume")), y0, y1,
                    src if ys else "none", it.get("imagecount", ""),
                    s(it.get("possible-copyright-status")),
                    f"https://archive.org/details/{it['identifier']}"])


if __name__ == "__main__":
    main()
