"""Build a volume-level inventory of exchange annual reports from a HathiTrust hathifile.

Hathifiles are HathiTrust's published bulk catalog dumps
(https://www.hathitrust.org/hathifiles). Stream one in:

    curl -s https://www.hathitrust.org/files/hathifiles/hathi_full_20261101.txt.gz \
      | python3 scripts/inventory/hathi_inventory.py - > data/interim/hathi_volumes.csv

or pass a local .txt.gz / pre-grepped .tsv path. No HathiTrust web pages are fetched.
"""
import csv, gzip, io, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exchanges import EXCHANGES, SERIES_TITLE, EXCLUDE_TITLE, match_exchange

# hathifile column order (https://www.hathitrust.org/hathifiles_description)
COLS = ["htid", "access", "rights", "ht_bib_key", "description", "source", "source_bib_num",
        "oclc_num", "isbn", "issn", "lccn", "title", "imprint", "rights_reason_code",
        "rights_timestamp", "us_gov_doc_flag", "rights_date_used", "pub_place", "lang",
        "bib_fmt", "collection_code", "content_provider_code", "responsible_entity_code",
        "digitization_agent_code", "access_profile_code", "author"]
PREFILTER = re.compile(r"board of trade|chamber of commerce|grain exchange|merchants'? exchange|produce exchange|corn exchange|commercial exchange", re.I)
YEAR = re.compile(r"(?<!\d)(1[89]\d\d)(?:\s*[-/]\s*(\d{2,4}))?(?!\d)")


def years_of(desc, date_used):
    """Years covered, from the volume's enumeration/chronology string only.

    rights_date_used is not used: for serials it is often a placeholder
    (e.g. 1945 for every undated 'v.1'). Two-digit range ends ('1913-18')
    are expanded.
    """
    ys = []
    for a, b in YEAR.findall(desc or ""):
        a = int(a); ys.append(a)
        if b:
            b = int(b) if len(b) == 4 else (a // 100) * 100 + int(b) if len(b) == 2 else None
            if b and a <= b <= a + 30:
                ys.append(b)
    ys = [y for y in ys if 1840 <= y <= 1999]
    if ys:
        return min(ys), max(ys), "description"
    return None, None, "none"


def open_input(path):
    if path == "-":
        raw = sys.stdin.buffer
        head = raw.peek(2)[:2] if hasattr(raw, "peek") else b""
        if head == b"\x1f\x8b":
            return io.TextIOWrapper(gzip.GzipFile(fileobj=raw), encoding="utf-8", errors="replace")
        return io.TextIOWrapper(raw, encoding="utf-8", errors="replace")
    if path.endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8", errors="replace")
    return open(path, encoding="utf-8", errors="replace")


def main(path):
    w = csv.writer(sys.stdout)
    w.writerow(["exchange", "htid", "access", "rights", "ht_bib_key", "description", "year_start",
                "year_end", "year_source", "title", "author", "url", "catalog_url"])
    for line in open_input(path):
        if not PREFILTER.search(line):
            continue
        r = line.rstrip("\n").split("\t")
        if len(r) < len(COLS):
            continue
        rec = dict(zip(COLS, r))
        title, author = rec["title"], rec["author"]
        code = match_exchange(author + " " + title)
        if not code or EXCLUDE_TITLE.search(title) or not SERIES_TITLE.search(title.strip()):
            continue
        y0, y1, ysrc = years_of(rec["description"], rec["rights_date_used"])
        w.writerow([code, rec["htid"], rec["access"], rec["rights"], rec["ht_bib_key"],
                    rec["description"], y0, y1, ysrc, title, author,
                    f"https://hdl.handle.net/2027/{rec['htid']}",
                    f"https://catalog.hathitrust.org/Record/{rec['ht_bib_key']}"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "-")
