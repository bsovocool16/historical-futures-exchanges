# Wheat grading and contract rules by exchange, 1886-1900

Two tables go with this note:

- `data/reference/wheat_grading_rules.csv` has one row per exchange, grade and rule version. It gives the test-weight floor, the other requirements, the dates and the source page.
- `data/reference/wheat_contract_grades.csv` has what each futures contract let the seller deliver, and when.

Sources are the exchange annual reports already used for prices. Each report reprints the inspection rules in force. "pdf N" is the page sequence in the HathiTrust PDF. "p. N" is the printed page. For Chicago, the page ranges come from each report's index ("Rules governing the inspection of grain"). St. Louis and Toledo are the weak spots (see below).

## The short version

1. **Two different grading systems sat side by side.**
   - Chicago used the Illinois state grades. Through 1900 they set **no test-weight floor** on No. 2 spring, No. 2 red winter or No. 1 Northern. The only floors were on No. 3 grades (53 to 54 lb).
   - Minneapolis and Duluth used the Minnesota state grades, in force from 1885-09-15. These require **58 lb** for No. 1 Hard, **57 lb** for No. 1 Northern and **56 lb** for No. 2 Northern. Minnesota also deducted dockage for foreign matter.
   - Cincinnati's board grades require **58 lb** for No. 2 red and **60 lb** for No. 1 red. Toledo's board grades, per 1908 testimony, required **58 lb** for No. 2 red.
   - So a grade with the same name was a stricter grade outside Chicago, in both spring and winter wheat.
2. **The Chicago futures contract changed underneath the series on 1897-10-01.**
   - Before that date, "No. 2 wheat" could be filled with No. 2 spring or No. 2 red winter at the seller's option. No. 2 spring was the cheaper of the two: about 7c under No. 2 red in late 1897.
   - From 1897-10-01, "contract wheat" was No. 1 red, No. 2 red or No. 1 Northern. No. 2 spring was dropped.
   - Our own 1897 data show the break. December 1897 futures ran 2.6 to 3.3c under cash No. 2 spring in June-July and within 1c of it in August-September. From October they priced exactly at cash No. 1 Northern: the median gap was 0.00c in each of October, November and December. By then they ran 5 to 10c over No. 2 spring.
   - Part of that jump is the Leiter December corner. The equality with No. 1 Northern points to the grade change.
   - Illinois loosened No. 1 Northern the same year, from "well cleaned" to "reasonably clean, of good milling quality".
3. **Milwaukee converged on Chicago.**
   - Milwaukee's spring grades had Chicago's names but Minnesota-style weight floors (56 lb for No. 2 spring) through the 1895 report.
   - By the 1897 report every spring test weight was gone. In December 1897 the contract grade switched to No. 1 Northern, two months after Chicago.
   - By the 1900 report, receipts from licensed Chicago public elevators for No. 1 Northern or No. 2 red were good delivery on Milwaukee futures.
4. **Inspection was public in some markets and private in others.**
   - State inspection: Chicago (Illinois), Minneapolis and Duluth (Minnesota, from 1885), and St. Louis city elevators (Missouri, from 1890).
   - Board inspection: Milwaukee, Cincinnati and Toledo.
   - St. Louis was split. Grain stored across the river in East St. Louis was inspected by Merchants' Exchange inspectors (1892), and later under Illinois rules.

## Can grade definitions explain part of the gaps?

> **Update:** `docs/grade_premium.md` tests this against prices, and the answer is mostly no. Hubs with stricter rules (Milwaukee, Duluth, Cincinnati) price at Chicago parity. Minneapolis and Duluth use identical grades, yet Minneapolis sits 2c under Duluth. So the Minneapolis gap is a freight-benchmark issue. The 6.75c step below is from Leiter's December 1897 corner, not a normal grade step. The text below is kept as first written.

Yes. For spring wheat they plausibly explain a large share of the gap.

**Spring wheat.**
- The Minneapolis comparison (`docs/comparison.md`) puts Minneapolis No. 1 Northern futures against Chicago Regular No. 2. Before October 1897, Chicago's Regular No. 2 was in practice No. 2 spring with no weight floor. Minneapolis No. 1 Northern needs 57 lb and half hard wheat.
- We have one direct read on the price of that quality gap: Chicago cash, Oct-Dec 1897 (74 days). There, No. 1 Northern sold a median **6.75c** over No. 2 spring.
- In Minneapolis the step from No. 2 to No. 1 Northern was only **1 to 3c** in most years (medians from our cash series: 1.0 to 4.75c, 1886-1900). That fits Minneapolis No. 2 Northern (56 lb) being much closer to No. 1 than Chicago No. 2 spring was.
- So Minneapolis futures carried a grade premium over Chicago's deliverable. That premium is of the same order as the 3-6c by which Minneapolis sat above Chicago-less-freight.
- Netting the premium out would move Minneapolis down, toward the law-of-one-price level. The "Minneapolis too high" finding is partly, maybe mostly, a grade artifact for 1886-Sept 1897.
- After October 1897 both contracts are No. 1 Northern by name, but there is still a weight and cleanliness gap: Illinois sets no floor, Minnesota 57 lb plus dockage.
- Duluth is the same story as Minneapolis. Milwaukee before December 1897 is a milder version: same name as Chicago, plus a 56 lb floor.

