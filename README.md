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

## Provenance

Every processed value carries the source volume identifier and page number, so any number can be checked against the scan.

## Status

Setup. First step is the inventory of which report years exist for each exchange.

## License

Data in `data/` and `sources/`: [CC BY 4.0](data/LICENSE.md). Code: [MIT](LICENSE).
