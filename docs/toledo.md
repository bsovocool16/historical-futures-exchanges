# Toledo: daily cash No. 2 Red Winter wheat from newspapers, and freight

Exchange code `TOL`. Grade: **cash No. 2 Red Winter**, the same grade as the Cincinnati, St. Louis and Chicago
winter-wheat series on the terrain map's "winter" layer. This was Toledo's main contract grade.

## Why newspapers

No annual report of the Toledo Produce Exchange for 1886–1900 is online. Several sources were checked in November 2026:

- The full HathiTrust hathifile lists Toledo Produce Exchange reports only for 1861, 1868 and 1870. The Toledo
  "annual report" hits for the 1880s–1890s are the Water Works and the Park Board.
- Internet Archive and a web search turned up nothing.
- The Chicago Board of Trade and New York Produce Exchange reports do not reprint Toledo prices.

Toledo prices did go out every day by wire. Many papers printed a short telegram of the form

> TOLEDO, July 10.—Wheat closed firm; cash, 79@81½c; July, 81¼c; August, 82c; September, 83¼c; …

Two papers on Chronicling America (Library of Congress) carry it:

| Paper | LCCN | Use |
|---|---|---|
| *Indianapolis Journal* | sn82015679 | Main source. Prints the telegram almost every day, with clean type. |
| *New-York Tribune* | sn83030214 | Second source. Prints Toledo on about one day in four. |

## Method

1. **Find the pages.** For each issue, the page's OCR (ALTO XML from `tile.loc.gov`) was searched for a line that
   starts with a fuzzy match to `TOLEDO` and a date, with "wheat" or "cash" in the next two lines.
2. **Crop the telegram.** The first four lines of the paragraph were cut from the page image using the IIIF image
   service.
3. **Read by eye.** The cash price was read from the crop, not from the OCR. Each reading is a row in
   `data/interim/toledo/readings.csv`, with the page id and the IIIF crop URL, so any value can be checked against
   the image.
4. **Build the output.** `scripts/transcribe/toledo_newspapers.py` writes
   `data/processed/daily_prices_toledo_newspapers.csv` in the standard schema (`docs/schema.md`).
   - Each row has `market = cash` and `grade = No. 2 red winter`.
   - `contract_label` gives the label as printed, such as "cash", "cash and May" or "cash or January".
   - A single price is `price_type = quote`. A printed range such as "89@90c" becomes `range_low`/`range_high`.

Rules:

- **Trade date.** The trade date is the telegram's dateline; the paper printed it the next morning. Monday papers
  reprint Saturday's telegram, and those reprints are collapsed into one day.
- **Misprints.** When a dateline is repeated in the next issue with different prices, it is a misprinted dateline.
  The row carries the corrected date and a note.
- **One source per day.** The Indianapolis Journal is used where it has a reading. Otherwise the New-York Tribune is
  used, and the note says which paper.
- **Grade.** The telegram usually says just "cash", which in Toledo meant No. 2 Red. Some days print "No. 2 cash";
  red wheat other than No. 2 is quoted separately, as in "No. 3 red", and was not read.
- **Ranges.** A cash range such as "89@90c" is probably the day's range, or bid@asked. Its low end often equals the
  nearby future. Use the midpoint, as `scripts/terrain/build_par.py` does.

## Coverage (this version)

| Year | Days | Source |
|---|---|---|
| 1886 | 293 | Indianapolis Journal (327 of 346 issues have the telegram), with the NY Tribune filling gaps |
| 1887 | 46 | NY Tribune only. The Indianapolis Journal is not read yet. |
| 1888 | 35 | NY Tribune only. The Indianapolis Journal is not read yet. |
| 1889–1900 | 0 | Not read yet. The Indianapolis Journal is on Chronicling America for these years. |

There are 374 days and 525 rows. The Indianapolis Journal for 1887–1900 is being extracted next. It goes slowly
because Chronicling America rate-limits automated access.

## Checks

- **Two papers.** On 29 days in 1886, both papers printed the telegram. The cash price agrees exactly on 27.
  - 6 Oct 1886: IJ 76 bid, NYT 76¼.
  - 9 Oct 1886: IJ 75⅝, NYT 76⅝. This is probably an NYT misprint, as it is out of line with the days on either side.
- **Large moves.** There are 17 day-to-day moves of more than 3 cents. The two on consecutive 1886 trading days were
  checked against the image and are as printed:
  - 4 Jan 1886: 93¾ to 90, printed "Wheat lower".
  - 10–12 Jul 1886: 79@81½ to 83¼@83½, at the change from old to new crop.
  - The rest span gaps between NY Tribune days in 1887–88. They include the May 1887 squeeze (cash 90 bid on
    25 May 1887) and Hutchinson's September 1888 corner (cash 98@101½ up to 114@117½ in September–October 1888).

## Freight: `data/processed/freight_rates_toledo_chicago.csv`

Toledo did not ship its wheat to Chicago. Both cities shipped east, and under the trunk-line **percentage system** the
all-rail rate from Toledo to New York was a fixed share of the Chicago–New York rate.

- **Toledo's share was 78 per cent.** Source: W. Z. Ripley, *Railroads: Rates and Regulation* (1912), p. 373, IA
  `railroadsratesre1912ripl`, leaf n400. The share was 78 in 1876, 81.5 in 1879, 75.5 in 1880 and 78 "at present
  (1900)".
- **Toledo's freight advantage was 22 per cent of the Chicago–New York rate.** With the law of one price, Toledo =
  Chicago + 0.22 × rate, so `freight_sign = +1`. This is the same construction as Cincinnati, at 87 per cent.
- **The Chicago–New York all-rail grain rate** comes from ICC, *Railways in the United States in 1902*, Table XLIV,
  p. 79 (IA `cu31924092554231`, leaf n84). It is transcribed with its wheat-specific footnotes in
  `data/interim/freight/chicago_newyork_allrail_wheat_icc1902.csv`, which has 40 rate changes from 1885 to 1901.
  - Built by `scripts/freight/build_toledo_freight.py`.
  - The differential runs from 3.3 to 5.5 c/100 lb, which is 2.0–3.3 c/bu.

Caveats:

- **These are published tariffs.** Actual rates were often cut, especially in rate wars.
- **The 78 per cent is assumed for all of 1886–1900.** Ripley does not say when the share went from 75.5 back to 78.
- **Lake shipment is not modelled.** Toledo shipped a lot of grain to Buffalo by lake in summer.
  `data/interim/freight/chicago_buffalo_lake_wheat_weekly.csv` could be used for a lake version.

`band: false` is set for TOL in `scripts/terrain/hubs.json`, because this is a differential on the New York rate, not
the cost of shipping between Toledo and Chicago.
