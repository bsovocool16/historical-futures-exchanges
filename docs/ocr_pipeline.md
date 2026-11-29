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

## Minneapolis 1893 (`coo_31924096326149`)

Eleventh annual report, HathiTrust coo.31924096326149, read from the supplied PDF. "Table giving the opening,
highest, lowest and closing price of Minneapolis wheat market", printed pp. 60–71 (PDF pp. 67–78), sideways,
one page per month. No receipts or shipments. Columns: No. 1 Hard current month close, No. 1 Northern current
month close, an open/high/low/close block for the active No. 1 Northern contract, one or two more No. 1 Northern
contract closes, No. 2 Northern current month close, and track closes for No. 1 Hard, No. 1 Northern and
No. 2 Northern (August adds "New 1 Nor.", printed as dots only). From November 16 the OHLC block switches from
the December to the May option (`columns_from` in the layout).

- Output: 3,613 prices (open, high, low, close, ranges as `<type>_low/_high`), each with printed page and PDF page.
- 77 checks fired after the final model; all reviewed against page images. About 120 cells read by hand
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

## Minneapolis 1894 (`coo_31924096326156`): not finished

Twelfth annual report, printed pp. 55–66 (PDF pp. 62–73), same table design as 1893; August–October add old-crop
contracts ("Old Aug.", "Old Close") and old/new-crop track grades (`Old ...` grades get the note "old-crop wheat").
The type is condensed and lightly printed: digits touch each other or break into pieces that join the next digit
(a 6 joined to the left half of a 3). `SPLIT_FLAT_W` cuts touching pairs that do not hang below the line, and three
labelling rounds are in `models/labels/mpls1894/`, but about 270 cells are still unreadable, so no output is
committed for this year.

## Minneapolis 1891 (`coo_31924096326131`): not finished

Ninth annual report, printed pp. 61–72 (PDF pp. 68–79). Same table as 1892 (receipts, shipments, futures by
grade, track, flax, weekly totals); `layouts/make_mpls_1891.py` has every month's columns copied from the page
headers. Not read yet: the vertical rules are too faint for `column_lines`, and the columns are not evenly spaced,
so the grid needs hand column positions per page. Prices of a dollar or more (April–July) are printed "1 04".
PDF page 71 (April) is a 300 dpi colour scan and gets its own `scale` in the layout.

## Adding a volume

1. Fetch the pages and write a layout file (copy `layouts/mpls_1892.json`). For a PDF, record the PDF page with
   `scan_page_field`; a page scanned at another resolution can set its own `scale`.
2. Run `extract_glyphs.py`. If the typeface differs, run `label_glyphs.py` to build a model.
3. Run `build_daily_record.py`, review every check, add overrides, repeat until 0 unresolved.
4. Run `spot_check.py` and read the sample by eye. Record the result here.
