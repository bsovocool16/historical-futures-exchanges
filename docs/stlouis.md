# St. Louis Merchants' Exchange: cash No. 2 Red wheat, wheat futures and freight, 1886–1900

Exchange code `STL`. The sources are the *Annual Statement of the Trade and Commerce of St. Louis*, reported to the
Merchants' Exchange, one volume a year. All 15 volumes are HathiTrust or Internet Archive scans. Each was read by eye from
page images into a text transcription (`data/interim/transcriptions/stl_<year>.txt`) and built with
`scripts/transcribe/stl_cash.py`.

## What the reports print

| Years | Table | Frequency | Wheat columns |
|---|---|---|---|
| 1886–1890 | "Weekly comparative prices of wheat for two years" | weekly | No. 2 Red, No. 3 Red, No. 4 (only No. 2 Red, current year, is read) |
| 1891–1894 | "Daily cash prices of No. 2 grain" | daily | wheat = No. 2 red winter |
| 1895–1900 | "Daily range during *month* on cash No. 2 wheat … and prices on active futures" (one sideways page a month) | daily | cash No. 2 + 3–5 futures months (1896 also No. 2 Hard cash) |

Before 1895 the reports print **no daily futures** quotations. From 1895 they do, so this series has daily St. Louis wheat
futures for 1895–1900.

## Coverage and volumes

| Year | Source id | PDF pages | Rows |
|---|---|---|---|
| 1886 | `nyp.33433020881722` | 139 | 53 weeks |
| 1887 | `nyp.33433020881730` | 169 | 53 weeks |
| 1888 | `nyp.33433020881748` | 134 | 53 weeks |
| 1889 | `nyp.33433020881755` | 142 | 52 weeks |
| 1890 | `njp.32101068327236` | 171 | 52 weeks |
| 1891 | `uiug.30112104340903` | 161–165 | 301 days cash |
| 1892 | IA `annualstatemento00merc` | — | 301 days cash |
| 1893 | `nyp.33433020881797` | 166–170 | 299 days cash |
| 1894 | `nyp.33433020881805` | 185–188 | 300 days cash |
| 1895 | `nyp.33433020881813` | — | 301 cash days, 924 futures cells |
| 1896 | `uiug.30112104340937` | 163–174 | 300 cash, 298 No. 2 Hard, 872 futures cells |
| 1897 | `njp.32101068327210` | 164–175 | 300 cash, 1,089 futures cells |
| 1898 | `njp.32101068327202` | 170–181 | 300 cash, 924 futures cells |
| 1899 | `njp.32101068327186` | 189–200 | 298 cash, 880 futures cells |
| 1900 | `njp.32101068327178` | 165–176 | 298 cash, 1,044 futures cells |

The output is `data/processed/daily_prices_<source_id>.csv` (standard schema, `docs/schema.md`), one file per volume. The
HathiTrust PDFs are in the project files under `hathitrust/`.

## Grade

- Cash is **No. 2 red winter** throughout, which is St. Louis's contract grade and the common grade for the winter-wheat hubs
  (Chicago, Cincinnati, Toledo). The 1898 and 1899 pages head the column only "Cash" under "No. 2 wheat"; it is graded
  red winter like the years on either side (1897 "No. 2 Red", 1900 "No. 2 RED WHEAT").
- **Futures are not clearly red winter.** In late 1895 cash red stands 7–10c over the December future, while No. 2 Hard
  cash (printed in 1896) tracks the futures closely. It looks as if hard winter was deliverable, so the futures traded at
  the cheaper grade. From 1897, cash red often runs far over the futures (January 1897: cash 92, July 78). The futures rows
  carry `contract_label` "No. 2 red winter <month>" as printed; do not compare them at par with Chicago futures without
  settling the delivery rules first.
- Weekly years 1886–1890 carry `contract_label` "No. 2 Red, cash (Weekly comparative prices of wheat)" and grade
  `No. 2 red winter`.

## Transcription format and checks

Cells are typed as printed: `low-high` for a range (often the larger is printed first; the output always gives min and max
and notes the order), fractions as letters (e=⅛ … s=⅞), and flags `:n` nominal, `:b` bid, `:a` asked, `:f` f.o.b. An
evident misprint is written `printed>used` and the note records the print. Doubtful glyphs carry `ocr_confidence` 0.5.
The builder's docstring has the full syntax.

Each build writes `data/interim/transcriptions/<source_id>_checks.csv`. The checks are calendar order and Sundays, wide
ranges (> 3c), one-day jumps (> 3c away from two agreeing neighbours), current-month future more than 6c from cash red or
hard, and St. Louis minus Chicago cash departing > 2.5c from its 11-day median. Every flag was looked at against the page.
What remains is real: market events (the Hutchinson September 1888 corner in Chicago, Leiter's May 1898, when St. Louis
cash reached 140), new-crop months, and the 1895 red-versus-hard futures gap.

## Spot check

20 cells drawn at random (seed 20261130, two per volume across ten volumes, cash and futures) were re-read against the page
images: **19 of 20 agreed**. The miss was 1890-01-24, ¼ read as ½ on the low-resolution 1890 scan. It is fixed, and the
whole 1890 column (52 weeks) was then re-read against the page with no further errors.

## Freight: `data/processed/freight_rates_stlouis_chicago.csv`

St. Louis had no regular grain rate to Chicago; both markets shipped east. Under the trunk-line **percentage system**
St. Louis rates to New York were 116% of the Chicago–New York rate (ICC, *Railways in the United States in 1902*, IA
`cu31924092554231`, p. 42 and pp. 106–107). So the St. Louis disadvantage is **16% of the Chicago–New York all-rail wheat
rate**, from the same tariff table used for Cincinnati (`scripts/freight/build_stl_freight.py` reuses
`build_cin_freight.py`). 35 periods, Nov 1885 – Oct 1901, 1.44–2.88 c/bu.

- `freight_sign = -1`: St. Louis should sit *below* Chicago by up to the differential.
- It is a differential, not a full transport cost, so the terrain map uses `band: false`.
- It is a published tariff; cut rates and the river route via New Orleans are not in it.

## First at-par comparison (weekly)

Against Chicago weekly cash No. 2 red winter (`data/processed/weekly_cash_cbot.csv`, week's range midpoint) and the mean of
St. Louis daily midpoints in the same week, 629 weeks match. The median St. Louis − Chicago gap is **−1.2c**, the sign
the percentage system predicts. 177 weeks fall inside [−differential, 0], 246 are further below and 206 are above Chicago.
St. Louis ran 3.5–4c under Chicago through 1893–94, which is more than the 1.4–2.9c differential.

## Known issues

- Chicago data bug found while checking: `daily_prices_annualreportoftr3318chic.csv` has 1890-04-11 CBOT cash No. 2
  spring = 844.125 (likely 84 1/8).
- Nov–Dec 1895 cash checks flag the futures against red because the 1895 volume prints no hard column.
