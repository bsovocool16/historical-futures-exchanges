"""Score each full-view volume in sources/inventory.csv for daily futures tables and freight-rate tables.

Page text comes from:
  - HathiTrust: HTRC Extracted Features 2.0 (per-page token counts),
    https://data.analytics.hathitrust.org/features-2020.03/
  - Internet Archive: the OCR text served at archive.org/stream/<id>/<id>_djvu.txt

Signals come from page headings and titles ("daily record of the ... market", "range of
prices for future delivery", "freight rates"), not table cells: many daily tables are
printed sideways and their OCR is unreadable. These are screening scores, not proof;
a volume is only confirmed once someone opens it (the `checked` column).

    python3 scripts/inventory/content_signals.py > data/interim/content_signals.csv
    python3 scripts/inventory/content_signals.py --ids mdp.39015069428442 ...
"""
import bz2, csv, json, os, re, sys, time, urllib.request, concurrent.futures as cf, html

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE = os.path.join(ROOT, "data", "raw", "ef")
UA = {"User-Agent": "historical-futures-inventory/0.1 (research)"}
MONTHS = {"jan", "january", "feb", "february", "mar", "march", "april", "apr", "may", "june", "july",
          "aug", "august", "sept", "sep", "september", "oct", "october", "nov", "november", "dec", "december"}
FUT = re.compile(r"^(futures?|options?|deliver(y|ies)|seller|buyer)$")
NUM = re.compile(r"^[\d½¼¾⅛⅜⅝⅞/.,@-]+$")


def ef_url(htid):
    lib, rest = htid.split(".", 1)
    clean = rest.replace(":", "+").replace("/", "=").replace(".", ",")
    return f"https://data.analytics.hathitrust.org/features-2020.03/{lib}/{clean[::3]}/{lib}.{clean}.json.bz2"


def fetch(url, path):
    if os.path.exists(path):
        return open(path, "rb").read()
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                data = r.read()
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "wb").write(data)
            return data
        except Exception as e:
            err = e
            time.sleep(2 * (attempt + 1))
    raise err


def pages_hathi(htid):
    data = fetch(ef_url(htid), os.path.join(CACHE, htid.replace("/", "=") + ".json.bz2"))
    vol = json.loads(bz2.decompress(data))
    for p in vol["features"]["pages"]:
        body = (p.get("body") or {}).get("tokenPosCount") or {}
        yield {t.lower(): sum(c.values()) for t, c in body.items()}


def pages_ia(ident):
    raw = fetch(f"https://archive.org/stream/{ident}/{ident}_djvu.txt",
                os.path.join(CACHE, "ia", ident + ".html")).decode("utf-8", "replace")
    m = re.search(r"<pre>(.*)</pre>", raw, re.S)
    text = html.unescape(m.group(1)) if m else raw
    chunks = text.split("\f") if text.count("\f") > 20 else [text[i:i + 3500] for i in range(0, len(text), 3500)]
    for ch in chunks:
        d = {}
        for t in re.findall(r"[A-Za-z]+|[\d½¼¾⅛⅜⅝⅞/.,-]+", ch):
            t = t.lower(); d[t] = d.get(t, 0) + 1
        yield d


def score(pages):
    """Title/heading signals per page. Bag-of-words only, because many daily tables are
    printed sideways and their cell OCR is unusable; the table titles survive."""
    n = daily = futtab = frt = futw = 0
    for d in pages:
        n += 1
        g = lambda *ks: sum(d.get(k, 0) for k in ks)
        months = sum(c for t, c in d.items() if t in MONTHS)
        fut = g("futures", "future", "options", "option", "delivery")
        futw += fut
        if g("daily") and g("prices", "price", "market", "closing", "quotations", "record", "range"):
            daily += 1
        if fut and months and g("price", "prices", "closing", "highest", "lowest", "range", "opening"):
            futtab += 1
        if g("freight", "freights") and g("rate", "rates", "tariff", "charges"):
            frt += 1
    return n, daily, futtab, futw, frt


def classify(daily, futtab, futw, frt):
    fut = "likely" if (daily >= 6 and futw >= 5) or futtab >= 12 else "possible" if daily >= 3 or futtab >= 3 else "not found"
    fr = "likely" if frt >= 3 else "possible" if frt >= 1 else "not found"
    return fut, fr


def run(row):
    try:
        pages = pages_hathi(row["identifier"]) if row["holder"] == "HathiTrust" else pages_ia(row["identifier"])
        return (row, *score(pages), "")
    except Exception as e:
        return row, 0, 0, 0, 0, 0, f"error: {e}"


def main(argv):
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "sources", "inventory.csv"))) if r["access"] == "full"]
    if "--ids" in argv:
        want = set(argv[argv.index("--ids") + 1:])
        rows = [r for r in rows if r["identifier"] in want]
    seen, todo = set(), []
    for r in rows:  # one fetch per volume even when a bound run covers several years
        if r["identifier"] not in seen:
            seen.add(r["identifier"]); todo.append(r)
    w = csv.writer(sys.stdout)
    w.writerow(["identifier", "holder", "pages", "daily_pages", "futures_table_pages", "futures_words",
                "freight_rate_pages", "futures_screen", "freight_screen", "error"])
    with cf.ThreadPoolExecutor(4) as ex:
        for row, n, daily, futtab, futw, frt, err in ex.map(run, todo):
            fut, fr = classify(daily, futtab, futw, frt) if not err else ("", "")
            w.writerow([row["identifier"], row["holder"], n, daily, futtab, futw, frt, fut, fr, err]); sys.stdout.flush()


if __name__ == "__main__":
    main(sys.argv[1:])
