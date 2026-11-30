# Cincinnati Chamber of Commerce: weekly cash wheat and freight, 1885–1900

Exchange code `CIN`. The sources are the *Annual Report of the Cincinnati Chamber of Commerce and Merchants' Exchange*.

## No futures were printed

Cincinnati was a cash grain market. The reports for 1879, 1888, 1891, 1892, 1894, 1895, 1898 and 1900 print no futures
quotations at all. Their only regular wheat price series is the table **"Quotations for No. 2 Red Winter Wheat … at
Cincinnati, on Tuesday of each week, in three years"**, which sits on one page of the grain section. The reports also give
monthly ranges and yearly averages for the same grade. The rules do provide for "time contracts" (Rule VI), but no prices
for them were published.

So this series is **weekly (Tuesday) cash No. 2 Red Winter wheat**, not daily futures.

## Coverage

There are 799 Tuesdays, from 8 September 1885 to 25 December 1900, with no gaps. Each report prints three years, so seven
reports cover the run, and 193 dates are printed in two reports.

| Report | Volume | PDF page (printed) | Columns | Used for |
|---|---|---|---|---|
| 40th (1887-88) | `mdp.39015069427709` (HathiTrust) | 188 (183) | 1887-88, 1886-87, 1885-86 | Sep 1885 – Aug 1888 |
| 43rd (1890-91) | `annualreportcin00exchgoog` (IA) | 106 (98) | 1890-91, 1889-90, 1888-89 | Sep 1888 – Aug 1891 |
| 44th (1891-92) | `mdp.39015069427550` (HathiTrust) | 119 (112) | 1891-92 (only this column read) | Sep 1891 – Aug 1892 |
| 46th (1894) | `mdp.39015069428434` (HathiTrust) | 127 (116) | 1894, 1893, 1892 | Sep 1892 – Dec 1894 |
| 47th (1895) | `annualreport03exchgoog` (IA) | 132 (116) | 1895, 1894, 1893 | 1895 |
| 50th (1898) | `annualreportvol06exchgoog` (IA) | 130 (116) | 1898, 1897, 1896 | 1896–1898 |
| 52nd (1900) | `mdp.39015036929381` (HathiTrust) | 154 (147) | 1900, 1899, 1898 | 1899–1900 |

Until the 1891-92 report, the tables run on commercial years (September to August). From 1892 they run on calendar years.

Outputs:
- `data/processed/daily_prices_<source_id>.csv`, one file per volume, in the standard schema (`docs/schema.md`), with
  `market = cash`, `grade = No. 2 red winter` and `price_type` set to `quote` or `range_low`/`range_high`.
- `data/processed/freight_rates_cincinnati_chicago.csv`.

## Row dates

Only the lead column's dates are printed. In every column, row *k* is the *k*-th Tuesday of that column's year. The count
starts at the first Tuesday on or after 1 January (calendar years) or 1 September (commercial years).

This rule was checked in two ways:
- **Holidays.** The "*" marks ("No session of the Chamber. Quotations of the following day.") fall exactly on Tuesday
  holidays: the November elections of 1887, 1888 and 1889, Christmas 1888, New Year's Day 1889, Washington's Birthday
  1887, and 30 April 1889 (the Washington centennial). These rows are dated to the Wednesday.
- **Overlaps.** All 193 dates printed in two reports agree exactly, read separately from different printings.

There are two edge cases:
- When a table has more rows than the year has Tuesdays, the last row runs into the next year. The 1895 table's 53rd row
  for 1894 matches 1 January 1895.
- The 1885-86 column has 52 rows, but that year has 53 Tuesdays. Its "*" falls on 13 October 1885, Ohio's last October
  state election, only if the column starts on 8 September. So the column is taken to start there, and 1 September 1885
  is not covered.

## Method

Every cell was read by eye from 300 dpi page images and typed into `data/interim/transcriptions/cin_<report>.txt`. The
format is documented in `scripts/transcribe/cin_weekly.py`, which builds the CSVs and
`data/interim/transcriptions/cin_overlap_checks.csv`.

- Fractions are written as letters.
- `+1d` marks a following-day quotation.
- `*` marks the "New" (new-crop) flag.
- `?` marks a doubtful reading. There is one: 1895-04-09, printed "60¾@60½", read as 60¼@60½.

Where a date appears in two reports, the report whose lead column it is wins. Otherwise the earlier report wins.

Some years were read only once: 1885–1891 (the 1888 report has small type), 1896–97 and 1899. The two 1888–91 columns of
the 44th report were compared by eye for half a year and agreed, but they were not typed.

## Grade versus Chicago

No. 2 Red Winter was Cincinnati's standard grade, and it is a deliverable grade on Chicago's Regular No. 2 contract.
Against the front Chicago future on the same day (range midpoints, `data/processed` CBOT files), the Cincinnati Tuesday
price was usually above Chicago. The median differences by year were:

| Year | 1886 | 1887 | 1888 | 1889 | 1890 | 1891 | 1892 | 1893 | 1894 | 1895 | 1896 | 1897 | 1898 | 1899 | 1900 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Median, c/bu | +3.6 | +4.1 | +5.0 | +0.1 | −0.3 | +2.3 | +2.6 | −5.4 | −3.1 | +4.9 | +7.4 | +10.0 | +3.0 | +0.1 | +4.6 |

Notable episodes:
- **May 1898.** Cincinnati No. 2 Red reached $1.45 on 10 May 1898, during the Leiter corner.
- **1893–94.** Cincinnati was below Chicago in the depression years.

The CBOT files hold 114 Chicago cash No. 2 red winter prices. A like-for-like cash comparison needs more of them.

## Freight

The Cincinnati reports print no grain freight rates. They give only rail rates on meats to New York. The freight file
uses the trunk-line **percentage system** instead. Through rates between New York and the Central Freight territory were
set as a percentage of the New York–Chicago rate, with Cincinnati at 87%. The source is the ICC's *Railways in the United
States in 1902*, Part II, p. 42 (IA `cu31924092554231`, leaf 47).

A bushel at Cincinnati competing for the seaboard was therefore worth Chicago plus 13% of the Chicago–New York all-rail
wheat rate. That rate comes from Table XLIV, p. 79 (leaf 84), using the domestic rate from 1899.

- The differential is 1.2–2.3 c/bu (2.0–3.9 c/100 lb), with 35 rate periods from 1885-11-23 to 1901-10-21.
- `freight_sign = +1`: grain flowed east from both cities, and Cincinnati is nearer the seaboard.

Two caveats:
- **The 87% rule is stated for west-bound tariffs.** The text above Table XLIV says the same construction applies to
  east-bound grain "from all competitive points east of the Mississippi River to the seaboard". Even so, applying 87% to
  grain is an assumption, not a printed Cincinnati grain rate.
- **Much Cincinnati wheat was milled locally or shipped south**, not east. The published all-rail rates were also often
  cut. This makes the differential a lower bound on the true gap, not a measured cost.

Builder: `scripts/freight/build_cin_freight.py`.
