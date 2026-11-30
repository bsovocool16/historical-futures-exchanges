"""How big is the grade premium in the hub-vs-Chicago wheat gaps?

    python3 scripts/analysis/grade_premium.py

Background: docs/grading_rules.md. Chicago (Illinois) grades had no test-weight
floor; Minneapolis/Duluth (Minnesota) No. 1 Northern needed 57 lb, Milwaukee
No. 2 spring 56 lb (to 1895), Cincinnati No. 2 red 58 lb. This script asks
whether those rule differences show up in prices, three ways:

1. Within-market grade steps (what one grade step is worth on the same day,
   same place): Minneapolis cash No. 1 Hard - No. 1 Northern and No. 1 Northern -
   No. 2 Northern (daily); Chicago cash No. 1 Northern - No. 2 Northern and
   No. 1 Northern - No. 2 red (weekly, 1898-1900); Chicago cash No. 1 Northern -
   No. 2 spring (daily, Oct-Dec 1897 only).
2. Hubs whose grade rules are stricter than Chicago's but whose freight to
   Chicago is small or well measured: Milwaukee (No. 2 spring, 56 lb),
   Duluth (No. 1 Northern, 57 lb), Cincinnati (No. 2 red, 58 lb). Deviations are
   read from data/processed/terrain_deviation.csv and terrain_par_deviation.csv
   (hub price minus Chicago +/- freight).
3. Minneapolis vs Duluth, same day, same delivery month: both No. 1 Northern
   under the same Minnesota rules, so grade drops out entirely.

Also joins the Milwaukee grade-share table (share of inspected spring wheat
grading No. 1 / No. 2 / No. 3 / lower, by year) to the yearly Minneapolis
deviation, as a crude test of whether poor-quality crops widen the gap.

Writes data/processed/grade_premium_summary.csv (one row per measure and year).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data/processed"
REF = ROOT / "data/reference"

MPLS_IDS = ["coo_3192409632", "annualreportofmi00cham", "hvd_hb2uye"]
DLTH_IDS = ["chi_52060558"]


def _load(patterns):
    frames = []
    for f in sorted(P.glob("daily_prices_*.csv")):
        if any(p in f.name for p in patterns):
            frames.append(pd.read_csv(f, dtype={"contract_month": str}))
    return pd.concat(frames, ignore_index=True)


def _daily_mean(d):
    d = d[pd.to_numeric(d.price, errors="coerce").notna()].copy()
    d["price"] = d.price.astype(float)
    return d


def _rows(measure, series, unit="c/bu", note=""):
    s = series.dropna()
    out = []
    for year, v in s.groupby(s.index.get_level_values("date").str[:4]):
        out.append(dict(measure=measure, year=int(year), n=len(v), median=round(v.median(), 3),
                        mean=round(v.mean(), 3), unit=unit, note=note))
    return out


def within_market():
    rows = []
    # Minneapolis cash grade steps (daily)
    m = _daily_mean(_load(MPLS_IDS))
    m = m[(m.market == "cash") & (m.commodity == "wheat")]
    piv = m.groupby(["date", "grade"]).price.mean().unstack()
    piv.index.name = "date"
    rows += _rows("MPLS cash No. 1 Hard - No. 1 Northern", piv["No. 1 Hard"] - piv["No. 1 Northern"])
    rows += _rows("MPLS cash No. 1 Northern - No. 2 Northern", piv["No. 1 Northern"] - piv["No. 2 Northern"])

    # Chicago weekly cash (1898-1900 for the northern grades)
    w = pd.read_csv(P / "weekly_cash_cbot.csv")
    wp = w.groupby(["date", "grade"]).price.mean().unstack()
    wp.index.name = "date"
    rows += _rows("CBOT weekly cash No. 1 Northern - No. 2 Northern",
                  wp["No. 1 northern spring"] - wp["No. 2 northern spring"])
    rows += _rows("CBOT weekly cash No. 1 Northern - No. 2 red winter",
                  wp["No. 1 northern spring"] - wp["No. 2 red winter"])

    # Chicago daily cash, Oct-Dec 1897 (Leiter's December corner)
    c = _daily_mean(_load(["annualreportoftr4018chic"]))
    c = c[(c.market == "cash")]
    cp = c.groupby(["date", "grade"]).price.mean().unstack()
    cp.index.name = "date"
    rows += _rows("CBOT daily cash No. 1 Northern - No. 2 spring", cp["No. 1 northern spring"] - cp["No. 2 spring"],
                  note="Oct-Dec 1897 only; Leiter's December corner was on contract wheat (No. 1 Northern)")
    rows += _rows("CBOT daily cash No. 2 red winter - No. 2 spring", cp["No. 2 red winter"] - cp["No. 2 spring"],
                  note="Oct-Dec 1897 only")
    return rows


def stricter_hubs():
    rows = []
    t = pd.read_csv(P / "terrain_deviation.csv", dtype={"contract_month": str})
    labels = {"MILW": "MILW futures - (CBOT futures - freight): Milwaukee grade stricter (56 lb No. 2 spring to 1895)",
              "DLTH": "DLTH futures - (CBOT futures - freight): Minnesota No. 1 Northern (57 lb)",
              "MPLS": "MPLS futures - (CBOT futures - 7.5c tariff): Minnesota No. 1 Northern (57 lb)"}
    for hub, label in labels.items():
        s = t[t.hub == hub].set_index("date").deviation
        rows += _rows(label, s)
    par = pd.read_csv(P / "terrain_par_deviation.csv")
    for (hub, grade), g in par.groupby(["hub", "grade"]):
        s = g.set_index("date").deviation
        rows += _rows(f"{hub} cash {grade} - (CBOT cash same grade +/- freight), weekly", s)
    return rows


def mpls_vs_duluth():
    def fut(ids, keep):
        d = _daily_mean(_load(ids))
        d = d[(d.market == "future") & d.grade.fillna("").map(keep)
              & d.price_type.isin(["close", "quote", "range_low", "range_high"])]
        return d.groupby(["date", "contract_month"]).price.mean()
    dl = fut(DLTH_IDS, lambda g: g == "No. 1 Northern")
    mp = fut(MPLS_IDS, lambda g: "Northern" in g or g == "")
    s = (mp - dl).dropna()
    return _rows("MPLS futures - DLTH futures, same day and month (both Minnesota No. 1 Northern)", s)


def quality_years(summary):
    q = pd.read_csv(REF / "milwaukee_spring_wheat_grade_shares.csv")
    q["pct_no2_or_better"] = q.pct_no1_spring + q.pct_no2_spring
    dev = summary[summary.measure.str.startswith("MPLS futures - (CBOT")][["year", "median"]]
    j = dev.merge(q, on="year")
    r1 = j["median"].corr(j.pct_no2_or_better)
    r2 = j["median"].corr(j.pct_no1_spring)
    print(f"Yearly MPLS deviation vs Milwaukee share graded No. 2 or better: r = {r1:.2f} (n = {len(j)})")
    print(f"Yearly MPLS deviation vs Milwaukee share graded No. 1:           r = {r2:.2f}")
    return [dict(measure="corr(MPLS yearly median deviation, MILW share No. 2 or better)", year=None, n=len(j),
                 median=round(r1, 3), mean=None, unit="r", note="crude; calendar years; Milwaukee shares as quality proxy"),
            dict(measure="corr(MPLS yearly median deviation, MILW share No. 1)", year=None, n=len(j),
                 median=round(r2, 3), mean=None, unit="r", note="")]


def main():
    rows = within_market() + stricter_hubs() + mpls_vs_duluth()
    out = pd.DataFrame(rows)
    out = pd.concat([out, pd.DataFrame(quality_years(out))], ignore_index=True)
    out.to_csv(P / "grade_premium_summary.csv", index=False)
    with pd.option_context("display.width", 200, "display.max_colwidth", 70, "display.max_rows", 200):
        print(out.pivot_table(index="measure", columns="year", values="median").round(2).T.to_string())


if __name__ == "__main__":
    main()
