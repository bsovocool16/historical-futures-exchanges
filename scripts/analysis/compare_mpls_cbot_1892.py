"""First Minneapolis vs Chicago comparison, 1892 daily wheat futures.

    python3 scripts/analysis/compare_mpls_cbot_1892.py

For every day and delivery month quoted on both exchanges, takes the Chicago
price (midpoint of the printed daily low @ high, or the single price) minus the
Minneapolis No. 1 Northern quote. Grades differ (Chicago: Regular No. 2 spring;
Minneapolis: No. 1 Northern) and the Minneapolis figure is a single quote of
unstated timing, so this is a first look at the basis, not a clean arbitrage
test. Writes data/processed/spread_cbot_mpls_1892.csv, a monthly summary table
docs/figures/spread_cbot_mpls_1892_summary.csv and a chart
docs/figures/spread_cbot_mpls_1892.png. Also nets off the published St. Paul to
Chicago all-rail wheat tariff (data/processed/freight_rates_stpaul_chicago.csv).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data/processed"


def one_price(df):
    """One price per (date, contract): the quote, or the mid of a printed range."""
    piv = df.pivot_table(index=["date", "contract_month"], columns="price_type", values="price", aggfunc="first")
    mid = piv[["range_low", "range_high"]].mean(axis=1) if "range_low" in piv else None
    out = piv["quote"] if "quote" in piv else pd.Series(index=piv.index, dtype=float)
    if mid is not None:
        out = out.fillna(mid)
    return out.rename("price")


def main():
    m = pd.read_csv(P / "daily_prices_annualreportofmi00cham.csv")
    c = pd.read_csv(P / "daily_prices_annualreportoftr3518chic.csv")
    m = m[(m.market == "future") & (m.grade == "No. 1 Northern") & (m.commodity == "wheat")]
    # Minneapolis prints 'Old Aug./Old Sept.' (old-crop) beside the new-crop months; keep the regular contracts
    m = m[~m.note.fillna("").str.contains("old-crop")]
    c = c[(c.market == "future") & (c.commodity == "wheat")]
    mp = one_price(m.drop_duplicates(["date", "contract_month", "price_type"])).rename("mpls")
    cp = one_price(c).rename("cbot")
    j = pd.concat([cp, mp], axis=1, join="inner").dropna().reset_index()
    j["chicago_minus_minneapolis"] = j.cbot - j.mpls
    # published all-rail wheat tariff St. Paul -> Chicago in force that day (ICC 1902 review, Table LVI)
    fr = pd.read_csv(P / "freight_rates_stpaul_chicago.csv")
    fr = fr[(fr.rate_type == "published tariff") & fr.rate_cents_per_bushel.notna()]
    d = pd.to_datetime(j.date)
    j["rail_tariff_cents_per_bu"] = [
        fr[(pd.to_datetime(fr.effective_from) <= x) & (x < pd.to_datetime(fr.effective_to))].rate_cents_per_bushel.max()
        for x in d]
    j["gap_net_of_tariff"] = j.chicago_minus_minneapolis - j.rail_tariff_cents_per_bu
    j = j.sort_values(["date", "contract_month"])
    j.round(4).to_csv(P / "spread_cbot_mpls_1892.csv", index=False)

    j["month"] = j.date.str[:7]
    summ = (j.groupby(["contract_month"]).chicago_minus_minneapolis
            .agg(days="count", mean="mean", std="std", min="min", max="max").round(2))
    summ["mean_net_of_tariff"] = j.groupby("contract_month").gap_net_of_tariff.mean().round(2)
    fig_dir = ROOT / "docs/figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    summ.to_csv(fig_dir / "spread_cbot_mpls_1892_summary.csv")
    print(summ.to_string())

    # chart: the two most-quoted contracts on both exchanges
    top = summ.sort_values("days", ascending=False).index[:2].tolist()
    colors = ["#257de0", "#f47230"]
    names = {"1892-05": "May 1892", "1892-07": "July 1892", "1892-09": "Sept. 1892", "1892-12": "Dec. 1892", "1893-05": "May 1893"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=150)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#9c9c9c")
    ax.tick_params(colors="#555555")
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.axhline(0, color="#9c9c9c", linewidth=1)
    for cm, col in zip(sorted(top), colors):
        s = j[j.contract_month == cm]
        x = pd.to_datetime(s.date)
        ax.plot(x, s.chicago_minus_minneapolis, color=col, linewidth=2, label=names.get(cm, cm))
        ax.annotate(names.get(cm, cm), (x.iloc[-1], s.chicago_minus_minneapolis.iloc[-1]),
                    xytext=(6, 0), textcoords="offset points", va="center", color="#333333", fontsize=9)
    ax.set_ylabel("Chicago minus Minneapolis (cents/bu)", color="#333333")
    ax.set_title("Wheat futures, Chicago Regular No. 2 vs Minneapolis No. 1 Northern, 1892",
                 loc="left", fontsize=11, color="#111111")
    ax.legend(frameon=False, loc="upper left", ncol=2)
    fig.text(0.01, 0.01, "Source: annual reports of the Chicago Board of Trade and Minneapolis Chamber of Commerce, 1892. "
             "Chicago = midpoint of daily low/high.", fontsize=7.5, color="#666666")
    fig.tight_layout(rect=(0, 0.03, 0.97, 1))
    fig.savefig(fig_dir / "spread_cbot_mpls_1892.png")


if __name__ == "__main__":
    main()
