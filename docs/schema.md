# Schema for processed tables

Draft. Will change once more report layouts have been parsed.

## `daily_prices` (long format, one row per price)

| Column | Type | Description |
| --- | --- | --- |
| `date` | date | Trading day (YYYY-MM-DD) |
| `exchange` | text | Short exchange code, e.g. `MPLS`, `MILW`, `DLTH`, `CBOT` |
| `commodity` | text | e.g. `wheat`, `corn`, `oats`, `flax` |
| `grade` | text | Grade as printed, e.g. `No. 1 Northern`, `No. 1 Hard` |
| `market` | text | `future` or `cash` (cash includes "track" and "on track" quotes) |
| `contract_month` | text | Delivery month for futures as `YYYY-MM`; empty for cash |
| `contract_label` | text | Column heading as printed, e.g. `No. 1 Northern May`, `Track No. 1 Hard` |
| `price_type` | text | `close`, `open`, `high`, `low`; `quote` when the report gives one price without saying which; `range_low` / `range_high` when a range is printed in a column that does not say which price it is; `<type>_low` / `<type>_high` (e.g. `close_low`, `high_high`) when a range is printed in an open/high/low/close column |
| `price` | decimal | Cents per bushel, fractions converted to decimals |
| `source_id` | text | Volume identifier from `sources/inventory.csv` |
| `page` | integer | Printed page number in the source volume |
| `pdf_page` | integer | Only for volumes read from a supplied PDF: page number within that PDF (the layout's `scan_page_field`) |
| `ocr_confidence` | decimal | 0-1, from the parsing step |
| `note` | text | Anything unusual (old-crop or new-crop contract or wheat, holiday, printed as read, read by hand from page image) |

## `daily_movements`

| Column | Type | Description |
| --- | --- | --- |
| `date` | date | Day |
| `exchange` | text | Exchange code |
| `commodity` | text | Commodity |
| `received_bu` | integer | Bushels received |
| `shipped_bu` | integer | Bushels shipped |
| `source_id` | text | Volume identifier |
| `page` | integer | Printed page number |
