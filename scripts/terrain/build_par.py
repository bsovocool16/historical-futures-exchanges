"""At-par terrain layers: same grade against same grade, cash against cash, weekly.

    python3 scripts/terrain/build_par.py

Chicago's only cash-by-grade series is the annual reports' weekly table of the lowest and highest cash price
in store (data/processed/weekly_cash_cbot.csv). For each layer in hubs.json "par_layers" and each Chicago
week (the 7 days ending on the week-ended date), a hub's cash quotes of the matching grade in that window are
averaged (each quote: the single price, else the midpoint of the printed range, else the close), Chicago is the
midpoint of its weekly range or its single quote, and

    implied   = Chicago + freight_sign * freight   (freight in force on the week-ended date)
    deviation = hub cash - implied

A hub with several grade pairs (Minneapolis No. 1 and No. 2 Northern) gets the mean of its pairs' deviations.
Writes docs/terrain/par_<layer>.json in the same shape as terrain_data.json (front = mean) and
data/processed/terrain_par_deviation.csv.
"""
import json
from pathlib import Path

import pandas as pd

from build_terrain import HERE, OUT_DIR, P, freight_for

ROOT = Path(__file__).resolve().parents[2]


def cash_one(d):
    """One cash price per date and grade."""
    piv = d.pivot_table(index=["date", "grade"], columns="price_type", values="price", aggfunc="first")
    col = lambda c: piv[c] if c in piv else pd.Series(float("nan"), index=piv.index)  # noqa: E731
    p = col("quote").fillna((col("range_low") + col("range_high")) / 2).fillna(col("close"))
    p = p.fillna((col("low") + col("high")) / 2)
    return p.rename("price").dropna().reset_index()


def main():
    cfg = json.loads((HERE / "hubs.json").read_text())
    hubs_cfg = {h["code"]: h for h in cfg["hubs"]}
    allp = pd.concat([pd.read_csv(f, dtype={"contract_month": str}) for f in sorted(P.glob("daily_prices_*.csv"))])
    cash = cash_one(allp[(allp.market == "cash") & (allp.commodity == "wheat") & (allp.exchange != "CBOT")]
                    .assign(grade=lambda x: x.exchange + "|" + x.grade))
    chi = cash_one(pd.read_csv(P / "weekly_cash_cbot.csv"))
    rows = []
    for layer, L in cfg["par_layers"].items():
        for code, pairs in L["hubs"].items():
            h = hubs_cfg[code]
            if "freight" not in h:
                continue
            for pr in pairs:
                cg = pr.get("chicago_grade", L.get("chicago_grade"))
                c = chi[chi.grade == cg][["date", "price"]].rename(columns={"price": "chicago"})
                hc = cash[cash.grade == f"{code}|{pr['grade']}"]
                if hc.empty or c.empty:
                    continue
                hd = pd.to_datetime(hc.date)
                for _, r in c.iterrows():
                    e = pd.Timestamp(r.date)
                    x = hc[(hd > e - pd.Timedelta(days=7)) & (hd <= e)]
                    if len(x):
                        rows.append(dict(layer=layer, hub=code, date=r.date, grade=pr["grade"], chicago_grade=cg,
                                         local=x.price.mean(), n=len(x), chicago=r.chicago))
    t = pd.DataFrame(rows)
    out_rows = []
    basemap = json.loads((HERE / "basemap_midwest.json").read_text())
    for layer, L in cfg["par_layers"].items():
        tl = t[t.layer == layer].copy() if len(t) else t
        series, hubs, bases = {}, [], []
        if len(tl):
            for code, g in tl.groupby("hub"):
                h = hubs_cfg[code]
                rate, kind = freight_for(g.date, h["freight"])
                g = g.assign(freight=g.date.map(rate), freight_basis=g.date.map(kind)).dropna(subset=["freight"])
                g["implied"] = g.chicago + h["freight_sign"] * g.freight
                g["deviation"] = g.local - g.implied
                out_rows.append(g)
            tl = pd.concat(out_rows[-tl.hub.nunique():])
        dates = sorted(tl.date.unique()) if len(tl) else []
        bases = sorted(tl.freight_basis.unique()) if len(tl) else []
        r = lambda v: None if pd.isna(v) else round(float(v), 3)  # noqa: E731
        for code, g in (tl.groupby("hub") if len(tl) else []):
            a = g.groupby("date").agg(mean=("deviation", "mean"), local=("local", "mean"), chicago=("chicago", "mean"),
                                      freight=("freight", "first"), fbasis=("freight_basis", "first"),
                                      n=("n", "sum")).reindex(dates)
            series[code] = {"mean": [r(v) for v in a["mean"]], "front": [r(v) for v in a["mean"]],
                            "front_month": [None] * len(dates), "local": [r(v) for v in a.local],
                            "chicago": [r(v) for v in a.chicago], "freight": [r(v) for v in a.freight],
                            "n": [0 if pd.isna(v) else int(v) for v in a.n],
                            "fbasis": [None if pd.isna(v) else bases.index(v) for v in a.fbasis]}
        for h in cfg["hubs"]:
            e = {k: h[k] for k in ("code", "name", "lat", "lon")}
            e["has_data"] = h["code"] in series
            e["band"] = h.get("band", True)
            if e["has_data"]:
                g = tl[tl.hub == h["code"]]
                pairs = L["hubs"][h["code"]]
                e.update(grade=" and ".join(p["grade"] for p in pairs), route=h["freight"]["route"],
                         freight_sign=h["freight_sign"], first=g.date.min(), last=g.date.max(),
                         years=sorted(g.date.str[:4].unique().tolist()))
            hubs.append(e)
        cg = sorted({p.get("chicago_grade", L.get("chicago_grade")) for ps in L["hubs"].values() for p in ps})
        out = {"layer": layer, "title": L["title"], "weekly": True,
               "datum": {k: cfg["datum"][k] for k in ("code", "name", "lat", "lon")},
               "datum_grade": "cash " + " / ".join(cg) + " (weekly range midpoint)",
               "chicago_years": [str(y) for y in range(1886, 1901)],
               "hubs": hubs, "freight_bases": bases, "dates": dates, "series": series, "basemap": basemap}
        (OUT_DIR / f"par_{layer}.json").write_text(json.dumps(out, separators=(",", ":")))
        print(f"{layer}: {len(dates)} weeks; hubs {list(series)}")
        for code in series:
            s = tl[tl.hub == code]
            print(code, s.groupby(s.date.str[:4]).deviation.agg(["count", "mean", "min", "max"]).round(2).to_string())
    if out_rows:
        pd.concat(out_rows).round(4).to_csv(P / "terrain_par_deviation.csv", index=False)


if __name__ == "__main__":
    main()
