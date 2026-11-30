# Duluth Board of Trade: daily wheat futures and lake freight

Exchange code `DLTH`. All Duluth figures come from the Duluth Board of Trade annual reports bound in HathiTrust
volume `chi.52060558` (University of Chicago copy; PDF downloaded by hand, so `pdf_page` / `leaf` is the PDF page).
A second volume, `coo.31924065292496` (Cornell, 1885–1905, incomplete), holds the 1885, 1887, 1888, 1896, 1901 and
1904–05 reports and is not used yet.

## What is here

| Years | Table | Prices | File |
|---|---|---|---|
| 1892–1894 | "Closing prices of the active wheat futures in the principal markets of this country each day" (1892: Statement XX, pdf 104–115, printed pp. 97–108; 1893–94: Statements XLVII–LXX, pdf 303–326, printed pp. 88–111). Duluth columns only: the two or three futures being traded, one close each. | 1,871 closes, 897 trading days | `data/processed/daily_prices_chi_52060558_1892_1894.csv` |
| 1895 | Statement II, daily opening, highest, lowest and closing prices (pdf 402–413, printed pp. 27–49 odd). Cash No. 1 Hard and No. 1 Northern, to-arrive, the leading No. 1 Northern future's open/high/low/close (Jan–Jun) and the other futures' closes. | 2,242 (1,634 futures, 608 cash) | `data/processed/daily_prices_chi_52060558_1895.csv` |
| 1890–1892, 1894, 1895 | Weekly lake freight on wheat, Duluth to Buffalo (1892 report Statement XXVI, pdf 139, which also gives 1891 and 1890; 1894 Statement LXXVII, pdf 335; 1895 Statement XXVII, pdf 438) | 168 weeks | `data/processed/freight_rates_lake_duluth_buffalo.csv` |
| same | Duluth-Buffalo less Chicago-Buffalo lake rate, week by week (see Freight) | 164 weeks | `data/processed/freight_rates_lake_duluth_chicago_differential.csv` |

Not in either volume: 1897–1900. 1886 survives only as a three-year table of daily No. 1 Hard seller prices for
the May option in the 1887 report (Cornell volume, pdf 140–143), and 1887–1891 only as the daily ranges of the May
future in the 1892 report's Statement XIX (pdf 81–101). 1896 is in the Cornell volume. None of these is read yet.
The 1893–94 report gives no weekly Duluth-Buffalo freight for 1893, only the season's range (1¼–3½c).

## Grades: Duluth against Chicago

- Duluth futures are **No. 1 Northern** spring wheat from 1892 on (the 1892–94 closes match the No. 1 Northern
  columns of the cash and futures statements, not No. 1 Hard). The 1895 table also prints a No. 1 Hard future
  for the current month; those rows carry grade `No. 1 Hard`.
