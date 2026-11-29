"""Exchange definitions shared by the inventory scripts.

Each exchange has a code (matching sources/inventory.csv), a display name,
and a regex matched against HathiTrust/IA author+title text that identifies
the exchange's annual report / trade-and-commerce series.
"""
import re

EXCHANGES = {
    "CBOT": ("Chicago Board of Trade",
             r"board of trade of the city of chicago|chicago board of trade|trade and commerce of chicago"),
    "MPLS": ("Minneapolis Chamber of Commerce / Grain Exchange",
             r"minneapolis (chamber of commerce|grain exchange)|chamber of commerce of minneapolis|trade and commerce of minneapolis|board of trade of minneapolis"),
    "MILW": ("Milwaukee Chamber of Commerce",
             r"milwaukee chamber of commerce|chamber of commerce of the city of milwaukee|milwaukee \(wis\.\)\.? chamber of commerce|trade and commerce of milwaukee"),
    "STL":  ("St. Louis Merchants' Exchange",
             r"merchants'? exchange of st\.? louis|(st\.?|saint) louis \(mo\.\)\.? merchants'? exchange|trade and commerce of (st\.?|saint) louis"),
    "KC":   ("Kansas City Board of Trade",
             r"board of trade of kansas city|kansas city board of trade"),
    "DLTH": ("Duluth Board of Trade",
             r"duluth board of trade|board of trade of (the city of )?duluth|duluth \(minn\.\)\.? board of trade"),
    "TOL":  ("Toledo Produce Exchange",
             r"toledo produce exchange|produce exchange.*toledo|city of toledo / compiled for the produce exchange"),
    "CIN":  ("Cincinnati Chamber of Commerce and Merchants' Exchange",
             r"cincinnati.{0,12}chamber of commerce|trade and commerce of cincinnati|cincinnati board of trade"),
    "OMA":  ("Omaha Grain Exchange",
             r"omaha grain exchange"),
    "PEO":  ("Peoria Board of Trade", r"peoria board of trade|board of trade of peoria"),
    "DET":  ("Detroit Board of Trade", r"detroit board of trade|board of trade of detroit"),
    "BUF":  ("Buffalo Merchants' / Corn Exchange", r"buffalo (merchants'? exchange|corn exchange|board of trade)"),
    "NYPE": ("New York Produce Exchange", r"new york produce exchange"),
    "BAL":  ("Baltimore Chamber of Commerce / Corn and Flour Exchange", r"baltimore (chamber of commerce|corn and flour exchange)"),
    "PHI":  ("Philadelphia Commercial Exchange", r"philadelphia commercial exchange|commercial exchange of philadelphia"),
    "SF":   ("San Francisco Produce / Merchants' Exchange", r"san francisco (produce|merchants'?|chamber of commerce)"),
    "LOU":  ("Louisville Board of Trade", r"louisville board of trade"),
}

# Titles that mark the annual statistical series (vs one-off pamphlets).
SERIES_TITLE = re.compile(
    r"annual (report|statement|statistical)|statistical (annual|report)|trade and commerce|^report\.?$|^annual report\.?$",
    re.I)
EXCLUDE_TITLE = re.compile(
    r"symposium|banquet|relief committee|flood of|excursion|street cleaning|building program|industrial exposition|"
    r"conference|water power|traffic control|gas problem|survey for the development|mississippi river|terminals|"
    r"daily market reporter|hispanic", re.I)

COMPILED = {k: re.compile(v, re.I) for k, (_, v) in EXCHANGES.items()}


def match_exchange(text):
    for code, rx in COMPILED.items():
        if rx.search(text):
            return code
    return None
