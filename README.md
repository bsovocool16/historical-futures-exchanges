# Historical futures exchanges

An open dataset of daily futures and cash grain prices from US commodity exchanges other than Chicago, roughly 1870-1930, built from the exchanges' own printed annual reports.

The goal is to make the data itself a public resource. Chicago is well studied; Minneapolis, Milwaukee, Duluth, Toledo, Kansas City, St. Louis and others are not, even though their annual reports print daily futures closes by delivery month, cash prices by grade, receipts, shipments and freight movements.

## Research questions this should support

- **Survival:** why a few regional boards survived as specialists while most faded as Chicago took over.
- **Integration:** price gaps between each exchange and Chicago net of rail and lake freight, and how fast arbitrage closed them. The 1905 Supreme Court ruling on who owned exchange price quotations (Board of Trade v. Christie Grain & Stock Co.) is a natural break.
- **Corners and regulation:** whether regional prices split from Chicago during corners, and how the 1890s anti-option bills and the 1921-22 federal futures acts affected regional boards.

## Layout

| Path | Contents |
| --- | --- |
| `sources/inventory.csv` | Every known annual report volume: exchange, year, where it is held, access, and what tables it contains |
| `data/raw/` | Downloaded page images and PDFs (not committed; see `.gitignore`) |
| `data/interim/` | OCR and parsing output, one file per source volume |
| `data/processed/` | Cleaned, validated tables ready for analysis |
| `scripts/` | Download, OCR, parsing and validation code |
| `docs/schema.md` | Column definitions for the processed tables |
| `docs/ocr_pipeline.md` | How page images become tables, and accuracy per volume |

## Provenance

Every processed value carries the source volume identifier and page number, so any number can be checked against the scan.

## Status

**Interactive map:** [wheat price terrain, 1886–1900](https://claude.ai/artifact/85sEVHFmyPQ4iZNBGyLssy). Each market's price against Chicago less freight is drawn as ground height, with notes on the major corners and panics. Source: `docs/terrain/`.

Extracted so far (about 110,000 daily price rows in `data/processed/`):

| Exchange | Years | What |
| --- | --- | --- |
| Chicago (CBOT) | 1886–1900 | Daily futures and cash; weekly cash by grade (No. 2 Red, Northern) |
| Minneapolis | 1886–1900 | Daily futures and cash, No. 1 Northern |
| Duluth | 1892–1895 | Daily futures and cash |
| Milwaukee | 1886–1897 (4 years) | Daily futures |
| St. Louis | 1886–1900 | Cash No. 2 Red (weekly to 1890, then daily); futures 1895–1900 |
| Toledo | 1886–1900 | Daily cash No. 2 Red, from newspapers |
| Cincinnati | 1885–1900 | Weekly cash No. 2 Red |

Freight rates between each market and Chicago are in `data/processed/freight_rates_*.csv`. Grading rules by exchange are in `docs/grading_rules.md`, and first findings are in `docs/terrain/findings.md`.

## License

CC BY 4.0 for the data, MIT for the code.
Data in `data/` and `sources/`: [CC BY 4.0](data/LICENSE.md). Code: [MIT](LICENSE).