- Chicago futures are **Regular No. 2** (No. 2 spring or No. 2 red winter, at the seller's option).
- No. 1 Northern is one full grade above No. 2 spring and was the grade Duluth and Minneapolis contracts
  delivered. A Duluth-Chicago futures spread therefore holds a grade premium as well as freight. Over the days
  both markets quote the same delivery month, Duluth less Chicago averages -1.1c (1892), -4.1c (1893), +0.9c (1894)
  and +0.6c (1895), against a lake freight disadvantage of about 1c (below). The grade premium has to be
  estimated, for instance from the Duluth cash No. 1 Northern / No. 2 Northern spread, before reading the rest
  as a dislocation.

## Freight

Duluth wheat did not go to Chicago. It went down the lakes to Buffalo, and from there by the Erie Canal or rail to
New York, which is where Chicago's lake wheat went too. Two cargoes meeting at Buffalo put Duluth at

    Duluth = Chicago - (lake Duluth->Buffalo - lake Chicago->Buffalo)

so the freight separating the markets is the **difference** of the two lake rates, and `freight_sign` stays -1
(Duluth sells at Chicago less that difference). `scripts/freight/build_lake_differential.py` takes the
Chicago-Buffalo rate in force on each Duluth week-ending date (from the CBOT reports,
`freight_rates_lake_chicago_buffalo.csv`) and writes the difference. Season means (cents per bushel):

| Year | Duluth-Buffalo | Chicago-Buffalo | Difference (min-max) |
|---|---|---|---|
| 1890 | 2.81 | 2.04 | 0.71 (-0.25 to 1.62) |
| 1891 | 3.18 | 2.33 | 0.67 (-0.62 to 3.88) |
| 1892 | 3.32 | 2.31 | 0.93 (-0.75 to 1.50) |
| 1894 | 2.14 | 1.40 | 0.90 (0.12 to 2.12) |
| 1895 | 3.34 | 1.89 | 1.41 (0.50 to 3.00) |

The difference turns negative in a few early-season weeks of 1890–92, when the Duluth figure is a quote for the
opening of navigation (Duluth opened on April 23, 1890, April 30, 1891 and April 21, 1892). The late-1891 peak is
the November rush, when Duluth rates ran to 9¼–9½c.

Freight file conventions follow `build_lake_freight.py`: the week-ending date starts the rate, which holds to the
next quoted week (at most 14 days); a printed range becomes its midpoint, with the range in the note. The 1892
report prints 1891 and 1890 against the 1892 week dates; they are moved to the Saturday of the same week in each
year (+2 and +3 days) and say so in the note. 1895: the second "Week ending May 4" is the week of May 11 by
position.

For the terrain map (`scripts/terrain/hubs.json` on the terrain branch), the Duluth hub entry is:

```json
{"code": "DLTH", "name": "Duluth", "lat": 46.79, "lon": -92.10,
 "futures_grade": ["No. 1 Northern"], "freight_sign": -1,
 "freight": {"file": "freight_rates_lake_duluth_chicago_differential.csv",
             "route": "Duluth and Chicago to Buffalo by lake (difference of the two rates)",
             "rate_types": ["lake differential at Buffalo (weekly)"]}}
```

The lake is closed from December to April, so the map has no Duluth freight, and no Duluth points, in winter.
Two more same-source comparisons exist and are not transcribed: the Buffalo Courier's ruling rates on wheat from
Chicago, Duluth and Toledo to Buffalo on each date the rate changed, 1894 (Statement LXXX, pdf 337) and 1895
(Statement XXIX, pdf 438–439).

## How the prices were read

The OCR pipeline (`docs/ocr_pipeline.md`) was tried on the 1895 tables first. The type is bold and the figures
touch, so glyph segmentation splits and merges badly: the Minneapolis and Chicago glyph models read about 70% of
cells right, and a model trained on hand-read 1895 cells (`scripts/ocr/train_from_cells.py`) reached 69% on
months it had not seen. Every Duluth price was therefore read by eye from the page images:

- 1895: `data/interim/hand/dlth_1895.txt`, keyed to the OCR page geometry (rows and columns of
  `scripts/ocr/layouts/dlth_1895.json`, rendered with `scripts/ocr/hand_sheet.py`); built with
  `scripts/hand/build_hand_prices.py`.
- 1892–94: `data/interim/hand/dlth_closes_1892_1894.txt`, one block per page (and a new block where the quoted
  contracts roll mid-month), `<day> <close> <close>`; built with `scripts/hand/build_hand_closes.py`.

Suffixes are kept in the `note`: A asked, B bid, S sellers, N nominal. A `!` marks a print that is broken or
doubtful (41 cells in 1895, 9 in 1892–94); the note says so and gives the reason.

## Checks

Both builders write a checks file next to the hand file (calendar, OHLC, a move of more than 3c in a day, and a
spread between two series of the same day that departs 1.5c or more from that month's median). Every check was
looked at against the page:

- 1892–94 (`dlth_closes_1892_1894_checks.csv`): 7 jumps and 38 spreads, all as printed. The jumps are real market
  moves that every Duluth contract (and Minneapolis) shows the same day: August 2, 1893 (+3½c), April 8, 1892 (+3c), June 11, 1892 (-5c in July, -3½c in September, Minneapolis the same) and January 7,
  1892 (-3⅛c in the January future).
  The spreads are the expiring month converging on the next one.
- 1895 (`dlth_1895_checks.csv`): 25 OHLC, 24 jumps, 90 spreads, all as printed. The OHLC cases are closes printed
  outside the day's high-low range (a source quirk); the July 8–9 break and the May 22 rally are real; the
  August-September spreads are the September contract converging.
- Dates of 1892–94 were also checked against the Minneapolis reports' own daily closes
  (`daily_prices_annualreportofmi00cham.csv`, `coo_31924096326149`, `coo_31924096326156`): the trading days agree
  except where Duluth printed no quote for a Minneapolis trading day (Lincoln's Birthday 1892 and 1894, Columbus
  Day 1892, election days), and the Duluth-Minneapolis spread of the same contract is steady day by day.

## Spot check

`scripts/hand/spot_check_hand.py data/interim/hand/spot_check 90 60` draws 90 random 1895 cells (cropped cell by
cell) and 60 random 1892–94 closes (listed beside the page's Duluth columns) and writes `sample.csv`. All 150 were
read again from the crops: **150 of 150 agree** (`--score`). This second reading is by the same reader as the first;
the independent check is the Minneapolis comparison above.

## Source quirks

- **January 1892 (pdf 104):** the printed date stub is out of step with the figures (the Sunday rows fall at 1, 3,
  11, 17, 24 and 29, though January 1892's Sundays were 3, 10, 17, 24 and 31). The 25 rows are dated as the month's
  25 trading days, which lines the page's Minneapolis column up with the Minneapolis report day for day.
- **October 14, 1892:** the May future prints 81¾ between 79½ and 78¾, with December steady; kept as printed and
  marked doubtful (79¾ fits).
- **July 1895:** the page's opening rule is missing, so from the September open on each column sits one place left
  of the layout's; the hand file is entered under the right (semantic) columns, and the spot-check crops shift
  for it.
- **April 24, 1895, cash No. 1 Hard:** the 4 of 64⅞ is broken and looks like 61⅞; entered as 64⅞.
- 1894 rows dated January 30 (July), February 26 (July), October 12 and 15 (December) have a broken digit or
  overstruck fraction; the reading that fits the neighbouring days and contracts is entered and marked doubtful.
