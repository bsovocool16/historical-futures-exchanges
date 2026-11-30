# OCR pipeline for daily price tables

Off-the-shelf OCR (the Internet Archive text layer and plain Tesseract) cannot read these tables: the
Minneapolis tables are printed sideways, the cells are full of dot leaders, and prices use small stacked
fractions (⅛ to ⅞). So the pipeline finds the table grid itself and reads each digit with a small
classifier trained on the volume's own typeface.

## Steps

| Step | Script | What it does |
| --- | --- | --- |
| 1. Fetch | `fetch_ia_pages.py <id> <first_leaf> <last_leaf>` | Page images (JP2) and leaf-to-printed-page map from archive.org |
| 1b. Fetch (PDF) | `fetch_pdf_pages.py <pdf> <source_id> <first> <last>` | Page images from a supplied PDF (HathiTrust downloads) into `data/raw/hathi/<id>/`, one PNG per PDF page |
| 2. Layout | `layouts/<exchange>_<year>.json` | Hand-written: leaves, printed page, month, and what each column holds |
| 3. Geometry | `layout.py`, `page.py` | Turn the page upright (Tesseract orientation check), deskew, find vertical rules, find row centres from digit-sized blobs, follow per-column drift on sheared pages |
| 4. Glyphs | `extract_glyphs.py <layout>` | Cut each cell into glyphs (digits, fraction, punctuation), saved to `data/interim/ocr/<id>/glyphs.npz` (not committed, rebuilt in seconds) |
| 5. Labels | `label_glyphs.py cluster / fractions / model` | For a new typeface: cluster glyphs, label clusters by eye, label fraction numerators and denominators, build the model in `models/` |
| 6. Build | `build_daily_record.py <layout>` | kNN glyph reading, price parsing, calendar alignment, checks, then writes `data/processed/daily_prices_<id>.csv` and `daily_movements_<id>.csv` |
| 7. Review | `review_checks.py`, `review_glyphs.py`, `spot_check.py`, `show_cells.py` | Image crops of flagged cells, of a random sample, of every low-confidence cell (`spot_check.py <layout> low <dir>`), or of any cells named month:row:col, for reading by eye |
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
- **Open/high/low/close.** Where a table prints the day's open, high, low and close of one contract, the open and
  close must lie within the low–high range.
- **Low confidence.** Not a check, but `build_daily_record.py` writes `low_confidence.csv` (cells where the glyph
  votes were not unanimous). In 1893 most misreads that passed every check (½ read as ⅛, 9 as 6) were among them,
  so a volume's review should include `spot_check.py <layout> low <dir>`.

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

## Chicago 1886 (`annualreportoftr2918chic`)

29th annual report (IA metadata says "v.29(1896)"; the text is the 1886 report). Same table and typeface as
1888–1891, so `layouts/cbot_1886.json` is a copy of `cbot_1888.json` and uses the `cbot1888_91_glyphs.npz` model
unchanged. Wheat on the left-hand page of each month: leaves 202–210 and 214–226 even (212–213 are blank
plates), printed pages 148–170. Delivery-month headers read from each page image.

| Year | Prices | Checks (all reviewed) | Cells fixed by hand | Spot check |
| --- | ---: | ---: | ---: | --- |
| 1886 | 2,338 | 6 | 14 | 150/150 (seed 18860) |

- **July.** Two blank holiday rows (July 3 and 5) split the table; page-level `row_span` [865, 1680] keeps
  July 1–2.
- **Low-confidence review.** All 19 low-confidence cells were read; two were ½ read as ¼ and are overridden.
- **Printed as read:** Feb 4 March future 75½@79⅝ (a 4¢ range against neighbours of under 1¢), Apr 7 wide
  ranges in June and July, Oct 12 cash 70. April 6 (city election) is not printed.
- **Residual risk.** Feb 12 June 86⅜@86¾ has a broken numerator (read as ⅜; ⅝ is possible).

## Chicago 1887 (`5222970_30`)

The 1887 report is not on IA as a scanned book; it is microform volume 30 (`5222970_30`). Wheat on leaves
231–253 odd, printed pages 152–174; same columns and delivery-month pattern as 1886. The microform scan
reads best with `cbot_microform_glyphs.npz` (95 unresolved before review, against 123–136 with the
cbot1897 and cbot1888_91 models). `layouts/cbot_1887.json` was copied from `cbot_1894.json` (scale 0.86).

| Year | Prices | Checks (all reviewed) | Cells fixed by hand | Spot check |
| --- | ---: | ---: | ---: | --- |
| 1887 | 2,318 | 30 | 70 | 150/150 (seed 1887) |

- **Blank holiday rows.** Single blank rows split the table at the default gap; layout-level
  `row_max_gap` 70 bridges them. July's first rows still split off, so page-level `row_span`
  [900, 1700] takes every text row of the table.
- **April.** A dotted Sunday row "10" is printed; its date cell is blanked by override so the row drops
  out of calendar alignment.
- **Misreads.** The scan is soft: 0 read as 1 (80 → 81), light 7 read as 4 or 5, and split fractions.
  About 60 cells were fixed from the check sheets and 9 more from reading all 113 low-confidence cells.
- **Printed as read.** The June wheat corner collapse gives very wide ranges on June 14–15 (cash 73@92,
  July 73½@83¾; cash 69@78⅛, July 70@76¾, August 72½@78) and June 29 cash 64⅝@69¾. High printed below
  low: Mar 4 April 74½@74, Mar 9 cash 79¼@79⅛, Mar 10 76⅝@75⅞, Mar 12 76½@76¼, Jul 16 October
  74⅞@74⅜, Aug 22 September 69⅞@69⅜, Nov 25 December 76⅜@75⅝, Dec 10 January 78⅝@78½, Dec 16 cash
  75½@75⅜. July 28 is printed as "25".
- **Residual risk.** Fractions are the weak point on this scan; a ⅛/⅜ or ⅝/⅞ confusion in a cell the
  model was confident about would not show up as a check.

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

## Minneapolis 1893 (`coo_31924096326149`)

