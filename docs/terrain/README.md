# Price-dislocation terrain map

`index.html` draws each hub's wheat futures price against the law-of-one-price level implied by Chicago
as relief on a 3D map of the upper Midwest: Chicago for the same delivery month, less (or plus) freight, is sea
level; a hub that traded above it is a hill, below it a basin. Scrub or play through every trading day.

Rebuild after new daily tables or freight rates land in `data/processed/`:

    python3 scripts/terrain/build_terrain.py      # writes data/processed/terrain_deviation.csv + docs/terrain/terrain_data.json
    cd docs/terrain && python3 -m http.server     # then open http://localhost:8000

Adding a hub (Duluth, Milwaukee, St. Louis, ...): give it an exchange code in the daily_prices tables, add
`futures_grade`, `freight_sign` and a `freight` block to its entry in `scripts/terrain/hubs.json`, put its freight
CSV in `data/processed/` (same columns as `freight_rates_stpaul_chicago.csv`), and re-run the build. Hubs without
data show on the map as "no data yet".

Elevation = hub price − (Chicago + freight_sign × freight), ¢/bu. Between hubs the surface is a Gaussian
interpolation through the hub values with Chicago pinned at zero; only the hub points are data. Caveats (grade
differences, published vs actual freight, the 1886 rate switch) are on the page.

State outlines: `scripts/terrain/basemap_midwest.json`, cut from us-atlas 3.0.1 (ISC; US Census Bureau) by
`scripts/terrain/make_basemap.py`.

## Masking source misprints

A hub entry in `hubs.json` can carry `"mask": [{"date", "contract_month", "why"}]`. Those hub quotes are dropped
before the deviation is computed. Minneapolis masks the two misprints listed in `docs/comparison.md`
(1890-11-21 May, 1899-08-28 September).
