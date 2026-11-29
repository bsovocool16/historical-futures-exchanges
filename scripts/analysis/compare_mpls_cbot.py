"""Chicago vs Minneapolis wheat futures, every year both exchanges are extracted.

    python3 scripts/analysis/compare_mpls_cbot.py

Reads every data/processed/daily_prices_<id>.csv, keeps wheat futures (Chicago:
Regular No. 2, the midpoint of the printed low @ high or the single quote;
Minneapolis: No. 1 Northern, the single quote in 1892 or the closing price from
1893), and for each day and delivery month quoted on both exchanges takes
Chicago minus Minneapolis, then nets off the published St. Paul -> Chicago
all-rail wheat tariff in force that day.

Writes data/processed/spread_cbot_mpls.csv, docs/figures/spread_cbot_mpls_summary.csv
(one row per delivery month) and docs/figures/spread_cbot_mpls.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data/processed"


def load(exchange):
    frames = []
    for f in sorted(P.glob("daily_prices_*.csv")):
        d = pd.read_csv(f, dtype={"contract_month": str})
        if (d.exchange == exchange).any():
            frames.append(d[d.exchange == exchange])
    return pd.concat(frames, ignore_index=True)


def chicago():
    c = load("CBOT")
    c = c[(c.market == "future") & (c.commodity == "wheat") & c.contract_month.notna()]
    piv = c.pivot_table(index=["date", "contract_month"], columns="price_type", values="price", aggfunc="first")
    out = piv["quote"].copy() if "quote" in piv else pd.Series(index=piv.index, dtype=float)
    return out.fillna(piv[["range_low", "range_high"]].mean(axis=1)).rename("cbot")


def minneapolis():
    m = load("MPLS")
    m = m[(m.market == "future") & (m.grade == "No. 1 Northern") & (m.commodity == "wheat")
          & m.contract_month.notna() & m.price_type.isin(["quote", "close"])]
    # 'Old Aug.'/'Old Sept.' old-crop columns sit beside the regular contracts; keep the regular ones
    m = m[~m.note.fillna("").str.contains("old-crop")]
    return m.groupby(["date", "contract_month"]).price.first().rename("mpls")


def tariff(dates):
    fr = pd.read_csv(P / "freight_rates_stpaul_chicago.csv")
    fr = fr[(fr.rate_type == "published tariff") & fr.rate_cents_per_bushel.notna()]
    lo, hi = pd.to_datetime(fr.effective_from), pd.to_datetime(fr.effective_to)
    return [fr.rate_cents_per_bushel[(lo <= x) & (x < hi)].max() for x in pd.to_datetime(dates)]


def main():
    j = pd.concat([chicago(), minneapolis()], axis=1, join="inner").dropna().reset_index()
    j["chicago_minus_minneapolis"] = j.cbot - j.mpls
    j["rail_tariff_cents_per_bu"] = tariff(j.date)
    j["gap_net_of_tariff"] = j.chicago_minus_minneapolis - j.rail_tariff_cents_per_bu
    j = j.sort_values(["date", "contract_month"])
    j.round(4).to_csv(P / "spread_cbot_mpls.csv", index=False)

    summ = (j.groupby("contract_month").chicago_minus_minneapolis
            .agg(days="count", mean="mean", std="std", min="min", max="max"))
    summ["mean_net_of_tariff"] = j.groupby("contract_month").gap_net_of_tariff.mean()
    summ = summ.round(2)
    fig_dir = ROOT / "docs/figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    summ.to_csv(fig_dir / "spread_cbot_mpls_summary.csv")
    print(summ.to_string())
    print(f"{len(j)} matched days x contracts, {j.date.min()} to {j.date.max()}")

    # chart: daily gap for each contract with at least 40 matched days
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(10, 4.4), dpi=150)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#9c9c9c")
    ax.tick_params(colors="#555555")
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.axhline(0, color="#9c9c9c", linewidth=1)
    ax.axhline(7.5, color="#c0392b", linewidth=1, linestyle="--")
    ax.annotate("rail tariff St. Paul–Chicago, 7½¢/bu", (pd.to_datetime(j.date.min()), 7.5),
                xytext=(0, 4), textcoords="offset points", color="#c0392b", fontsize=8.5)
    keep = summ[summ.days >= 40].index
    for cm in keep:
        s = j[j.contract_month == cm]
        ax.plot(pd.to_datetime(s.date), s.chicago_minus_minneapolis, color="#257de0", linewidth=1.2, alpha=0.85)
    ax.set_ylabel("Chicago minus Minneapolis (¢/bu)", color="#333333")
    ax.set_title("Wheat futures, same delivery month: Chicago Regular No. 2 minus Minneapolis No. 1 Northern",
                 loc="left", fontsize=11, color="#111111")
    fig.text(0.01, 0.01, "Source: annual reports of the Chicago Board of Trade and Minneapolis Chamber of Commerce; "
             "ICC, Railways in the United States in 1902, Table LVI. One line per delivery month.",
             fontsize=7.5, color="#666666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(fig_dir / "spread_cbot_mpls.png")


if __name__ == "__main__":
    main()
