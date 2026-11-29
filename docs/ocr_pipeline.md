# OCR pipeline for daily price tables

Off-the-shelf OCR (the Internet Archive text layer and plain Tesseract) cannot read these tables: the
Minneapolis tables are printed sideways, the cells are full of dot leaders, and prices use small stacked
fractions (⅛ to ⅞). So the pipeline finds the table grid itself and reads each digit with a small
classifier trained on the volume's own typeface.

## Steps

| Step | Script | What it does |
| --- | --- | --- |
| 1. Fetch | `fetch_ia_pages.py <id> <first_leaf> <last_leaf>` | Page images (JP2) and leaf-to-printed-page map from archive.org |
| 2. Layout | `layouts/<exchange>_<year>.json` | Hand-written: leaves, printed page, month, and what each column holds |
| 3. Geometry | `layout.py`, `page.py` | Turn the page upright (Tesseract orientation check), deskew, find vertical rules, find row centres from digit-sized blobs, follow per-column drift on sheared pages |
| 4. Glyphs | `extract_glyphs.py <layout>` | Cut each cell into glyphs (digits, fraction, punctuation), saved to `data/interim/ocr/<id>/glyphs.npz` (not committed, rebuilt in seconds) |
| 5. Labels | `label_glyphs.py cluster / fractions / model` | For a new typeface: cluster glyphs, label clusters by eye, label fraction numerators and denominators, build the model in `models/` |
| 6. Build | `build_daily_record.py <layout>` | kNN glyph reading, price parsing, calendar alignment, checks, then writes `data/processed/daily_prices_<id>.csv` and `daily_movements_<id>.csv` |
| 7. Review | `review_checks.py`, `review_glyphs.py`, `spot_check.py` | Image crops of flagged cells and of a random sample, for reading by eye |
| 8. Compare | `../analysis/compare_mpls_cbot_1892.py` | Chicago minus Minneapolis for matching delivery months (see `docs/comparison_1892.md`) |

Hand corrections live next to the model, one file per volume:

- `models/<id>_cell_overrides.csv`: cells read by eye where the classifier was wrong or the print is damaged.
- `models/<id>_checks_reviewed.csv`: every check that fired, with what the page image shows (OCR error fixed,
  or "printed as read" when the source itself is odd).

`build_daily_record.py` reports unresolved checks; a volume is done when that count is 0.

## Checks

- **Weekly totals.** Receipts and shipments print a total row each week; the daily values must add up.
- **Calendar.** Rows are aligned to Monday–Saturday trading days and the printed day numbers by dynamic
  programming, so holidays, total rows and missing days cannot shift dates.
- **Price jumps.** A move of more than 3¢ in a day in any series.
- **Spreads.** Futures for different months and the cash grades move together; a cell whose spread to a
  related series departs ≥1¢ from its neighbours' median is flagged. This catches wrong units digits and
  wrong fractions that are still plausible prices.
- **Ranges.** For low @ high cells, the high must not be below the low and the range must be at most 5¢.
- **Unreadable / no quotes.** Cells with unknown glyphs, and days with no prices at all.

## Minneapolis 1892 (`annualreportofmi00cham`)

Daily wheat tables, printed pp. 57–68 (leaves 59–70), one page per month: receipts and shipments,
futures by delivery month for No. 1 Northern (and No. 1 Hard / No. 2 Northern in some months), track
(cash) prices by grade, and cash flax.

- Output: 3,088 prices and 307 trading days of receipts and shipments.
- 76 checks fired; all resolved against page images. About 66 cells corrected by hand.
- Random spot check of 150 cells against the page images: 150 correct
  (`data/interim/ocr/annualreportofmi00cham/spot_check_sample.csv`).
- Errors in the source itself (kept as printed, noted in the checks file): several weekly totals do not
  match their days (e.g. January receipts total 915,610 vs days summing to 1,115,610); no quotes on
  Nov 8 (election day), Dec 24 and Dec 31. April's futures rows are misprinted "May".
- Conventions: a contract month earlier than the table month belongs to the next year. "Old Aug./Old Sept."
  are old-crop contracts and "New" track prices are new-crop; both noted in `note`. The report does not
  say whether a single quote is a close, so `price_type` is `quote`; printed ranges become
  `range_low` / `range_high`.

## Chicago 1892 (`annualreportoftr3518chic`)

