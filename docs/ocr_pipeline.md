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

## Adding a volume

1. Fetch the pages and write a layout file (copy `layouts/mpls_1892.json`).
2. Run `extract_glyphs.py`. If the typeface differs, run `label_glyphs.py` to build a model.
3. Run `build_daily_record.py`, review every check, add overrides, repeat until 0 unresolved.
4. Run `spot_check.py` and read the sample by eye. Record the result here.
