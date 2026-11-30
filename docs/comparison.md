# Chicago vs Minneapolis wheat futures, all extracted years

![Chicago minus Minneapolis, every delivery month quoted on both exchanges](figures/spread_cbot_mpls.png)

Made by `scripts/analysis/compare_mpls_cbot.py` from every `data/processed/daily_prices_<id>.csv`; daily rows in
`data/processed/spread_cbot_mpls.csv`, one row per delivery month in `docs/figures/spread_cbot_mpls_summary.csv`.
Chicago is Regular No. 2 (midpoint of the printed daily low @ high, or the single quote); Minneapolis is No. 1
Northern (the single quote in 1892, the closing price from 1893). The tariff is the published all-rail wheat rate
St. Paul to Chicago, 12½¢ per 100 lb = 7½¢/bu throughout (`data/processed/freight_rates_stpaul_chicago.csv`).

Years with both exchanges: **1886 and 1888–1900** (Chicago is extracted for 1886–1900; Minneapolis for 1886 and
1888–1900; no Minneapolis report for 1887 has been found yet). 7,093 matched day × contract pairs.

| Year | Matched days × contracts | Mean gap (¢/bu) | Median | Mean net of tariff | Share of days gap > tariff |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1886 | 811 | 1.93 | 2.25 | −10.00* | 0% |
| 1888 | 567 | −0.19 | 0.69 | −7.69 | 0% |
| 1889 | 587 | −1.80 | −0.13 | −9.30 | 0% |
| 1890 | 576 | 2.91 | 3.22 | −4.59 | 0.5% |
| 1891 | 582 | 2.69 | 3.31 | −4.81 | 1% |
| 1892 | 535 | 3.30 | 3.44 | −4.20 | 1% |
| 1893 | 571 | 6.49 | 6.06 | −1.01 | 16% |
| 1894 | 475 | 1.15 | 1.44 | −6.35 | 0% |
| 1895 | 421 | 1.58 | 2.88 | −5.92 | 0% |
| 1896 | 303 | 2.99 | 3.25 | −4.51 | 0% |
| 1897 | 526 | 1.82 | 2.12 | −5.68 | 2.5% |
| 1898 | 520 | −2.05 | 1.50 | −9.55 | 5% |
| 1899 | 369 | 2.51 | 2.94 | −4.99 | 0% |
| 1900 | 250 | 1.28 | 1.75 | −6.22 | 0% |

\* 1886: the published tariff was 17½¢ per 100 lb (10½¢/bu) only until 20 July, and the ICC table prints no wheat
rate after that, so the net figure covers January–July only. The 1886 Minneapolis report says 7½¢ per 100 lb
(4½¢/bu) actually ruled for much of the year; against that rate the 1886 gap nets to about −2.6¢.

## What it shows

- Chicago is above Minneapolis in most months, but nearly always by less than the rail tariff: Minneapolis No. 1
  Northern traded above "Chicago less freight". Minneapolis wheat was not priced as wheat waiting to go to Chicago.
- **1886 starts the other way.** Minneapolis was above Chicago for the February–May 1886 contracts (up to 4.7¢),
  and the gap then widened steadily through the year to about 4¢ on the December contract.
- **The 1888–89 crop year: Minneapolis over Chicago.** From mid-September 1888 the Minneapolis contracts traded
  above Chicago's: October 1888–January 1889 and May 1889 by 6–10¢, and July 1889 by 10¢ on average and up to 17½¢
  (June 29, 1889). The gap closed only with the 1889 harvest (Chicago back above from the October 1889 contract).
  This is the season of Hutchinson's September 1888 corner in Chicago and a frost-damaged Northwest crop; to check
  against contemporary accounts.
- **Spring 1891 runs the other way.** Minneapolis June and July 1891 futures traded above Chicago (July: on average
  3.2¢ over, up to 6.6¢ in May). A plausible reason, not yet checked: old-crop spring wheat short in the Northwest before harvest.
- The gap roughly doubled from 1892 to 1893 and came close to the tariff for much of 1893, then fell back to about
  1¢ in 1894.
- **Spring 1893.** Chicago May 1893 wheat ran away from Minneapolis in March–April 1893, peaking 20¾¢ over on
  April 12 (Chicago 87¢, Minneapolis 66¼¢) and collapsing within days. This is the one stretch where the gap is far
  above freight, i.e. a dislocation that shipping could not close before delivery: a candidate squeeze/corner of
  the Chicago May contract to check against contemporary accounts.
- **1898: the Minneapolis July squeeze.** In the Leiter year the Minneapolis July 1898 contract ran far above
  Chicago's: 6–10¢ over from December 1897, then 20¢ over by late April and up to 45¢ over in late May (Minneapolis
  July 152½¢ against Chicago 109½¢ on May 24), before collapsing in June. Chicago's own May and December contracts
  briefly went 10–13½¢ over Minneapolis in the same months. Both exchanges print daily ranges of 10–20¢ in May 1898.

## Caveats

- **Printed oddities pass through.** E.g. Minneapolis 1890-11-21 prints May No. 1 Northern at 87, the same as
  December and 10¢ off the days either side, so that day's May gap (11⅜¢) is an artefact of the source. Likewise
  Minneapolis 1899-08-28 prints the September close as 97⅛ (a misprint for 67⅛; the day's high is 67¾), giving a
  spurious −26.7¢ gap that day.

Same as `docs/comparison_1892.md`: grades differ (the No. 1 Northern premium works against the gap), Chicago is a
range midpoint, the tariff is a published rate that was often cut, and the lake route via Duluth is not yet in.
OCR error is about 1 cell in 150 at most.