"Daily current prices for the leading speculative articles", printed pp. 62–84 (leaves 126–148, the left-hand
page of each month). Portrait pages with two tables stacked; the wheat-and-corn table is on top. Wheat columns:
No. 2 spring cash, then three "Regular No. 2" delivery months. Each cell is the day's range, low @ high
(`85¾@86½`), or a single price after leader dots.

- Output: 2,229 wheat prices (cash and futures, 1892-02 to 1893-07 delivery months) on every trading day of 1892.
  Days with no row match the 1892 exchange holidays (New Year, Washington's Birthday, Good Friday, Decoration Day,
  Fourth of July, Labor Day, the Columbian dedication days Oct 20–21, election day, Thanksgiving, Christmas).
- 14 checks fired after the final model; all reviewed against page images. 21 cells corrected by hand.
- New check for range cells: the high must not be below the low and the day's range must be at most 5¢. It caught
  leading 8s read as 6s that the jump check had missed.
- Spot checks of 150 random cells: the first sample found 5 errors (½ read as ⅛ or ¼); after relabelling those
  fraction classes a second sample found 2 (⅜/¾ confusions); a third, final sample found 1 (⅜ read as ¼).
  All were corrected. Expect roughly 1 cell in 150 still to be wrong, almost always the fraction.
  (`data/interim/ocr/annualreportoftr3518chic/spot_check_sample.csv`)
- Corn is printed in the same table but not read yet: its figures are set so tight that digits touch the `@`.
  The corn columns are `blank` in `layouts/cbot_1892.json`.
- Typeface-specific settings in the layout file: page `scale` and `normalize` (grey scans), `grid: strong_rules`
  (portrait stacked tables), `cell_pad`, and `glyph_params` (narrower glyph merge, cutting touching digit pairs
  with `models/cbot1892_split.npz`, joining fraction halves split along the bar, fixed digit-line height).
  Labelling work (cluster labels, fraction labels, fixes) is kept in `models/labels/cbot1892/`.

## Chicago 1888–1891 (`annualreportoftr3118chic`, `3218`, `3318`, `3418`)