**Winter wheat.**
- Chicago No. 2 red had no weight floor. Cincinnati and Toledo No. 2 red needed 58 lb.
- So Cincinnati and Toledo No. 2 red should price above Chicago No. 2 red even at zero freight. Measured gaps on those hubs will lean positive for that reason alone.
- St. Louis is unclear until we find the Missouri grade text.

**Breaks to model.** Rule changes are dated breaks the dislocation series should allow for:
- Chicago contract change, 1897-10-01.
- Illinois No. 1 Northern relaxed, 1897.
- Illinois No. 2 Northern added, 1898-09-19.
- Milwaukee drops its test weights (between the 1895 and 1897 reports) and changes its contract grade, December 1897.
- Milwaukee accepts Chicago receipts, 1900.
- Missouri state inspection starts at St. Louis, 1890.
- Toledo 58.5 lb for the 1896 crop only.

A dislocation that jumps at one of these dates is a grade effect, not a market failure.

## Candidate at-par mapping

| Hub | Hub series | Chicago comparison | Years | Quality |
|---|---|---|---|---|
| MPLS, DLTH | cash No. 1 Northern | Chicago cash No. 1 Northern | Oct 1897 on, where Chicago prints it (our 1897 rows have it; the 1898-1900 cash rows are labelled `No. 2`, `grade not stated` and `Cash` and need checking) | Same name. Minnesota stricter (57 lb, dockage). Best spring match available. |
| MPLS, DLTH | futures No. 1 Northern | Chicago futures | 1897-10 to 1900 | Chicago futures price No. 1 Northern (cheapest of three). Same caveat. |
| MPLS, DLTH | cash No. 2 Northern | Chicago cash No. 2 spring | 1886-1897 | Not at par: Minnesota 56 lb vs Illinois none. Treat the gap as an upper bound on dislocation. |
| MILW | cash/futures No. 1 Northern | Chicago cash No. 1 Northern / futures | 1897-12 to 1900 | Closest true match: both lack weight floors from 1897, both require half hard. From 1900 Chicago receipts deliverable at Milwaukee. |
| MILW | futures No. 2 spring | Chicago futures (= No. 2 spring) | 1886-1897-09 | Same name; Milwaukee 56 lb floor (to 1895 at least). Small upward bias for Milwaukee. |
| STL | cash No. 2 red | Chicago cash No. 2 red | 1886-1900, weekly | Missouri grade text not found. Board rules to 1889, state from 1890. |
| CIN | cash No. 2 red | Chicago cash No. 2 red | 1886-1900, weekly | Cincinnati 58 lb vs Chicago none. Expect positive bias. |
| TOL | cash/futures No. 2 red | Chicago cash No. 2 red | 1886-1900 | Toledo 58 lb (58.5 for the 1896 crop) vs Chicago none. Secondary source only. |

**Do not splice the Chicago futures series across 1897-10-01** without a dummy or a grade adjustment. The 1898 rows are labelled `Regular No. 2` and the 1899-1900 rows `Regular`. They are "contract wheat", not No. 2.

## Gaps and next steps

- **St. Louis.** The Merchants' Exchange reports for 1886-1895 and the Missouri Railroad & Warehouse Commission reports for 1892 and 1901 do not reprint the wheat grades. The 1908 Senate hearing on federal grain inspection (IA `cu31924013862135`, p. 108, T. R. Ballard of St. Louis) says Missouri then set a test-weight floor on No. 2 wheat (OCR reads "S9", so 58 or 59 lb) and Illinois none. The Missouri commission's 1890-91 reports, or a Merchants' Exchange rule book, should print the 1890s text.
- **Toledo.** No Toledo Produce Exchange reports for 1886-1900 are online (inventory). The 58 lb and 1896 58.5 lb figures come from J. M. Brafford's testimony in the same 1908 hearing.
- **Missing years.** Milwaukee 1896 (when the spring weights were dropped) and Chicago's exact 1892 amendment date for No. 1 Northern.
- **Grade distribution of receipts.** Each report prints inspection-by-grade tables, e.g. Duluth: 82% of 1896 receipts graded contract or better. The share of receipts making contract grade at each hub would let us size a "quality-adjusted" price per hub. That is the natural next data pull if Ben wants to quantify the grade effect, not just bound it.
