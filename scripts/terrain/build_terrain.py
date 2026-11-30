"""Price-dislocation terrain: each hub's wheat futures price against the
law-of-one-price level implied by Chicago plus or minus freight.

    python3 scripts/terrain/build_terrain.py

For every hub in scripts/terrain/hubs.json that has futures rows in
data/processed/daily_prices_*.csv and a freight file, matches each trading day
and delivery month quoted on both the hub and Chicago, and computes

    implied   = Chicago + freight_sign * freight      (cents per bushel)
    deviation = hub price - implied                   (> 0: hill, < 0: depression)

Prices: Chicago is the midpoint of the printed low @ high, or the single quote;
a hub is the close, else the single quote, else the midpoint of a printed
close range, else of a low @ high range. Freight is the first rate type listed
for the hub that has a rate in force that day (published tariff first), and the
type used is kept per row. With "fill_season_median": true, days with no rate
in force (e.g. lake closed) get that year's median of the first rate type,
flagged as assumed.

Writes
  data/processed/terrain_deviation.csv   one row per hub x day x delivery month
  docs/terrain/terrain_data.json         per hub and day: mean over matched
                                         contracts and the nearest delivery
                                         month, for docs/terrain/index.html
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data/processed"
HERE = Path(__file__).resolve().parent
OUT_DIR = ROOT / "docs/terrain"


def load_all():
    frames = [pd.read_csv(f, dtype={"contract_month": str}) for f in sorted(P.glob("daily_prices_*.csv"))]
    d = pd.concat(frames, ignore_index=True)
    d = d[(d.market == "future") & (d.commodity == "wheat") & d.contract_month.notna()]
    return d[~d.note.fillna("").str.contains("old-crop")]


def one_price(d):
    """One price per day x contract from the printed price types, with the type used."""
    piv = d.pivot_table(index=["date", "contract_month"], columns="price_type", values="price", aggfunc="first")
    col = lambda c: piv[c] if c in piv else pd.Series(float("nan"), index=piv.index)  # noqa: E731
    candidates = [
        ("close", col("close")),
        ("quote", col("quote")),
        ("close range midpoint", (col("close_low") + col("close_high")) / 2),
        ("range midpoint", (col("range_low") + col("range_high")) / 2),
        ("low/high midpoint", (col("low") + col("high")) / 2),
    ]
    price = pd.Series(float("nan"), index=piv.index)
    basis = pd.Series("", index=piv.index, dtype=object)
    for name, s in candidates:
        take = price.isna() & s.notna()
        price[take] = s[take]
        basis[take] = name
    return pd.DataFrame({"price": price, "price_basis": basis}).dropna(subset=["price"])


def chicago_price(d, grades):
    c = d[(d.exchange == "CBOT") & d.grade.isin(grades)]
    piv = c.pivot_table(index=["date", "contract_month"], columns="price_type", values="price", aggfunc="first")
    q = piv["quote"] if "quote" in piv else pd.Series(float("nan"), index=piv.index)
    return q.fillna(piv[["range_low", "range_high"]].mean(axis=1)).rename("chicago").dropna()


def freight_for(dates, spec):
    """Freight in force on each date. A spec with "sources" tries each {file, rate_types, ...} in order."""
    if "sources" in spec:
        rate, kind = {}, {}
        for src in spec["sources"]:
            left = [x for x in pd.Series(dates).unique() if x not in rate]
            if not left:
                break
            r, k = freight_for(left, src)
            rate.update(r); kind.update(k)
        return rate, kind
    fr = pd.read_csv(P / spec["file"])
    fr = fr[fr.rate_cents_per_bushel.notna()]
    dts = pd.to_datetime(pd.Series(dates).unique())
    rate, kind = {}, {}
    for x in dts:
        for rt in spec["rate_types"]:
            f = fr[fr.rate_type == rt]
            hit = f[(pd.to_datetime(f.effective_from) <= x) & (x < pd.to_datetime(f.effective_to))]
            if len(hit):
                rate[x.strftime("%Y-%m-%d")] = float(hit.rate_cents_per_bushel.max())
                kind[x.strftime("%Y-%m-%d")] = rt
                break
        else:
            # optional: outside the shipping season, the year's median of the first rate type (an assumption)
            if spec.get("fill_season_median"):
                f = fr[(fr.rate_type == spec["rate_types"][0]) & (fr.effective_from.str[:4] == str(x.year))]
                if len(f):
                    rate[x.strftime("%Y-%m-%d")] = float(f.rate_cents_per_bushel.median())
                    kind[x.strftime("%Y-%m-%d")] = "season median of " + spec["rate_types"][0] + " (assumed)"
    return rate, kind


def load_cfg():
    """hubs.json; with --route duluth, hubs that list "freight_duluth_route" use it instead of "freight"."""
    import sys
    cfg = json.loads((HERE / "hubs.json").read_text())
    alt = "--route" in sys.argv and sys.argv[sys.argv.index("--route") + 1] == "duluth"
    if alt:
        for h in cfg["hubs"]:
            if "freight_duluth_route" in h:
                h["freight"] = h["freight_duluth_route"]
    return cfg, ("_duluthroute" if alt else "")


def main():
    cfg, SUF = load_cfg()
    d = load_all()
    chi = chicago_price(d, cfg["datum"]["futures_grade"])
    rows = []
    for h in cfg["hubs"]:
        if "freight" not in h or "futures_grade" not in h:
            continue
        local = one_price(d[(d.exchange == h["code"]) & d.grade.isin(h["futures_grade"])])
        if local.empty:
            continue
        j = local.join(chi, how="inner").reset_index()
        for m in h.get("mask", []):  # known source misprints, listed in hubs.json
            j = j[~((j.date == m["date"]) & (j.contract_month == m["contract_month"]))]
        rate, kind = freight_for(j.date, h["freight"])
        j["freight"] = j.date.map(rate)
        j["freight_basis"] = j.date.map(kind)
        j = j.dropna(subset=["freight"])
        j["implied"] = j.chicago + h["freight_sign"] * j.freight
        j["deviation"] = j.price - j.implied
        j.insert(0, "hub", h["code"])
        rows.append(j)
    t = pd.concat(rows, ignore_index=True).sort_values(["hub", "date", "contract_month"])
    t = t.rename(columns={"price": "local"})
    t = t[["hub", "date", "contract_month", "local", "price_basis", "chicago", "freight", "freight_basis",
           "implied", "deviation"]]
    t.round(4).to_csv(P / f"terrain_deviation{SUF}.csv", index=False)

    # nearest delivery month: the earliest contract not before the trading month
    t["ym"] = t.date.str[:7]
    front = t[t.contract_month >= t.ym].sort_values("contract_month").groupby(["hub", "date"]).head(1)
    front = front.set_index(["hub", "date"])
    g = t.groupby(["hub", "date"])
    agg = pd.DataFrame({"mean": g.deviation.mean(), "n": g.deviation.size(), "local": g.local.mean(),
                        "chicago": g.chicago.mean(), "freight": g.freight.first(),
                        "fbasis": g.freight_basis.first()})
    agg["front"] = front.deviation
    agg["front_month"] = front.contract_month
    dates = sorted(t.date.unique())
    bases = sorted(t.freight_basis.unique())
    r = lambda v: None if pd.isna(v) else round(float(v), 3)  # noqa: E731
    series = {}
    for code, a in agg.groupby(level="hub"):
        a = a.droplevel("hub").reindex(dates)
        series[code] = {
            "mean": [r(v) for v in a["mean"]], "front": [r(v) for v in a["front"]],
            "front_month": [None if pd.isna(v) else v for v in a["front_month"]],
            "local": [r(v) for v in a["local"]], "chicago": [r(v) for v in a["chicago"]],
            "freight": [r(v) for v in a["freight"]], "n": [0 if pd.isna(v) else int(v) for v in a["n"]],
            "fbasis": [None if pd.isna(v) else bases.index(v) for v in a["fbasis"]],
        }
    hubs = []
    for h in cfg["hubs"]:
        e = {k: h[k] for k in ("code", "name", "lat", "lon")}
        e["has_data"] = h["code"] in series
        e["band"] = h.get("band", True)  # draw the Chicago-plus-freight ceiling only where freight is a direct rate
        if e["has_data"]:
            e.update(grade=" / ".join(h["futures_grade"]), route=h["freight"]["route"], freight_sign=h["freight_sign"],
                     first=t[t.hub == h["code"]].date.min(), last=t[t.hub == h["code"]].date.max(),
                     years=sorted(t[t.hub == h["code"]].date.str[:4].unique().tolist()))
        hubs.append(e)
    basemap = json.loads((HERE / "basemap_midwest.json").read_text())
    out = {"datum": {k: cfg["datum"][k] for k in ("code", "name", "lat", "lon")},
           "datum_grade": " / ".join(cfg["datum"]["futures_grade"]),
           "chicago_years": sorted(d[d.exchange == "CBOT"].date.str[:4].unique().tolist()),
           "hubs": hubs, "freight_bases": bases, "dates": dates, "series": series, "basemap": basemap}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"terrain_data{SUF}.json").write_text(json.dumps(out, separators=(",", ":")))
    print(f"{len(t)} hub x day x contract rows, {len(dates)} days, hubs with data: {list(series)}")
    for code in series:
        s = t[t.hub == code]
        print(code, s.groupby(s.date.str[:4]).deviation.agg(["count", "mean", "min", "max"]).round(2).to_string())


if __name__ == "__main__":
    main()