Eleventh annual report, HathiTrust coo.31924096326149, read from the supplied PDF. "Table giving the opening,
highest, lowest and closing price of Minneapolis wheat market", printed pp. 60–71 (PDF pp. 67–78), sideways,
one page per month. No receipts or shipments. Columns: No. 1 Hard current month close, No. 1 Northern current
month close, an open/high/low/close block for the active No. 1 Northern contract, one or two more No. 1 Northern
contract closes, No. 2 Northern current month close, and track closes for No. 1 Hard, No. 1 Northern and
No. 2 Northern (August adds "New 1 Nor.", printed as dots only). From November 16 the OHLC block switches from
the December to the May option (`columns_from` in the layout).

- Output: 3,613 prices (open, high, low, close, ranges as `<type>_low/_high`), each with printed page and PDF page.
- 76 checks fired after the final model; all reviewed against page images. 123 cells read by hand
  (`models/coo_31924096326149_cell_overrides.csv`), most of them found by reviewing all 203 low-confidence cells.
- Spot check of 150 random cells (seed 4242) after that review: 150 correct
  (`data/interim/ocr/coo_31924096326149/spot_check_sample.csv`). An earlier sample, before the low-confidence
  review, found 3 wrong (59⅞ read 56⅞, 55½ read 55⅛, 53¾ read 55¾).
- Source oddities kept as printed: several opens or closes outside that day's printed high–low; "71 -¾" (Jan 7
  high); "65⅓" and "71⅓" are broken ⅛s and were read as ⅛. Track ranges such as "61 -3" are 61–63.
- Layout settings: `scale` 0.58 (600 dpi bilevel down to the 1892 glyph size), `rotation: cw`, `grid: regular`
  (the rules are too faint to find, so columns are fitted as x0 + k × `col_pitch`, with a hand `grid_x0` on three
  pages), `min_row_prices` 3 (header rows are not days), and `glyph_params` for this typeface: `FRAC_GAP` (fraction
  halves across a wider gap), `DASH_NOMERGE`, `ARC_MAX_W`/`ARC_GAP` (0s broken into two arcs), `THIN_RULE_H`,
  `MIN_GLYPH_W`, `MAX_GLYPH_W`. Labelling work is in `models/labels/mpls1893/`.

## Minneapolis 1894 (`coo_31924096326156`)

Twelfth annual report, printed pp. 55–66 (PDF pp. 62–73), same table design as 1893; August–October add old-crop
contracts ("Old Aug.", "Old Close") and old/new-crop track grades (`Old ...` grades get the note "old-crop wheat").
The type is condensed and broken: a 0 prints as "()" or as one arc, a 5's top bar is a separate speck, the 3 of ⅜
often breaks to a stroke like a 1, and digits touch. Connected components therefore do not give glyphs, so this
year uses fixed-pitch segmentation (`INT_PITCH`, opt-in, see below).

- Result: 3845 prices, 35 checks, all reviewed by eye against the page (0 unresolved). Every value carries `page`
  (printed) and `pdf_page`.
- Segmentation: `glyph_params` `INT_PITCH` 14.5 and `LINE_H` 23. In each price cell the ink is split at range
  dashes; a segment that starts with full-height ink has its first `INT_DIGITS` (2) digits cut every `INT_PITCH`
  px (each cut moved to the least-inked column within ±`PITCH_SLACK` px) and the rest up to the dash becomes one
  fraction glyph; a segment narrower than `FRAC_MAX_W` is one glyph (a fraction-only high such as "-⅝"). Anything
  else falls back to the usual component grouping. Glyphs are clipped to the text line, so ink from the rows above
  and below does not leak in. Other layouts do not set `INT_PITCH` and are unchanged.
- Model: `models/mpls1894_glyphs.npz` from cluster labels plus numerator/denominator labels
  (`models/labels/mpls1894/`; these index the glyph file from before the last segmentation fix, 16,319 glyphs, so
  rebuilding the model from them needs that cut; the committed model is the one used). `merge_model` stays the
  1893 model so that glyph cuts do not move when the 1894 model is rebuilt.
- The model confuses ⅜ with ⅛ (the 3 breaks to a 1-like stroke) and a broken 0 with 1. Every cell read with ⅛ (324)
  or ⅜ (236), every low-confidence cell (142) and every flagged cell was checked against the full-resolution page;
  about 35 ⅜s read as ⅛ and a handful of 60s read as 61 are corrected in `coo_31924096326156_cell_overrides.csv`
  (150 overrides in all, including date cells).
- Spot check: 150 random price cells (seed 1894) against the full-resolution page: 150 agree.
  A second, independent sample (seed 31894, 150 cells) was read by eye on the crop sheets during the merge: 150
  agree. Neither sample has a filled-in `spot_check_sample.csv` (no per-cell scored file is committed for 1894);
  re-draw with `spot_check.py` and fill `read_by_eye` by hand if one is needed.
- Kept as printed (in `coo_31924096326156_checks_reviewed.csv`): opens or closes outside the day's printed
  high–low (e.g. Nov 15 December close 58¼–⅜ under a low of 59⅛); old-crop track on Aug 20 (Hard 58½ under
  No. 1 Northern 59) and Aug 30 (58, 53, 55); Dec 17 track No. 1 Hard 57 under No. 1 Northern 58. July 3 and 4
  print dots only. Ambiguous: Jan 3 May lowest has a broken numerator (3 or 5) and is read 60⅜ to agree with the
  opening.

## Minneapolis 1897 (`coo_31924096326180`)

Fifteenth annual report, HathiTrust coo.31924096326180 (Cornell copy). The page images are the lossless
12-page extracts of the supplied PDF kept on branch `raw/mpls-table-pages`; `leaf` in the layout is the page
number in the full PDF (58–69) and the printed page is PDF page − 5 (53–64). Same table design as 1893/1894:
No. 1 Hard current month close, No. 1 Northern current month close, an open/high/low/close block for the active
No. 1 Northern option, one to three more No. 1 Northern option closes, No. 2 Northern current month close, and
track No. 1 Hard / No. 1 Northern / No. 2 Northern. August and September print old- and new-crop track grades
(six track columns; `Old ...`/`New ...` grades get "old-crop wheat"/"new-crop wheat" notes). No receipts or
shipments. The layout is generated by `scripts/ocr/layouts/make_mpls_1897_98.py` (with 1898).

- Result: 3,987 prices, 90 checks, all reviewed against the page (0 unresolved,
  `models/coo_31924096326180_checks_reviewed.csv`). Every value carries `page` (printed) and `pdf_page`.
