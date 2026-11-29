# First look: Chicago vs Minneapolis wheat futures, 1892

![Chicago minus Minneapolis, Dec. 1892 and May 1893 wheat futures](figures/spread_cbot_mpls_1892.png)

For every day in 1892 when both exchanges quoted the same delivery month, the Chicago price minus the Minneapolis
price, in cents per bushel (`data/processed/spread_cbot_mpls_1892.csv`, made by
`scripts/analysis/compare_mpls_cbot_1892.py`).

| Delivery month | Days | Mean | Std. dev. | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| May 1892 | 99 | 4.04 | 1.01 | 1.81 | 5.62 |
| July 1892 | 93 | 1.39 | 1.20 | -0.75 | 3.81 |
| Aug. 1892 | 41 | 1.59 | 0.49 | 0.56 | 2.75 |
| Sept. 1892 | 77 | 3.11 | 0.55 | 2.06 | 5.06 |
| Dec. 1892 | 125 | 3.86 | 0.68 | 2.38 | 5.44 |
| May 1893 | 99 | 4.56 | 1.29 | 2.56 | 8.44 |

## What it shows

- Chicago futures sat above Minneapolis for the same month almost every day, typically by 3–5¢. That is the
  right order of magnitude for moving spring wheat from the Northwest to Chicago, which is the dislocation-net-of-freight
  question this dataset is meant to answer.
- The gap is not constant. It drifts by a cent or two over weeks and occasionally jumps, e.g. the May 1893 spread
  widened from about 6½¢ to over 8¢ in the last ten days of December as Chicago rallied and Minneapolis did not.
- New-crop contracts (Sept., Dec., May 1893) carried a steadier, wider gap than the old-crop July and August
  contracts of the summer.

## Caveats before reading anything into it

- **Different grades.** Chicago's contract grade is Regular No. 2 spring; the Minneapolis futures used here are
  No. 1 Northern, a higher grade. Part of the gap is a grade premium running the other way, so the freight-adjusted
  gap is wider than shown.
- **Different price types.** Chicago prints the day's low and high (the midpoint is used here); Minneapolis prints
  one quote without saying whether it is the close.
- **No freight yet.** Rail and lake rates Minneapolis–Chicago are the next data needed; the Minneapolis report has
  freight tables.
- **OCR error.** About 1 cell in 150 may still be wrong in the Chicago data (mostly fractions), less in Minneapolis.
  See `docs/ocr_pipeline.md`.