Same table as 1892 ("Daily current prices ... cash, and deliverable in succeeding months at sellers'
option"), left-hand page of each month, top table: wheat (No. 2 spring cash, then Regular No. 2 delivery
months as printed in each month's header) and corn (left `blank`, not read). Prices over $1 are printed
`1 02¼@1 05`; they come out as cents (102.25). Layouts: `layouts/cbot_1888.json` … `cbot_1891.json`
(written by copying `cbot_1892.json`).

| Year | Volume | Leaves (Jan–Dec) | Printed pages | Prices | Checks | Cells fixed by hand | Spot check |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1888 | `annualreportoftr3118chic` | 224–246 even | 154–176 | 2,361 | 38 | 14 | 150/150 |
| 1889 | `annualreportoftr3218chic` | 210–232 even | 144–166 | 2,244 | 11 | 6 | 150/150 |
| 1890 | `annualreportoftr3318chic` | 134–156 even | 58–80 | 2,138 | 8 | 19 | 148/150, both fixed |
| 1891 | `annualreportoftr3418chic` | 134–156 even | 58–80 | 2,280 | 12 | 9 | 150/150 |

Every check was reviewed against the page image (`models/<id>_checks_reviewed.csv`); 0 unresolved in each
volume. Spot check samples: `data/interim/ocr/<id>/spot_check_sample.csv`.

- **Typeface.** The cbot1892 model misread these volumes badly (6 read as 8, 0 split in two). One new model,
  `models/cbot1888_91_glyphs.npz`, was labelled across all four volumes together: their glyph dumps are
  joined with `combine_glyphs.py` into `data/interim/ocr/cbot1888_91/glyphs.npz` (200 clusters, 16
  numerator and 12 denominator clusters, 43 glyph fixes after reading every fraction sheet). Labels in
  `models/labels/cbot1888_91/`.
- **New layout options** (all opt-in; 1892 layouts unchanged):
  `row_max_gap` (70 here) keeps a table together across one blank holiday row; page-level `row_span`
  (Dec 1888, where two dashed holiday rows split the table) takes all text rows between two y values;
  `min_col_width` (150) drops a "rule" that is really a tall stroke inside a column; page-level
  `extra_rules` adds a faint rule the detector missed (Feb 1888, first column); `glyph_params.SPLIT_RUN_PENALTY`
  makes the cutter for touching digits avoid cutting through the hollow of a 0/6/8/9.
- **"Year" contract.** Oct 1889 and Dec 1891 quote a "Year" future (delivery any month to the end of the
  calendar year at seller's option). It has no single delivery month, so `contract_month` is empty and the
  `note` says so.
- **Source oddities kept as printed** (noted in the checks files): a few cells with high below low
  (e.g. Feb 1888 77⅝@77⅛, May 1888 cash 88⅞@88, July 1889 cash 85@83½); very wide ranges around the
  September 1888 corner (cash 104@126, 125@150 on Sept 27–28) and on 15 and 17 August 1891; months where a
  column is empty or missing (Nov futures in Aug 1890 are all leader dots; Dec 1890 prints no cash column).

## Chicago 1893, 1896, 1897, 1899

Same report series and table as 1892 (left-hand page of each month, wheat columns of the top table; corn left
`blank`). Layouts `layouts/cbot_1893.json`, `cbot_1896.json`, `cbot_1897.json`, `cbot_1899.json`; delivery-month
headers were read from each page image.

The typeface is the 1892 one, but the 1892 model misread glyphs it had not seen (8 read as 3 at the 81-82 price
level, digits touching a leader dot, 9s and 2s cut by a row line). Rather than relabel from scratch, each year's
model extends the previous one (`augment_model.py`): about 240 glyphs farthest from the old model were labelled by
eye (`models/labels/cbot<year>/glyph_labels.csv`), plus, for 1893, clean digit clusters. Chain:
`cbot1892` → `cbot1893` → `cbot1896` → `cbot1897`; 1899 reads well with `cbot1897` unchanged. The split model is
still `cbot1892_split.npz`.

| Year | Source id | Leaves (pp.) | Wheat prices | Trading days | Checks (all reviewed) | Cells by hand | Spot check |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1893 | `annualreportoftr3618chic` | 116–138 (60–82) | 1,902 | 295 | 10 | 18 | 149/149 (1 sampled cell blank) |
| 1896 | `annualreportoftr3918chic` | 154–176 (60–82) | 1,745 | 301 | 8 | 12 | 150/150 |
| 1897 | `annualreportoftr4018chic` | 142–164 (62–84) | 2,344 | 299 | 28 | 15 | 149/150, error fixed |
| 1899 | `annualreportoftr4218chic` | 154–176 (62–84) | 1,979 | 299 | 9 | 1 | 150/150 |

Spot-check samples are in `data/interim/ocr/<id>/spot_check_sample.csv`.

- **1893.** Late January's February contract is quoted as a high only (`.... @ 74½`); recorded as a single quote.
- **1896.** One smudged digit (Mar 24 June high) read as 63 from the neighbouring days; noted in the override.
- **1897.** From October the table adds cash No. 2 red winter and No. 1 northern spring, and December has four
  delivery months, so those pages have 5–7 wheat columns. December 1897 (the Leiter corner) has prices of $1 and
  over, printed `1 03`, which parse as 103; ranges of up to 9¢ a day in December and on Aug 24 are as printed.
  One low printed `24⅜` (Sept., Jul 31) is a misprint for 74⅜. November and December cells are set against the
  column rule, so those two pages take a narrower left `cell_pad` (a per-page `cell_pad` override, new in
  `extract_glyphs.py`). The spot check found one cell with a leader-dot speck read as a leading 3 (`3 95¾`); the
  same error in the next row was fixed too.
- **1899.** The cash column is headed only "Cash" and the futures "Regular" (no grade); `grade` is recorded as
  printed ("grade not stated" / "Regular").

## Chicago 1894, 1895, 1898, 1900 (microform scans `5222970_37`, `5222970_38`, `5222970-41`, `5222970-43`)

The same table as 1892 ("Daily current prices ... Cash, and deliverable in succeeding months"), top table of the
left-hand page of each month, wheat only (corn columns `blank` as in 1892). These volumes are Internet Archive
microform scans: white background, about 3400 x 2200 px, sharper and larger type than the 1892 scan.

| Year | Source id | Leaves (step 2) | Printed pages | Prices | Checks | Cells fixed by hand | Spot check (150 cells) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1894 | `5222970_37` | 133–155 | 60–82 | 1,975 | 12 | 19 | 150 / 150 |
| 1895 | `5222970_38` | 141–163 | 60–82 | 1,933 | 25 | 45 | 146 / 150, 4 fixed |
| 1898 | `5222970-41` | 139–161 | 62–84 | 2,172 | 90 | 38 | 148 / 150, 2 fixed |
| 1900 | `5222970-43` | 151–173 | 62–84 | 1,913 | 14 | 23 | 150 / 150 |

"Cells fixed by hand" counts `models/<id>_cell_overrides.csv` rows, including date cells and the cells the spot
check found wrong. Every check that fired was reviewed against the page image (`models/<id>_checks_reviewed.csv`),
and all four volumes build with 0 unresolved. Spot-check samples are in `data/interim/ocr/<id>/spot_check_sample.csv`.

- **Model.** The 1892 model read these scans poorly (median kNN distance 3 to 4 times that of 1892), so the four
  volumes share a new model, `models/cbot_microform_glyphs.npz`. It was labelled from all four volumes together
  (160 clusters, then fraction numerators and denominators, then every fraction class checked by eye on its contact
  sheet, with about 190 glyph fixes). The labelling work is in `models/labels/cbot_microform/`. To rebuild it, run
  `extract_glyphs.py` on the four layouts and concatenate their `glyphs.npz` arrays (`rec`, `feat`, `parts`, `img`)
  in the order 1894, 1895, 1898, 1900 into `data/interim/ocr/cbot_microform/glyphs.npz`. The glyph fixes for each
  volume are also copied into `models/<id>_overrides.csv`. The 1892 split model and glyph settings are reused
  unchanged, with `scale: 0.86`, which brings the row pitch (33 px) and digit height in line with 1892 after its
  0.72 scale.
- **Grid.** Two opt-in layout keys were added to `page.py` (`strong_rules` grid only; the 1892 layouts do not set
  them, and their outputs are unchanged). `rule_min_frac` (default 0.75) sets how much of the table body a column rule
  must cover: the rules on some of these pages are faint and broken, so the microform layouts use 0.15. `rule_min_gap`
  drops the shorter of two candidate rules closer than that many pixels, because the sharp figures stack into
  rule-like ridges. The last corn column has no right-hand rule, so the grid stops one column short of 1892's.
- **Headers.** Delivery months change during the year and were copied from each month's page into the layout file.
  For example, 1898 January to April shows May, July and Sept., and 1900 from May on shows only two wheat futures.
  The cash heading is "No. 2 spring" in 1894 and 1895 and "No. 2" in 1898. In 1900 it reads "Cash" or "Regular",
  as printed.
- **Prices of $1 and more (1898).** These are printed with a separate "1" (`1 05½@1 07`) and a "$" on the first
  row of the month. The cutter drops the separate 1, so the pipeline returns `105½@107` correctly. The "$" was
  sometimes read as a digit, and those first-row cells were fixed by hand.
- **Source quirks kept as printed.** In 1898, during the Leiter corner and the spring squeeze, cash ranges reach
  25¢ in a day (May: `1 69 @1 75`, `1 73 @1 85`) and cash in June and July is quoted with wide ranges (`73@87`).
  These failed the range check and are marked "printed as read" in the checks file.
- **Dates.** Day numbers in the date column are often misread (`21` for 22, `24` for 21), but rows are aligned to
  the calendar, so dates come out right. Every misread was checked against the image. Three date cells were set by
  hand where the alignment would otherwise have picked the wrong missing day (1895-12, 1900-02, 1900-11). Days with
  no row are exchange holidays, as in 1892.
- **Residual risk.** The spot-check errors were 6 read as 5 or 1 in the integer part (1895: 60→61, 56→54, 63→65;
  1898: 90→91), one fraction (¼ for ⅛), and one lost digit that did not change the value. Expect roughly 1 to 2 cells
  in 150 still wrong in 1895 and 1898, where the type is lighter.

## Adding a volume

1. Fetch the pages and write a layout file (copy `layouts/mpls_1892.json`).
2. Run `extract_glyphs.py`. If the typeface differs, run `label_glyphs.py` to build a model. If it is the same
   typeface but the checks show many misreads, label the old model's outliers and extend it with `augment_model.py`.
3. Run `build_daily_record.py`, review every check, add overrides, repeat until 0 unresolved.
4. Run `spot_check.py` and read the sample by eye. Record the result here.