- Segmentation: the 1894 fixed-pitch settings (`INT_PITCH` 14.5, `LINE_H` 23) plus two new opt-in
  `glyph_params`, used only by this layout and 1898:
  - `DOLLAR_GAP` (12): prices of $1 and over (Aug 20 – Sept 15, 82 values) print as "1.01½" with a
    decimal point. A cell whose first piece is a narrow full-height "1" followed by a gap of at least
    `DOLLAR_GAP` px keeps the "1" as its own glyph and starts the pitch cut after the point, so "1.01½" reads
    "101½" (like the "1 03" of Chicago 1897 and Minneapolis 1891).
  - `PITCH_SPECKS`: faint fraction numerators often print as one or two specks; in the pitch path specks
    between the first and last solid piece of the cell are kept as ink of the fraction glyph (otherwise "70⅛"
    lost its numerator and read "70/8"), and the dash test needs a 6 px wide piece.
- Model: `models/mpls1897_glyphs.npz` = the 1894 model plus 312 glyphs labelled by eye from three outlier
  rounds (`models/labels/mpls1897/glyph_labels.csv`, indexed to the committed segmentation).
- Review: every flagged cell and every row holding one was read on the full-resolution page; then every price
  cell read with ⅛, ⅜ or ⅝ (all of them, about 1,580 with the low-confidence cells) and every other cell with
  a ¼, ½ or ¾ that was low-confidence (about 860) were read on crop sheets. 555 cells are read by hand
  (`models/coo_31924096326180_cell_overrides.csv`). As in 1894 the type breaks the 3 of ⅜ to a stroke like a 1
  and the 4 of ¼ to a 1 (so ¼ reads as ½), which accounts for most overrides; a few numerators are too faint to
  tell 3 from 5 and are noted as read.
- Spot check (seed 1897, 150 random price cells, `data/interim/ocr/coo_31924096326180/spot_check_sample.csv`,
  `read_by_eye` filled by reading each crop): 145 agree. Three were misreads (86¼ read 86½, 84¼ read 83½,
  71⅜ read 71⅝; all three now overridden), one ("88⅞-9") is the same value written differently, and one
  (Apr 14 No. 1 Northern May high, read 67⅞) has a numerator I could not make out and is left as `?`.
  The sample was drawn before the last ¼/½/¾ review, so the committed data are somewhat better than 145/150.
- Kept as printed (in the reviewed checks): opens or closes outside the day's printed high–low (e.g. Aug 21
  September close 97⅞ above a high of 97⅛; Dec 27 May open 90⅜ below a low of 90¾); Nov 5 track No. 1
  Hard "99⅛" between 91s (probably a misprint for 91⅛, left as printed); the wide track ranges of August
  (e.g. 102⅞–105⅞) and the No. 2 Northern track spreads. Highs printed as a fraction only ("81⅞-½") are read
  as the next whole cent (81⅞–82½) when the fraction is below the low's. Feb 15 track No. 1 Northern is
  smudged and left out. June: the heading over the open/high/low/close block is misprinted "May." (the May
  option had expired); the layout treats it as July.
- Date cells: 20 rows whose date figure is broken or dotted (e.g. "4" for 3, "29" for 20) are placed by the
  calendar; one header row in April could not be placed and is not a day.

## Minneapolis 1898 (`coo_31924096326198`)

Sixteenth annual report, HathiTrust coo.31924096326198 (Cornell copy). Page images as for 1897: lossless
12-page extracts of the supplied PDF on branch `raw/mpls-table-pages`, `leaf` = page number in the full PDF
(55–66), printed page = PDF page − 5 (50–61). Same table design and the same layout generator
(`scripts/ocr/layouts/make_mpls_1897_98.py`); three track grades all year, no receipts or shipments.

- Result: 3,782 prices, 86 checks, all reviewed against the page (0 unresolved,
  `models/coo_31924096326198_checks_reviewed.csv`). Every value carries `page` and `pdf_page`.
- Segmentation: the 1897 settings, except `DOLLAR_GAP` 2. In 1898 the dollar prices (561 values, Feb 17 –
  June 13, the Leiter corner; up to 162 for No. 1 Hard May on May 9) print as "100¾" with no
  point, so the gap after the "1" is small. The extra width test in `glyphs.py` (what follows the "1" must
  still be a full two-digit cell wide) keeps 1894 and 1897 unchanged.
- Model: `models/mpls1898_glyphs.npz` = the 1897 model plus 154 glyphs labelled by eye
  (`models/labels/mpls1898/glyph_labels.csv`).
- Review: every flagged cell (and its row) read on the page; every price cell of October–December read on
  crop sheets; in January–September every cell with ⅛, ⅜ or ⅝ and every low-confidence cell. 261 cells are
  read by hand (`models/coo_31924096326198_cell_overrides.csv`), mostly broken ¼/½/¾ and ⅜/⅝ numerators; a
  few numerators too broken to tell 3 from 5 are read from the day's high/low and say so in the note.
