# Minneapolis freight: which benchmark?

The map's Minneapolis deviation uses the published St. Paul-Chicago all-rail tariff: 12.5c/100 lb, or 7.5c/bu. On that basis Minneapolis sits 4 to 6c above Chicago less freight in almost every year.

`docs/grade_premium.md` shows grade is not the reason. Minneapolis and Duluth used identical Minnesota grades, and Minneapolis ran about 2c under Duluth. This note tests the freight benchmark instead.

## The evidence on rates

- **Duluth and Minneapolis were common points.** The railroads charged country wheat the same rate to Minneapolis as to Duluth.
  - On the Great Northern, North Dakota points were 71 miles farther from Duluth than from Minneapolis, "while the freight rate was the same". On parts of the Northern Pacific the gap was 43 miles. On the CM&StP and C&NW it was the whole length of the St. Paul & Duluth line. (Source: Minneapolis 1893 report, Secretary's review, pp. 19-20, `coo.31924096326149`.)
  - The ICC's *Railways in the United States in 1902* (IA `cu31924092554231`, Table CLVIII) quotes Northern Pacific grain rates "to St. Paul or Duluth" as one rate for 1881-1902.
  - So a bushel heading east could reach Duluth for the Minneapolis rate and go on by lake.
- **Through-rate differentials were smaller than the local tariff.** The same 1893 review gives country-to-Chicago and country-to-Minneapolis wheat rates on the same road. These are rates before the ICC-ordered cut of late 1893, covering "the previous two years". They are saved in `data/processed/freight_rates_minneapolis_through_differential.csv`.

  | From | to Chicago | to Minneapolis | Difference |
  |---|---|---|---|
  | Huron, S.D. (C&NW) | 30c/100 lb | 23c | 7c = 4.2c/bu |
  | Pierre, S.D. (C&NW) | 34c | 25c | 9c = 5.4c/bu |
  | Andover, S.D. (CM&StP) | 30c | 20c | 10c = 6.0c/bu |
  | Watertown, S.D. (GN) | 27.5c | 17.5c | 10c = 6.0c/bu |

  For wheat still in the country, the price gap between Chicago and Minneapolis should not exceed this difference. That puts the relevant cost at 4.2 to 6c/bu, not 7.5c.
- **Actual rates were cut.** The 1886 Minneapolis report says 7.5c/100 lb (4.5c/bu) was "the ruling price for a large portion of the year". The map already uses that rate for part of 1886.

## Minneapolis deviation under each benchmark

Median, c/bu. Output of `scripts/analysis/mpls_duluth_route.py`, written to `data/processed/mpls_deviation_duluth_route.csv`.

| Year | Rail tariff (7.5c) | Through-rate differential (4.2-6.0c) | Duluth route (lake differential, about 1c) | Days above parity, Duluth route |
|---|---|---|---|---|
| 1892 | +4.1 | about +0.6 to +2.4 | −2.5 | 7% |
| 1894 | +6.4 | about +2.9 to +4.7 | −0.5 | 44% |
| 1895 | +5.4 | about +1.9 to +3.7 | −0.75 | 48% |

The through-rate column is approximate: it is the rail-tariff deviation less 1.5 to 3.3c, applying the 1891-93 differentials to every year shown.

## Take

- On the Duluth route, which the common-point rates made available at no extra cost, Minneapolis sits at or slightly **below** Chicago parity.
- On the all-rail through rates it is 1 to 5c above.
- The 7.5c local tariff is the wrong benchmark. It overstates the cost of linking the two markets by 3 to 6c.
- The "Minneapolis too high" dislocation mostly disappears once freight is measured the way grain actually moved. What is left is a Minneapolis discount to Duluth, and to Chicago via Duluth, of up to about 2.5c. That discount is consistent with the 1893 complaint that rates discriminated against Minneapolis.
- **Caveat.** The Duluth-route comparison only covers days with a Duluth lake rate (1892, 1894, 1895). Outside navigation season the all-rail benchmark is the relevant one.
