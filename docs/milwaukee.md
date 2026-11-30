# Milwaukee Chamber of Commerce: daily wheat futures and freight, 1886–1897

Exchange code `MILW`. Sources are the Chamber's *Annual report of the trade and commerce of Milwaukee*,
HathiTrust full-view scans, read from the PDFs (`scripts/ocr/fetch_pdf_pages.py`).

## Coverage

Of the 1886–1900 reports, only four were scanned and print a futures column. The years in between were never
digitised, and from 1898 the daily table prints cash grades by sample only.

| Year | Volume | PDF pages (printed) | Futures columns | Prices | Days | Doubtful cells | Lake freight page |
|---|---|---|---|---|---|---|---|
| 1886 | `umn.31951002235448w` (bound 1884–86) | 377–382 (58–63) | two, "S.O." front and second month | 1,147 | 300 | 32 | pdf 467 (p. 146) |
| 1891 | `umn.319510022354371` (34th report) | 84–89 (75–80) | two, "S.O." | 930 | 304 | 10 | pdf 182 (p. 173) |
| 1895 | `umn.319510022354355` (38th report) | 92–97 (87–92) | one, "No. 2 S.O." | 604 | 304 | 18 | pdf 183 (p. 178) |
| 1897 | `osu.32435052573086` (40th report) | 95–100 (90–95) | one, "No. 2 S.O." | 536 | 268 | 10 | pdf 184 (p. 179) |

- **Missing years.** No report for 1887–1890, 1892–1894 or 1896 is scanned at HathiTrust or the Internet Archive.
- **No futures column.** The 1898 (`osu.32435052573177`), 1899 (`osu.32435052573037`) and 1900 (`osu.32435052573128`)
  reports print only No. 1 Northern, No. 2 Northern, No. 2 Spring, No. 3 and No. 4 by sample.
- **Inventory corrections** (`sources/inventory.csv`):
  - `osu.32435052573276`, labelled "V26 1893-1894", is the 1883 report.
  - `osu.32435052573185`, labelled "V28 1895-1896", is the 1885 report.
  - The 1891 and 1895 volumes (`umn.319510022354371`, `umn.319510022354355`) were missing from the inventory and
    have been added.

Outputs: `data/processed/daily_prices_<source_id>.csv`, one per year, in the standard schema (`docs/schema.md`).

## Contract grade

Futures in Milwaukee were "S.O." (seller's option) contracts. The contract grade was **No. 2 Spring until
December 1897, then No. 1 Northern**. The 1897 report says so on p. 95: "the contract grade (which was No. 2 Spring
in this market until December, 1897, when No. 1 Northern became the contract grade)". In the 1897 table the
heading changes to "No. 1 North'n May" from 13 November 1897, so those rows carry `grade = "No. 1 Northern"`.
Every earlier row is `No. 2 spring`.

Chicago's contract grade was Regular No. 2, which admitted winter as well as spring wheat. Milwaukee's contract was
spring wheat only. The median Milwaukee minus Chicago difference, for the same delivery month and day using range
midpoints, was:

- 1886: about 0 (−0.3 to +0.5 cents by contract).
- 1891: about −2 to −5 cents.
- 1895: about +0.3 to +1.1 cents.
- 1897: about 0, with the December 1897 contract at −1.1 cents.

So for the terrain map the hub grade list is `["No. 2 spring", "No. 1 Northern"]`. The grade difference is part of
what the map shows, not something removed from it.

## Method: read by eye, not the glyph model

The Milwaukee tables use a different typeface from the Chicago and Minneapolis reports. Their cells are "low a high"
ranges with stacked fractions. About 1,600 cells did not justify labelling a new glyph model, so every cell was
read by eye and checked automatically.

1. **Crop sheets.** `scripts/transcribe/crop_rows.py <year> <pdf page> <out_dir>` deskews the page and finds the
   text rows. It then writes sheets with the row index, the date column and the futures column(s). Geometry is in
   `data/interim/transcriptions/milw_crops.json`, and row centres are in `data/interim/transcriptions/rows/`.
2. **Transcription.** Each row was typed into `data/interim/transcriptions/milw_<year>.txt`, citing the PDF page,
   printed page and row index. The format is documented in `scripts/transcribe/milw_futures.py`.
   - Fractions use letters: e=⅛, q=¼, t=⅜, h=½, f=⅝, r=¾, s=⅞.
   - A note starting with `?` marks a doubtful glyph. Those prices get `ocr_confidence = 0.5`.
   - Evident misprints are corrected, as in the Chicago volumes, and the note records what was printed. They are
     written `printed>used` in the transcription. There are six:
     - an inverted 6/9: "94 a 64¼" for 94¼ in 1891, and "67 a 97¼" for 67¼ in 1897;
     - a wrong tens digit: four cells in 1886, 1891 and 1897.
   - Misprints without one clear correction are kept as printed, with a note. Examples:
     - eleven 1886 cells with the low above the high;
     - 1897-08-25 December, "83⅜ a 93¼".
   - A date printed as Sunday 10 January 1886 is taken as Monday the 11th.
