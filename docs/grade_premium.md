# How much of the hub-vs-Chicago gap is grade?

`scripts/analysis/grade_premium.py` produces `data/processed/grade_premium_summary.csv`. Background on the rules is in `docs/grading_rules.md`.

## Answer: very little, despite the stricter rules

The rule differences are real. Chicago's Illinois grades had no test-weight floor. The Minnesota grades (Minneapolis and Duluth) set 57 lb for No. 1 Northern, Milwaukee set 56 lb for No. 2 spring, and Cincinnati set 58 lb for No. 2 red.

The prices barely reflect those differences.

**1. One grade step is worth 1 to 3c.**

| Spread (median, c/bu) | 1886 | 1891 | 1892 | 1893 | 1894 | 1895 | 1896 | 1897 | 1898 | 1899 | 1900 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MPLS cash No. 1 Northern − No. 2 Northern | 3.0 | 2.75 | 4.75 | 2.0 | 1.5 | 1.0 | 1.0 | 1.9 | 3.0 | 2.0 | 1.5 |
| MPLS cash No. 1 Hard − No. 1 Northern | 2.9 | 2.0 | 1.5 | 1.5 | 1.5 | 1.0 | 1.0 | 1.25 | 1.0 | 1.0 | 2.0 |
| CBOT weekly cash No. 1 Northern − No. 2 Northern | | | | | | | | | 1.2 | 0.8 | −0.1 |
| CBOT weekly cash No. 1 Northern − No. 2 red | | | | | | | | | 0.0 | −1.0 | −1.4 |

- A step in Minneapolis costs 1 to 3c. A step in Chicago costs about 1c.
- Chicago's No. 1 Northern and No. 2 red, the two main deliverables after October 1897, sold within about 1c of each other.
- The 6.75c Chicago No. 1 Northern − No. 2 spring spread I cited in PR #13 is from Oct-Dec 1897 only. That was Leiter's December corner, and the cornered contract was deliverable in No. 1 Northern. Treat it as a corner premium, not a normal grade step.

**2. Hubs with stricter rules price at Chicago parity.** Median deviation from Chicago ± freight, c/bu:

| Hub (rule stricter than Chicago's) | 1886 | 1891 | 1892 | 1894 | 1895 | 1897 |
|---|---|---|---|---|---|---|
| Milwaukee futures, No. 2 spring (56 lb floor vs none) | −0.4 | −3.7 | | | +0.4 | 0.0 |
| Duluth futures, No. 1 Northern (57 lb vs Chicago's No. 2 spring) | | | −0.3 | +1.75 | +0.6 | |

- Duluth delivers a grade a full step or more above Chicago's No. 2 spring deliverable. Even so, it priced within about 2c of Chicago less the lake differential.

**3. Winter wheat is the same story.** Cincinnati No. 2 red needed 58 lb against no floor in Chicago, yet it priced below Chicago + freight in 11 of 15 years. The yearly medians range from −5.6 to +2.8c.

**4. The test case: Minneapolis vs Duluth.**
- Both cities used identical Minnesota grades and inspection, so grade drops out of this comparison.
- Minneapolis No. 1 Northern futures ran **1.75 to 2.6c below** Duluth's, same day and same delivery month (1892-1895, about 2,300 pairs).
- Duluth sits near Chicago parity once the lake differential (about 1c) is taken off. That puts Minneapolis about 3 to 4.5c under Chicago. The 7.5c all-rail tariff assumes nearly twice that.
- So the "Minneapolis 4 to 6c too high" result comes from the freight benchmark, not from grade. The effective Minneapolis-to-Chicago cost looks closer to 3 to 4.5c, plausibly by rail to Duluth and then lake, or through cut rail rates.
- The at-par cash layer for 1898-1900 agrees: Minneapolis No. 1 Northern still sits 5.6 to 6.7c over Chicago No. 1 Northern less the tariff. A same-name comparison doesn't close the gap.

**5. Crop quality.** Milwaukee printed the share of inspected spring wheat in each grade every year (`data/reference/milwaukee_spring_wheat_grade_shares.csv`, read from the 1900 report's table).
- The share grading No. 2 or better swung from 13.6% (1888) to 80% (1899).
- The yearly Minneapolis deviation is only weakly related: r = −0.18 with the share at No. 2 or better, and −0.32 with the share at No. 1 (n = 14).
- Poor-quality years may widen the Minneapolis gap a little, but it is not the main driver.

## What this changes

- **Grade.** For the paper, grade differences bound the bias at about one grade step: 1 to 3c in Minneapolis and about 1c in Chicago. In practice the stricter hubs show no premium at all. The likely reason is that the deliverable supply in each market is what it is, and futures price the cheapest deliverable whatever its label.
- **Freight.** The bigger issue for Minneapolis is the freight benchmark. The next step is an effective Minneapolis-to-Chicago rate via Duluth: the Minneapolis-Duluth rail rate plus the Duluth-Buffalo lake differential. The Duluth reports have lake rates, and the Minneapolis-Duluth rail rate is still to find.
- **Corrections to PR #13.** That doc said grade "plausibly explains a large share" of the Minneapolis gap, and cited a 6.75c grade step. Both claims are superseded here. The Oct 1897 break in the Chicago contract still stands, because it is about what was deliverable.

## Rule gaps: St. Louis and Toledo

Still not found online. What I checked:

- **St. Louis.**
  - The Merchants' Exchange annual statements (1886-1893, 1895) list the Exchange's own grain inspectors, C. O. Dutcher and others, through 1893. They print fees but no grade text.
  - The Missouri Railroad & Warehouse Commission reports for 1892 (IA `annualreportrai00unkngoog`) and 1901 (`annualreportrai13deptgoog`) print the state inspection results but not the grades.
  - The 1892 report is the department's "third annual report", so state inspection began in 1890. The same report says 50% of wheat cars at St. Louis graded No. 2 in 1892, and that East St. Louis elevators were inspected by Merchants' Exchange inspectors.
  - Next places to look: the Commission's 1890 and 1891 reports, and a Merchants' Exchange rule book.
- **Toledo.**
  - No Toledo Produce Exchange reports for 1886-1900 are digitized that I could find (IA, the HathiTrust inventory, web search).
  - The Toledo Board of Trade records are at BGSU (Center for Archival Collections, MS 247). They include rule changes and inspection fee records, and are not digitized.
  - The 58 lb (58.5 lb for the 1896 crop) figure rests on 1908 Senate testimony.

Sources for these leads: [BGSU finding aid MS 247](https://lib.bgsu.edu/finding_aids/items/show/129), [Missouri RR&W 1892 report](https://archive.org/details/annualreportrai00unkngoog), [1908 Senate hearings on federal grain inspection](https://archive.org/details/cu31924013862135).
