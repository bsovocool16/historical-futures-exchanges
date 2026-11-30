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
   starts with a fuzzy match to `TOLEDO` and a date, with "wheat" or "cash" in the next two lines. From 1889 on, the
   candidate pages come from a loc.gov search for "toledo wheat" in the Indianapolis Journal, month by month. The
   telegram is then located with the page's OCR text and word coordinates (the `tile.loc.gov` word-coordinates
   service).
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
| 1886 | 294 | Indianapolis Journal, with the NY Tribune filling gaps |
| 1887 | 207 | Indianapolis Journal, with the NY Tribune filling gaps |
| 1888 | 255 | Indianapolis Journal, with the NY Tribune filling gaps |
| 1889 | 258 | Indianapolis Journal |
| 1890 | 271 | Indianapolis Journal |
| 1891 | 257 | Indianapolis Journal |
| 1892 | 242 | Indianapolis Journal |
| 1893 | 227 | Indianapolis Journal |
| 1894 | 266 | Indianapolis Journal |
| 1895 | 246 | Indianapolis Journal |
| 1896 | 224 | Indianapolis Journal |
| 1897 | 254 | Indianapolis Journal |
| 1898 | 269 | Indianapolis Journal |
| 1899 | 251 | Indianapolis Journal |
| 1900 | 250 | Indianapolis Journal |

There are 3,771 days and 4,175 rows, covering every year 1886–1900. From late October 1891 the telegram usually says "No. 2, cash" explicitly; before that it says only "cash". Some days are missing: the telegram has no cash quote (about 1 day in 12 in 1887, when
only futures were quoted), the page search missed the issue, or the crop cut off the price line.
1889–1900 is next. It goes slowly because Chronicling America rate-limits automated access.

Special cases:

- **Spring 1887: "regular" and "Lake Shore".** Cash was sometimes quoted by elevator, as "No. 2 regular" (Wabash) and
  "Lake Shore", with Lake Shore ½–1½c higher. The regular price is used, and the other is in the note.
- **July 1888: old and new crop.** Old and new wheat were quoted separately; old was 3–4c higher. Old is used where both
  are printed. On days with one unlabelled price that matches July, it is probably new crop, and the note says so.
- **Wide ranges in 1889.** From January to July 1889, cash is often a wide range (up to 5c, e.g. 90@95). On days with
  a single price, it is usually near the top of the range, so the midpoint moves by 3–4c when the quote switches
  between a range and a single price. In July 1889 the range clearly spans new and old crop, as in 1888, and the old
  crop price is used where the two are labelled.
- **The 1898 Leiter corner.** Cash No. 2 red at Toledo went from 98½c in early April 1898 to $1.57 on 10 May 1898,
  then fell back to 92c by 13 June. These prices are as printed; the telegram gives them in dollars.
- **"Spot" in 1900.** From 25 May 1900 the telegram often says "spot" instead of "No. 2, cash". This is read as the
  same No. 2 red cash price, and the label is kept in `contract_label`.
- **"No. 2 soft".** Quotes for No. 2 soft were read only where no regular cash price was printed (5 Sep 1888), and the
  note says so. On 22–23 Oct 1891 the telegram's only cash quote is labelled "No. 2 soft" (in line with the days
  either side); those two days are kept with that note, as is 30 Dec 1892 ("No. 2 soft red").

## Checks

- **Two papers.** On 29 days in 1886, both papers printed the telegram. The cash price agrees exactly on 27.
  In 1887–88, both papers printed it on 72 days, and the price agrees exactly on 60. Most of the 12 differences are
  ⅛–1c, a fraction or one end of a range. On 8 Mar 1887 and 28 Oct 1887, the NY Tribune reading equals the IJ's May or
  December future, so it is probably a misread or misprint in the Tribune. The IJ is preferred.
  - 6 Oct 1886: IJ 76 bid, NYT 76¼.
  - 9 Oct 1886: IJ 75⅝, NYT 76⅝. This is probably an NYT misprint, as it is out of line with the days on either side.
- **Large moves.** Two large day-to-day moves in 1886 were checked against the image and are as printed:
  - 4 Jan 1886: 93¾ to 90, printed "Wheat lower".
  - 10–12 Jul 1886: 79@81½ to 83¼@83½, at the change from old to new crop.
  - Large moves in 1887–88 include the May–June 1887 squeeze (cash 91 bid on 6 June, 84¾ on 14 June) and
    Hutchinson's September 1888 corner (cash 96@100 on 24 Sep up to 115@117 on 8 Oct 1888).
  - Evident misprints are corrected, with the printed value in the note. For example, 16 Sep 1887 printed 63⅜, used
    73⅜, 20 Jun 1889 printed 74¾, used 84¾, 24 May 1893 printed 76½, used 70½, 13 Mar 1894 printed 67¼, used 57¼, 6 Oct 1894 printed 57¾, used 51¾, 16 Sep 1896 printed 54, used 64, 30 Oct 1896 printed 61½, used 81½, 17 Aug 1897 printed 67½, used 87½, and 15 Nov 1897 printed 83¾, used 93¾, 6 Sep 1898 printed 83½, used 63½, 17 Dec 1898 printed 60@60½, used 69@69½, and 24 Mar 1900 printed 77¼, used 71¼. Dubious values kept as printed are flagged in the note (24 Feb 1887, 18 Aug 1887, 31 Aug 1887).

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