3. **Build and checks.** `python3 scripts/transcribe/milw_futures.py data/interim/transcriptions/milw_<year>.txt`
   writes the CSV and `data/interim/transcriptions/<source_id>_checks.csv`. The checks are:
   - **calendar:** no Sundays, and days increase;
   - **range:** high ≥ low, and high − low ≤ 5 cents;
   - **jump:** a low that moves more than 3 cents away from both neighbours while they agree;
   - **chicago:** the day's Milwaukee − Chicago difference departs by more than 2.5 cents from that contract's median.

   Every flagged row was looked at again on a 2× zoom. What remains in the check files falls into three groups:
   - **Printed misprints left as printed** (range and jump checks). Example: the 1886 cells where the low is
     printed above the high.
   - **Real wide days.** 1891-08-15 and 08-17, when Chicago September ranged 100¾ to 111½ in the August 1891
     export rush.
   - **Real Milwaukee/Chicago dislocations** (chicago check).
     - 1891: Milwaukee May traded at Chicago parity from 14 to 30 April, against a −4.7 cent median.
     - 1897: Leiter's December corner in Chicago, late August.

## Blind spot check

`scripts/transcribe/milw_spot_check.py render <dir>` drew 30 random quoted cells per year (seed 20261130).
It rendered them without the transcribed value. They were re-read from the images into
`data/interim/transcriptions/milw_spot_reads.txt`, and `compare` scored the result:
**119 of 120 agree** (`data/interim/transcriptions/milw_spot_check.csv`).

The one disagreement is 1897-12-22 May, low "92½" against a re-read of "92¼". On a 4× zoom the printed denominator
is broken and could be either. The cell is now marked doubtful (`ocr_confidence` 0.5) and keeps ½.

## Freight: Milwaukee to Chicago equivalent via Buffalo

No printed Milwaukee-to-Chicago grain rate was found for these years. Sources checked:
- the ICC 1902 *Railways in the United States* (`cu31924092554231`);
- the Wisconsin Railroad Commissioner reports on the Internet Archive;
- the UW digital collections, which could not be reached from the build environment.

Grain did not move from Milwaukee to Chicago in volume, because both shipped east by lake. Both Chambers did print
the weekly lake rate on wheat to Buffalo. If both cities' wheat prices off Buffalo:

    P_MKE = P_BUF − f_MKE,  P_CHI = P_BUF − f_CHI   ⇒   P_MKE = P_CHI − (f_MKE − f_CHI)

So with `freight_sign = −1`, the hub's freight is the differential `d = f_MKE − f_CHI`.

- **Milwaukee → Buffalo.** These are read from the Milwaukee "Freights by lake and canal" tables, wheat column. In
  1886 and 1891 a footnote says the wheat rates are from Milwaukee and the corn rates from Chicago. The 1895 and
  1897 tables have no footnote and are read the same way. The rates are in
  `data/interim/freight/milwaukee_buffalo_lake_wheat.txt` and `…_weekly.csv`:
  - 1886: 35 weeks;
  - 1891: 33 weeks;
  - 1895: 33 weeks;
  - 1897: only 9 weeks, since most weeks print dots.
- **Chicago → Buffalo.** These come from `data/interim/freight/chicago_buffalo_lake_wheat_weekly.csv`: the CBOT
  "Lake (steam) and rail freights" tables, "To Buffalo, Wheat per bu.", 1886–1899. They were read by eye; sources
  and leaves are in the file. The 1900 Chicago report has no Buffalo column.
- **Matching.** `scripts/transcribe/milw_freight.py` pairs each Milwaukee week with the nearest Chicago week ended
  within 4 days and takes range midpoints. It writes `data/processed/freight_rates_milwaukee_chicago.csv` in the
  `freight_rates_stpaul_chicago.csv` columns, with two `rate_type`s:
  - **`weekly lake differential via Buffalo`** is in force for the 7 days ending on the Milwaukee week-ended date.
  - **`season median lake differential via Buffalo`** is that year's median weekly differential, applied to the
    whole calendar year so that closed-season days still get a freight. This is an assumption, not a printed rate;
    the terrain map records which type each day used.

The differential is small. Its median is −0.125 c/bu in 1886 and 1891 and 0 in 1895 and 1897, and weekly values
run from −1.25 to +0.75. Milwaukee's implied price is therefore within about a cent of Chicago's. In practice the
Milwaukee hub's elevation is the Milwaukee − Chicago price difference itself.

Caveats:
- the Chicago series is the steam rate, while the Milwaukee tables do not say steam or sail;
- Buffalo is only one destination;
- rail rates east, which mattered in the closed season, are not used.
