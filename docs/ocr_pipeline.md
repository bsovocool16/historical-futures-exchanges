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

## Adding a volume

1. Fetch the pages and write a layout file (copy `layouts/mpls_1892.json`).
2. Run `extract_glyphs.py`. If the typeface differs, run `label_glyphs.py` to build a model.
3. Run `build_daily_record.py`, review every check, add overrides, repeat until 0 unresolved.
4. Run `spot_check.py` and read the sample by eye. Record the result here.