- Spot check (seed 1898, 150 random price cells, `data/interim/ocr/coo_31924096326198/spot_check_sample.csv`,
  `read_by_eye` filled by reading each crop): 146 agree. Two were misreads (Aug 2 track No. 1 Northern 79¾
  read 79¼; Aug 5 No. 1 Hard August 85½ read 85¼; both now overridden). Two have a broken numerator I could
  not read (Jan 7 May low and Jan 29 May high, recorded `88?/8` and `95?/8`; the data keep 88⅝ and 95⅝, which
  fit the day's range but are not confirmed).
- Kept as printed (in the reviewed checks): opens or closes outside the printed high–low (e.g. Feb 1 May close
  95⅜–¾ above a high of 94¼; June 20 July open 87, high 83, low 75; Dec 16 May open 62¼ against 65⅛–66¼);
  ranges printed high below low ("59⅜-¼", "64¾-½"); the large Leiter-corner moves of April–June; Aug 23 August
  option closes 76/75/70 after 85/84/80 the day before (expiring month); the irregular track spreads.
- Date cells: July's first row prints "1" (July 2 and the 4th are missing); the figure was misread, which put
  the row on July 4, so the date cell is overridden. Nine other broken date figures are placed correctly by
  the calendar and checked by eye.

## Minneapolis 1895 (`coo_31924096326164`)

Thirteenth annual report (https://hdl.handle.net/2027/coo.31924096326164), "Opening, highest, lowest and closing
price of Minneapolis wheat market", printed pp. 51–62 (PDF pp. 58–69), same design as 1893/1894 (one future
with open/high/low/close, other futures and track grades at close; August–November add old/new-crop track grades
and a May future). The page images come from branch `raw/mpls-table-pages` (lossless extracts of the HathiTrust
PDFs); they are gitignored at `data/raw/hathi/coo_31924096326164/`. Layout: `layouts/make_mpls_1895.py`
(writes `mpls_1895.json` and `mpls_1896.json`), with hand-set `grid_x` per page except May (`scale` 1.16).

- Result: 3836 prices, 79 checks, all reviewed by eye against the page (0 unresolved). Every value carries `page`
  (printed) and `pdf_page`.
- Segmentation: the 1894 fixed-pitch settings plus two opt-in `glyph_params` (other layouts unchanged):
  `LINE_AT_CY` 1 places the text line from the row centre (+1 px) when fewer than two full-height pieces fix
  it, so range dashes are recognised in cells holding only a fraction after the dash; `FRAC_DESC` 2 treats a
  segment after a dash that reaches 2 px below the line and is at most `FRAC_MAX_W` wide as one fraction glyph
  ("-⅛") instead of cutting it as digits.
- Model: `models/mpls1895_glyphs.npz`, the 1894 model augmented with 1895 clusters (k=140) and outlier labels
  (`models/labels/mpls1895/`). The type is badly broken: a ½ whose 2 is an open hook reads as ⅛, the 3 of ⅜ breaks
  to a 1, 5 sometimes reads 6 or 2. So every cell read with ⅛ or ⅜ (687), every low-confidence cell (715) and every
  flagged cell, 1464 cells in all, was read against the page; 477 overrides in
  `coo_31924096326164_cell_overrides.csv` (mostly ½ and ⅜ read as ⅛, 19 date cells, Jan 1 holiday row of dots).
  `models/labels/mpls1895/review_wip.txt` is the raw review list (sheet number, value).
- Spot check: 150 random price cells (seed 1895) read by eye on the crop sheets: 150 agree
  (`data/interim/ocr/coo_31924096326164/spot_check_sample.csv`).
- Kept as printed (in `coo_31924096326164_checks_reviewed.csv`): descending ranges (Mar 22, Apr 2, Apr 9 58¾–½,
  Aug 17 63⅝–¼); about 15 opens or closes outside the printed high–low (e.g. Jul 26 September close 65⅞ under a
  low of 66⅞; Sep 30 high printed 55⅜ under an open of 57⅞); price jumps that are clear in print (May 25 July
  open 76¼, Jul 29 December close 69¾–⅞, Jul 30 September low 67–67⅛); spreads where both cells read as printed.

## Minneapolis 1896 (`coo_31924096326172`)

Fourteenth annual report (https://hdl.handle.net/2027/coo.31924096326172), same table, printed pp. 53–64
(PDF pp. 58–69); images from branch `raw/mpls-table-pages`, as for 1895. Layout from `make_mpls_1895.py` with
`grid_x` for every page.

- Result: 3829 prices, 57 checks, all reviewed by eye against the page (0 unresolved). Every value carries `page`
  (printed) and `pdf_page`.
- Segmentation: as 1895 but `LINE_AT_CY` 0 and `LINE_TALL` 4 (opt-in): pieces more than 4 px taller than
  `LINE_H` (bold fractions run into the next row) do not place the text line.
- Model: `models/mpls1896_glyphs.npz`, the 1895 model augmented with 1896 clusters (k=140) and 64 outlier labels
  (`models/labels/mpls1896/`). The type is bold and heavy: fractions touch the rows above and below, a dash
  touching the next digit reads "-6" or "-(", ⅜ and ½ read as ⅛, and from October (lighter, broken type) ⅜ and ⅝
  are often read as ⅛ or ⅞.
- Review: every cell read with ⅛ or ⅜ (709), every low-confidence cell (753) and every flagged cell, 1500 cells
  in all, was read against the page; 341 overrides in `coo_31924096326172_cell_overrides.csv` (including 10 date
  cells). `models/labels/mpls1896/review_list.csv` and `review_wip.txt` are the review list and raw readings.
  Aug 17 track New No. 2 Northern prints 49 with an unreadable broken fraction and is left out (dots).
- Spot check: 150 random price cells (seed 1896) read by eye on the crop sheets: 149 agree. The miss (Jan 2
  No. 2 Northern January close, a smeared 53¾ read as 63¾) is corrected by an override; the scored sample
  (`spot_check_sample.csv`) records it as drawn.
- Kept as printed (in `coo_31924096326172_checks_reviewed.csv`): June 22 low 53⅜–¼ (descending range); opens or
  closes outside the printed high–low (e.g. Oct 21 December open 75¾, high 73, low 75¾, close 73); price jumps
  that are clear in print (June 3/6 July high, Oct 19/20 and Nov 4/5/11 December); spreads where both cells read
  as printed. April prints day numbers 24, 25, 26, 27, 28, 29 with no 30 (Apr 26 was a Sunday): rows are kept
  under their printed day numbers and the row printed 26 is not placed (calendar check), so one late-April day may
  be off by one.

## Minneapolis 1891 (`coo_31924096326131`)

Ninth annual report, HathiTrust coo.31924096326131, read from the supplied PDF. Printed pp. 61–72 (PDF pp. 68–79),
sideways, one page per month. Same table as 1892: receipts, shipments, futures by grade (No. 1 Hard, No. 1 Northern,
No. 2 Northern, two to four contract months each), track No. 1 Hard / No. 1 Northern / No. 2 Northern, flax, and
weekly totals. Prices of a dollar or more (March–July) are printed "1 04" and read as 104 (the space is dropped).

- Output: 3,152 prices and 308 movement rows (receipts, shipments, weekly totals), each with printed page and PDF page.
- 66 checks fired after the final model; all reviewed against page images (`models/coo_31924096326131_checks_reviewed.csv`).
  231 cells read by hand (`models/coo_31924096326131_cell_overrides.csv`), including 25 found by reviewing all 392
  low-confidence cells and about 70 receipts/shipments figures whose zeros were read as "(" or "(1".
- Spot check of 150 random cells (seed 1892) after that review: 150 correct
  (`data/interim/ocr/coo_31924096326131/spot_check_sample.csv`).
- Fractions: the ¾ in this type often prints with a broken 3 that looks like a 1, and ½ with a broken 2 that looks
  like ⅛. The first model read many ¾ as ¼ and ½ as ⅛. Every glyph read as ¼, ⅛, ½, ⅜, ⅝, ¾ or ⅞ in day rows was
  put on a sheet and the suspect ones read in their cell; about 160 of them were relabelled before the final model.
  Expect perhaps one cell in 150 still wrong on a fraction.
- Source oddities kept as printed: weekly totals that do not equal the printed days (Feb 9–14 shipments, Mar 9–14
  receipts, Jul 20–25 and Jul 27–31 receipts, Oct 26–31 shipments); wide track ranges in August (e.g. 95–101);
  cells with a low and no high ("1 00 -"), kept as the low; Feb 23, Mar 27 (Good Friday) and Jul 3 have receipts
  and shipments but only leader dots for prices. Misprints corrected, with a note in the overrides: Mar 31 1 Nor.
  track "1 06½-1 01" (100½–101), Apr 30 Hard track "2 08½- 9½" (108½–109½), Oct 27 1 Nor. track "94½- 6½"
  (84½–86½), Nov 7 1 Nor. May "86⅞" (96⅞).
- Layout settings (`layouts/make_mpls_1891.py` writes `mpls_1891.json`): the vertical rules are too faint for
  `column_lines` and the columns are unevenly spaced, so each page has a hand list of column right edges,
  `grid_x` (measured on the upright page after `scale`; `page.hand_geometry`). An optional `grid_snap` moves each
  edge to the least-inked x within ±snap px; it is not used here because it snapped into the gap in "1 03".
  PDF page 71 (April) is a 300 dpi colour scan with its own `scale`. `glyph_params` are those of 1893. `dot_is_dash`
  reads a "." between two figures in a price cell as a range dash (short dashes in this type). `merge_model`
  names the model used to merge fraction halves in `extract_glyphs.py`, so glyph cuts (and label indices) stay the
  same when the classifying model `glyph_model` is rebuilt. Labels `1^` / `^2`, `^4`, `^8` are the two halves of a
  fraction cut apart; `cell_text` joins them as "1/2" and so on. `contract_month` ignores a trailing comma in a
  header ("June,"). Labels are in `models/labels/mpls1891/` (750 glyphs on top of the 1893 model).

## Minneapolis 1890 (`hvd_hb2uye`)

Eighth annual report (year ending Dec 31 1890), HathiTrust hvd.hb2uye, read from the supplied PDF. Printed pp. 57–68
(PDF pp. 62–73), sideways, one page per month. Same table as 1891 with one extra column, stocks, after shipments; it
is not read (`blank`). In August and September track No. 1 Hard is split into "Old" and "New" columns
(`track|Old No. 1 Hard`, `track|New No. 1 Hard`, which add an old/new crop note) and Hard and No. 2 Northern carry only
two futures months, so those pages have 15 columns instead of 18. Prices of a dollar or more print as "1 04".

- Output: 3,027 prices and 308 movement rows, each with printed page and PDF page.
- 98 checks fired after the final model; all reviewed against page images (`models/hvd_hb2uye_checks_reviewed.csv`).
  66 cells read by hand (`models/hvd_hb2uye_cell_overrides.csv`), including 14 found by reviewing all 232
  low-confidence cells, weekly totals misread, and Feb 1 receipts/shipments (misread, which made the row look like a
  header). A tighter lockstep-spread scan (0.45¢ instead of 1¢) found nothing further.
- Spot check of 150 random cells (seed 1890): 149 correct; the miss (Mar 12 No. 1 Northern May, 77⅜ read as 77⅞, a light
  3) is now overridden (`data/interim/ocr/hvd_hb2uye/spot_check_sample.csv`). Same fraction caveat as 1891: ¾ with a
  broken 3 reads as ¼, ⅜ as ⅛, and a light 3 can drop out. Expect perhaps one cell in 150 wrong on a fraction.
- Source oddities kept as printed: weekly totals that do not equal the printed days (Feb 14–20 shipments, days sum
  to 98,620 against a printed 98,820; Jun 26–32 shipments, 97,405 against 94,405); Feb 22, Apr 4 (Good Friday) and
  Jul 5 have receipts and shipments but only leader dots for prices; flax 146, 150, 147–148, 144, 150 on Sept 18–23
  and 120 on Nov 20. Misprints corrected, with a note in the overrides: Jun 9 No. 1 Hard track "90½-97"
  (90½–91), Jul 31 No. 1 Hard track first figure like "85½" (95½–97).
- Layout settings (`layouts/make_mpls_1890.py` writes `mpls_1890.json`): hand `grid_x` per page as in 1891. The
  rough edges were snapped to the gaps in the rule under the column headers and then checked on overlays; a few were
  moved by hand where the snap cut digits ($1 cells in September, the Old track column). `glyph_params`,
  `dot_is_dash` and `merge_model` (the 1893 model) are as in 1891. Labels are in `models/labels/mpls1890/` (240
  glyphs on top of the 1891 model, giving `models/mpls1890_glyphs.npz`). No pipeline code changed for this year.

## Minneapolis 1886 (`coo_31924096326107`)

Fourth annual report (year 1886), HathiTrust coo.31924096326107 (Cornell copy), read from the supplied PDF.
Printed pp. 50–61 (PDF pp. 57–68), sideways, one page per month, "closing prices". Columns: date, receipts,
shipments, wheat in store (weekly, on the total rows only; not read), then for each of No. 1 Hard, No. 1 Northern
and No. 2 Northern a cash price and three futures (the same three delivery months for all grades), then two sales
columns (not read). No track prices and no flax in this year.

- Output: 3,517 prices and 309 movement rows (receipts, shipments), each with printed page and PDF page.
- 140 checks fired; all reviewed against page images (`models/coo_31924096326107_checks_reviewed.csv`). 143 cells
  read by hand (`models/coo_31924096326107_cell_overrides.csv`): 90 receipts/shipments figures and weekly totals
  (until every weekly total either matched its days or was shown to be a source error) and 53 prices, including
  13 found by reviewing all 185 low-confidence price cells.
- Spot check of 150 random cells (seed 1886) after that review: 150 correct
  (`data/interim/ocr/coo_31924096326107/spot_check_sample.csv`).
- Type: a bold Clarendon-like face, unlike 1891–1893, so a new model. Six pages (PDF 57, 62–65, 67) are 300 dpi
  grey scans, scaled by 1.14 to match the 600 dpi bilevel ones; the bilevel pages thicken and break the type
  (December worst). Fractions come in two sorts: a small-figure ½ ¼ ¾ and a heavy-slash ½ / ¼ whose figure 2 can
  look like an 8. Checked on enlarged glyphs: the heavy-slash sort has a flat-based 2 (½), while ⅛ has a looped 8.
- Source oddities kept as printed (each with a note in the reviewed checks): weekly totals that do not equal the
  printed days (Jan 18–23 shipments 31,920 vs 31,926; Apr 5–10 shipments 51,700 vs 51,750; Jun 1–5 shipments
  68,750 vs 68,650; Jul 19–24 shipments 72,050 vs 82,050; Oct 25–30 shipments 164,450 vs 154,450; Dec 27–31
  receipts 926,000 vs 946,000, where Dec 28 "180,950" is broken type and may be 160,950); three prices that are
  probably misprints (May 1 cash No. 1 Northern 73¼, Jun 1 Aug. No. 1 Hard 71½, Aug 6 Nov. No. 1 Northern 87½;
  Mar 20 May/June No. 1 Northern 85½/83¾ look swapped). Feb 22, Apr 23 (Good Friday), May 31, Jun 19, Jul 3, Nov 2
  (election day) and Dec 31 have receipts and shipments but no prices. Dec 1 receipts are printed "62 150" without
  a comma, so the row was missed until a cell override supplied the comma.
- Layout settings (`layouts/make_mpls_1886.py` writes `mpls_1886.json`): hand `grid_x` per page as in 1891 (rules
  broken and dashed; fitted with one column template and checked on overlays). `glyph_params` add
  `SPLIT_RUN_PENALTY` for touching figure pairs and a new opt-in `COMMA_NOMERGE` (`glyphs.py`): a narrow piece
  hanging from the baseline is a comma and is never joined to a neighbouring figure by a gap rule. A new opt-in
  layout key `count_parens` (`build_daily_record.clean_int`): a "(" or ")" inside a receipts/shipments figure is
  half of a 0 split in two or a comma, and the reading that groups as a figure is kept (printed commas first,
  then most zeros); the weekly totals check the result. Both keys are off for every other layout.
- Model: `models/mpls1886_base_glyphs.npz` was built by clustering (k=150) and labelling the first extraction
  (before `COMMA_NOMERGE`; labels and fraction-cluster labels in `models/labels/mpls1886/`), with digit+comma
  composites and the mixed "0(" / "2(" clusters removed. `models/mpls1886_glyphs.npz` adds 284 hand labels on the
  current extraction (`models/labels/mpls1886b/glyph_labels.csv`, mostly half-zero pieces "8(", "6(", "9(" that the
  base model read as "0(") with `augment_model.py`. Glyph overrides (`models/coo_31924096326107_overrides.csv`)
  hold fraction pieces stuck to a figure ("81^", "^4").

## Minneapolis 1888 (`coo_31924096326115`)

Sixth annual report (year 1888), HathiTrust coo.31924096326115 (https://hdl.handle.net/2027/coo.31924096326115).
"Daily record of the Minneapolis wheat market", printed pp. 51–62 (PDF pp. 56–67), sideways, one page per month.
The page images come from branch `raw/mpls-table-pages` (`raw_pages/mpls/mpls_1888_pp*.pdf`, lossless extracts of
the HathiTrust PDFs), rendered to `data/raw/hathi/coo_31924096326115/` (gitignored). Columns: date, receipts,
shipments, wheat in store (not read), then for each of No. 1 Hard, No. 1 Northern and No. 2 Northern four futures
columns (the same delivery months for all grades; a column headed with dots that month is skipped), then track
No. 1 Hard. From September the prices pass $1 and are printed "1 07", "1 13½"; they are recorded in cents (107).

- Output: 3,126 prices and 310 movement rows, each with printed page and PDF page.
- 124 checks fired; all reviewed against the page images (`models/coo_31924096326115_checks_reviewed.csv`),
  0 unresolved. 716 cells read by hand (`models/coo_31924096326115_cell_overrides.csv`): 155 receipts/shipments
  figures and weekly-total rows (until every weekly total either matched its days or was shown to be a source
  error), the rest prices. The checks catch few price misreads in this volume, because the commonest error keeps
  the figure plausible (¼ read as ½ or ¾, ⅜/⅝/⅞ read as ½, "1 19" read as 110). So every table row of every month was
  compared by eye with the page on row strips that print the pipeline reading under each column (`low_confidence`
  holds 754 cells, too many to be a useful filter); January–May and the eighths elsewhere were read on enlarged
  strips or crops, June–December mostly at page scale.
- Spot check of 150 random cells (seed 1888) after that review: 149 correct, 1 wrong (May 7 July No. 1 Northern
  printed 82¾, read 82¼; `data/interim/ocr/coo_31924096326115/spot_check_sample.csv`). The miss was in a strip read
  at page scale; May 7–16 were then re-read enlarged and the cell corrected (the sample keeps the reading it scored).
  Expect a small residue of fraction-class errors in the rows read at page scale.
- Type: a worn, broken face (Jan, Feb, Apr, May, Jul–Dec are 600 dpi bilevel and break figures into pieces); March
  and June (PDF 58, 61) are 300 dpi grey scans of a cleaner face, scaled by 1.14. Neither the 1890/1891 nor the
  1886 model read it, so a new model.
- Source oddities kept as printed (notes in the reviewed checks and overrides): weekly totals that do not equal the
  printed days (Feb 6–11 shipments 226,812 vs 226,782; May 7–12 receipts 384,180 vs 364,180; May 14–19 receipts
  575,130 vs 504,130; May 21–26 shipments 165,870 vs 165,860; Jun 11–16 shipments 231,420 vs 232,420; Sep 24–29
  receipts 1,274,160 vs 1,253,160; Nov 26–30 receipts 1,140,000 vs 1,185,000; Dec 3–8 receipts 1,589,160 vs
  1,559,160; Dec 17–22 shipments 314,160 vs 315,160). Day numbers misprinted with the right weekday (Jan 14 printed
  "Saturday, 15", Jan 24 "25", May 28 "25", May 29 "28", Jul 24 "25"). May 8 track printed "84¼-84¼". September
  shipments print the hundreds figure raised (Sep 17 29,070 and Sep 21 29,640, confirmed by the week total). Jan 2,
  Feb 22, Mar 30 (Good Friday), May 30 and Nov 6 (election day) have receipts and shipments but no prices; Dec 1 is
  a one-day week (Saturday) whose total row repeats the day. Sep 14 Oct. No. 2 Northern "92½" has a damaged
  denominator (noted as uncertain).
- Layout settings (`layouts/make_mpls_1888.py` writes `mpls_1888.json`): hand `grid_x` per page, delivery months per
  page. New opt-in layout key `cell_pad` ([left, right] padding of the cell window, default [4, 3]): here [4, 0],
  because receipts run up to the rule and the default right pad dropped the last 0. New opt-in `glyph_params`
  (`glyphs.py`, all off for every other layout): `INT_PITCH` (already used) with `INT_SPLIT_GAP` — split a number at
  an ink gap of at least this width, and treat a full-height piece no wider than the pitch before such a gap as one
  figure (the "1" of "1 30"); `INT_RUNS` — columns holding whole numbers (receipts, shipments), split at commas and
  cut each run into round(width / `INT_PITCH`) right-anchored slots, with the cuts moved to the least ink nearby.
  `extract_glyphs.py` sets `glyphs.CELL_COLUMN` so `INT_RUNS` applies by column. A comma is now recognised when it
  is narrow, low and overlaps no other piece (`_is_comma`), which only `INT_RUNS` uses.
- Model: `models/mpls1888_glyphs.npz` is the 1886 base plus cluster labels (k=150) on an earlier extraction
  (`models/labels/mpls1888/`); the final cuts changed after labelling (comma rule, whole-line pieces for `INT_RUNS`),
  so the cluster indices refer to that earlier glyph file, as for 1894. No glyph overrides; the residue is fixed by
  cell overrides.

## Minneapolis 1889 (`coo_31924096326123`)

Seventh annual report (year 1889), HathiTrust coo.31924096326123 (https://hdl.handle.net/2027/coo.31924096326123).
"Daily record of the Minneapolis wheat market", printed pp. 55–66 (PDF pp. 60–71), sideways, one page per month.
Page images from branch `raw/mpls-table-pages`, rendered to `data/raw/hathi/coo_31924096326123/` (gitignored).
Columns as 1888: date, receipts, shipments, wheat in store (not read), four futures columns each for No. 1 Hard,
No. 1 Northern and No. 2 Northern, then track No. 1 Hard. `layouts/make_mpls_1889.py` writes `mpls_1889.json` with
hand `grid_x` and per-page, per-grade delivery months (some months head a grade's columns differently, and August
has a "Cash." column). Prices from $1 up are printed "1 03½" and recorded in cents (103.5).

- Output: 3,056 prices and 307 movement rows, each with printed page and PDF page.
- 73 checks fired; all reviewed against the page images (`models/coo_31924096326123_checks_reviewed.csv`),
  0 unresolved. 412 cells read by hand (`models/coo_31924096326123_cell_overrides.csv`): 9 receipts/shipments
  figures (until every weekly total matched its days or was shown to be a source error), the rest prices. As in
  1888 the commonest misread keeps the figure plausible (⅛ read as ½ or ¼, ½ as ¼, ⅜ as ¾), so the checks catch few
  of them: every table row of every month was compared by eye with the page on row strips that print the pipeline
  reading under each column at 1.3–2× zoom, with doubtful fractions cropped at 3×. Every override was then
  re-checked on an enlarged grid of override cells against its value; six were wrong (five keyed to a dotted cell
  next to the one meant, one a misread) and were fixed. The 59 spread checks all turned out to be printed as read.
- Spot check of 150 random cells (seed 1889) after that review, every cell read by eye (ranges re-read on 3×
  crops where the sheet's caption covered the high): 150 correct, 0 wrong
  (`data/interim/ocr/coo_31924096326123/spot_check_sample.csv`). That bounds the residual error at roughly 2% with
  95% confidence; it is likely well under that, since every row was compared by eye.
- Type: a lighter face than 1888, closest to 1890/1891. Tried as-is, the 1890 model gave the fewest checks (244,
  against 253 for 1891, 279 for 1888, 332 for 1893, 507 for 1886), so the model is the 1890 one extended with
  `augment_model.py`: 223 of the 1890 model's outliers on this volume labelled by eye, plus the fraction glyph of
  every price override (427 more), which taught it the broken ½ and the eighths
  (`models/labels/mpls1889/glyph_labels.csv`; rebuild with `augment_model.py <glyphs.npz> <dir>
  models/mpls1890_glyphs.npz models/mpls1889_glyphs.npz`). Segmentation uses only existing opt-in `glyph_params`
  keys (`FRAC_MAX_W`, `FRAC_GAP`, `SPLIT_W`, `DASH_NOMERGE`, `ARC_MAX_W`, `ARC_GAP`, `THIN_RULE_H`, `MIN_GLYPH_W`,
  `MAX_GLYPH_W`); no pipeline code changed for this volume.
- Source oddities kept as printed (notes in the reviewed checks and overrides): weekly totals that do not equal the
  printed days (Jan 28–31 receipts 208,052 vs 209,052; Feb 25–28 receipts 384,820 vs 386,820; Mar 1–2 receipts
  256,720 vs 256,750; Mar 11–16 receipts 451,400 vs 458,140, with 40,280 printed on both the 12th and 13th; Mar 18–23
  receipts 458,095 vs 457,895; May 1–4 shipments 150,470 vs 151,470; Jun 17–22 receipts 506,765 vs 506,760; Jul 1–6
  shipments 261,405 vs 311,405; Aug 26–31 receipts 655,485 vs 655,845). Feb 22 (Washington's Birthday), Apr 19
  (Good Friday) and Apr 30 (centennial of Washington's inauguration) have receipts and shipments but no prices.
  The first day of a week starts with the month name ("April 8", "November 4"), which the date reader misses.
  Some cells hold no price: leader dots (Feb 28 July No. 2 Northern, Jun 12 Sept. No. 1 Northern), a column heading
  printed in a cell (Jun 24 "Aug.": from that day the No. 1 Northern column headed Dec. carries August, set with
  the layout's existing `columns_from` key; and "New" in the track column on the week-total line after Aug 17, where
  track quotes switch to new-crop wheat; Aug 17 track 92 carries a dagger mark).

## Minneapolis 1899 (`coo_31924096326206`) and 1900 (`coo_31924096326214`)

Seventeenth and eighteenth annual reports, HathiTrust coo.31924096326206 and coo.31924096326214 (Cornell copies,
source_url `https://hdl.handle.net/2027/coo.31924096326206` / `...326214`). Tables "giving the opening, highest,
lowest and closing price of Minneapolis wheat market", one sideways page per month: 1899 printed pp. 52–63 (PDF
pp. 57–68), 1900 printed pp. 58–69 (PDF pp. 65–76). The page images are the lossless extracts from Ben's
HathiTrust PDFs on branch `raw/mpls-table-pages` (`data/raw/hathi/<src>/<src>_<pdf page:04d>.png`, gitignored
here). Every value carries `page` (printed) and `pdf_page`. Same design as 1893/1894: No. 1 Hard and No. 1
Northern current month, open/high/low/close of the active contract, one or two further No. 1 Northern contracts,
No. 2 Northern current month and three track grades (OHLC price types as in 1893). Both years share one layout
script (`layouts/make_mpls_1899_1900.py` writes `mpls_1899.json` and `mpls_1900.json`) and one model.

- Results:
  - 1899: 3,867 prices, 96 checks fired, all reviewed against the full-resolution page
    (`models/coo_31924096326206_checks_reviewed.csv`, 108 rows), 0 unresolved; 298 cell overrides, 103 glyph
    overrides.
  - 1900: 3,896 prices, 99 checks fired, all reviewed (`models/coo_31924096326214_checks_reviewed.csv`, 125 rows),
    0 unresolved; 308 cell overrides, 270 glyph overrides.
- Review: every glyph read as ⅛, ⅜, ⅝ or ⅞, every low-confidence cell (`spot_check.py low`) and every flagged
  cell was checked by eye on full-resolution crops (scale 1). The model's typical errors are ⅜/⅛/⅞ confusions
  (broken numerators) and a broken 0 or 6 read as another digit; corrections are in the cell overrides.
- Spot checks (150 random price cells each, `read_by_eye` filled by hand from the page crops):
  - 1899 seed 1899: 149/150 (`data/interim/ocr/coo_31924096326206/spot_check_sample_first.csv`; the miss,
    1899-01 row 6 col 8, was 66⅞ for 66⅜). A second sample, seed 31899: 147/150
    (`spot_check_sample.csv`; misses 1899-10 29/4, 1899-01 7/2, 1899-11 26/5). All four misreads are corrected.
  - 1900 seed 1900: 149/150 (`data/interim/ocr/coo_31924096326214/spot_check_sample.csv`; the miss, 1900-04
    row 23 col 7, was 65⅛–¾ for 65⅛–¼, corrected). In that sample three cells (1900-10 7/7, 1900-09 17/2,
    1900-10 9/3) have faint or broken numerators and were read as ⅞ with the neighbouring values as support.
- Segmentation: the type is condensed and broken as in 1894, so fixed-pitch segmentation (`INT_PITCH` 15.5) with
  `cell_clip` [13, 17] (new, opt-in, `extract_glyphs.py`: blanks the cell window more than 13 px above or 17 px
  below the text line, because fractions touch those in the rows above and below). New opt-in `glyph_params` in
  `glyphs.py`: `SPLIT_LEFT_RUN` (cut a wide glyph whose left edge holds a tall unbroken run: a digit touching a
  fraction), `SLIVER_W` (a thin full-height piece joins the piece after it: the broken-off left edge of a 6 or 0)
  and `NUM_DEN_MERGE` (a numerator piece joins the denominator after it). Other layouts set none of these.
- Models: `models/mpls1899_merge.npz`, `mpls1899_split.npz` and `mpls1899_1900_glyphs.npz`, built from cluster
  labels with fractions clustered whole (new `label_glyphs.py fracwhole`, since bold and light fractions are mixed
  and numerator/denominator crops cluster badly). Labels are in `models/labels/mpls1899_1900/`; they index the
  combined extraction the model was built from (not committed), and the committed model is the one used.
- New opt-in layout keys (`build_daily_record.py`): `falling_range_kinds: ["track"]` swaps a track range printed
  high first (note "range printed high first"); a column suffix `|unclear=<note>` leaves the contract month blank
  and labels the column "(second column)". It is used for 1899-07, where the column after the September block is
  headed "July." a second time; its contract is not named (it trades about 1–2c over July).
- Kept as printed (noted in the reviewed checks):
  - 1899: track quotes in late August and September printed as falling ranges (high first); misprints 97⅛ for
    67⅛ (March, Aug 29), December close 63⅝–¾ (Oct 9), December open 61¼–⅜ (Nov 5); several opens or closes
    outside the printed high–low.
  - 1900: January No. 2 Northern 72¼ on Jan 11 (misprint for 62¼); May open 61⅛–¼ on Feb 1; track No. 2
    Northern 53¼ on Apr 21 (misprint for 63¼). The June 1900 advance gives wide ranges. Abbreviated highs such
    as "72½– 4½" and "67¼–9¼" are entered in full. Broken numerators read from context: 1900-09 rows 16/19 col 11,
    20/21 col 9, 22 col 8, and low-confidence cells 196, 291, 312. 1900-10 uses hand `grid_x`.

## Milwaukee 1886, 1891, 1895, 1897

Read by eye rather than with the glyph model (new typeface, stacked-fraction ranges, about 1,600 cells), with
row-traced transcriptions, automatic calendar/range/jump/Chicago checks and a blind 120-cell spot check (119 of 120
agree). Method, coverage, contract grade and the Buffalo-differential freight are in `docs/milwaukee.md`.

## Adding a volume

1. Fetch the pages and write a layout file (copy `layouts/mpls_1892.json`). For a PDF, record the PDF page with
   `scan_page_field`; a page scanned at another resolution can set its own `scale`.
2. Run `extract_glyphs.py`. If the typeface differs, run `label_glyphs.py` to build a model. If it is the same
   typeface but the checks show many misreads, label the old model's outliers and extend it with `augment_model.py`.
3. Run `build_daily_record.py`, review every check, add overrides, repeat until 0 unresolved.
4. Run `spot_check.py` and read the sample by eye. Record the result here.

Where the classifier cannot be made to work (the Duluth reports' bold, touching type), read the table by eye
instead: `scripts/hand/` builds the same daily_prices output and checks from a hand-read file, and
`spot_check_hand.py` draws the sample. See `docs/duluth.md`.
