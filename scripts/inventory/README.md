# Inventory scripts

Build `sources/inventory.csv` (one row per exchange and report year, best available copy)
and `docs/inventory_matrix.md` (coverage grid) from two catalog sources. Nothing here
fetches HathiTrust page views or Internet Archive item files.

```sh
# 1. HathiTrust volumes, from the monthly hathifile bulk dump (~1.2 GB gz, streamed)
curl -s https://www.hathitrust.org/files/hathifiles/hathi_full_20261101.txt.gz \
  | python3 scripts/inventory/hathi_inventory.py - > data/interim/hathi_volumes.csv

# 2. Internet Archive items, from the public scrape API
python3 scripts/inventory/ia_inventory.py > data/interim/ia_volumes.csv

# 3. Merge into the inventory and coverage grid
python3 scripts/inventory/build_inventory.py data/interim/hathi_volumes.csv data/interim/ia_volumes.csv
```

`exchanges.py` holds the exchange codes and the regexes that pick each exchange's
annual-report series out of catalog titles and authors.

Known limits:
- Years come from each volume's enumeration string. Volumes with only a volume number
  (e.g. `v.1`, `v.40-44`) are counted as "undated" and left out of the grid.
- A two-year span on one numbered volume (e.g. `v.37 1884-1885`) is treated as one
  commercial-year report: Cincinnati by end year (year ended Aug 31), others by start year.
- `has_daily_futures` and `has_freight` hold the screening result until someone opens the volume and fills `checked`.

## Content screen

```sh
# 4. Screen each full-view volume for daily market tables, futures price tables and freight rates
python3 scripts/inventory/content_signals.py > data/interim/content_signals.csv
# then re-run step 3 to write the results into sources/inventory.csv
```

Page text comes from HTRC Extracted Features 2.0 (HathiTrust, per-page token counts) and
archive.org/stream OCR text (Internet Archive). Files are cached under `data/raw/ef/` (not
committed). The screen keys on page headings ("daily record of the ... market", "range of
prices", "future delivery", "freight rates"), because many daily tables are printed
sideways and their cell OCR is unreadable. Results are `likely` / `possible` / `not found`,
or `unknown` when no page text was available. Only rows with a `checked` date are confirmed.
