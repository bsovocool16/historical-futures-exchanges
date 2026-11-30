# Terrain map: first findings from the at-par layers

Draft notes, 30 Nov 2026. The numbers come from `data/processed/terrain_par_deviation.csv`, which `scripts/terrain/build_par.py` writes. "Deviation" is hub cash minus (Chicago cash of the same grade ± freight), in cents per bushel, measured weekly.

## 1. Same grade, Minneapolis sits only about 2¢ under Chicago, not the 7.5¢ tariff

In 1898–1900 Minneapolis cash No. 1 and No. 2 Northern traded at a median of **1.8¢ (No. 1) and 2.9¢ (No. 2) below Chicago cash of the same grade**. By year the median gap is 2.5¢ in 1898, 2.1¢ in 1899 and 1.2¢ in 1900. The published St. Paul–Chicago all-rail tariff was 7.5¢. Against the tariff, Minneapolis therefore stands about +6¢ above Chicago less freight in almost every week (98%).

The gap mean-reverts within about a week (AR(1) ρ ≈ 0.4 on consecutive weeks). So it is a **persistent level, not a string of shocks**. The candidate explanations can be tested with data we could collect:
- Effective freight far below the tariff. Possible routes are rate cutting, or the cheaper lake route via Duluth for wheat going east, which would make Chicago the wrong outlet to measure against.
- Strong local demand from the Minneapolis mills, enough to hold the price above the export-parity level.
- Grading: Minnesota's No. 1 Northern required 57 lb per bushel, while Illinois grades had no test-weight floor through 1900 (PR #13). Same-name Minneapolis wheat was probably the better wheat.

A test: compare against Duluth cash plus the lake rate, and against "ruling" (actual) rail rates where the Minneapolis reports print them.

**Update (PR #16):** Minneapolis and Duluth were common points for country wheat, so the map now has a "Duluth route" freight option for Minneapolis: the Duluth–Chicago lake differential in the navigation season, the tariff otherwise. On that basis the Minneapolis futures hill mostly flattens: the yearly mean deviation is −0.1¢ (1890), +0.2¢ (1891), −0.8¢ (1892), +2.7¢ (1894) and +2.6¢ (1895), against +4 to +6¢ on the tariff. Minneapolis is above Chicago less freight on 80% of days, not 98%. The remaining 1894–95 premium is about the size of the 1–3¢ Minnesota grade step.

## 2. Cincinnati No. 2 Red tracks Chicago closely, with slow year-level drifts

Over 633 weeks (1886–1900), Cincinnati cash No. 2 Red minus Chicago cash No. 2 Red has a **median of 0.1¢**. The median absolute deviation from Chicago less the percentage-system differential is 1.6–5.6¢ by year.
- Outside the corners (weeks with |deviation| < 15¢), the deviation decays with a **half-life of about 4 weeks** (AR(1) ρ ≈ 0.84).
- The yearly mean shifts: it is −5.5¢ in 1893 and −3.6¢ in 1894, then +2.5¢ in 1895 and +1.6¢ in 1896. These shifts are larger than the 1–2¢ freight differential. They look like regime changes, either in Cincinnati's outlet (south and east rather than through Chicago) or in how the differential was really applied.
- Chicago corners appear as one-sided basins:
  - Hutchinson, week of 29 Sept 1888: Chicago No. 2 Red $1.45–$2.00, Cincinnati 92½¢, deviation −82¢.
  - Leiter, May–June 1898: deviation down to −34¢.
  - Harper's collapse, June 1887: Chicago fell from 91½¢ to 74¢ inside a week.

  Cincinnati did not follow in any of these, which is the signature of a squeeze on Chicago deliverable stocks rather than a general price move.

## 3. St. Louis moves with Cincinnati, so most of the winter wobble is Chicago's

St. Louis cash No. 2 Red (1891–1895, PR #15) shows the same year pattern as Cincinnati against Chicago: +1.5¢ in 1891, 0.0 in 1892, −2.5¢ in 1893, −1.5¢ in 1894 and +2.7¢ in 1895. Over the 260 weeks both hubs have a quote:
- their deviations from Chicago-implied correlate at **0.85** in levels and 0.49 in weekly changes;
- Cincinnati minus St. Louis is −1.7¢ on average with a standard deviation of only 2.0¢, against about 5¢ for each hub against Chicago.

Two markets 300 miles apart, with different freight routes, rising and falling together against Chicago point to a factor on Chicago's side. The likely candidate is a varying premium or discount on Chicago No. 2 Red in store, which was thinly traded because Chicago's contract wheat was mostly spring. A hub-specific dislocation would not show up at both. Toledo, the third winter hub, will test this.

**Update with the full St. Louis series (1886–1900, PR #15).** Over 629 common weeks the two hubs' deviations correlate at 0.83 in levels. Dropping the nine weeks where either is more than 15¢ off (the 1888 Hutchinson and 1898 Leiter corners) leaves 0.62. By sub-period, the level correlation is 0.50 for 1886–90, 0.84 for 1891–95 and 0.48 for 1896–1900; weekly changes correlate at 0.27, 0.45 and 0.45. The median raw gap is −1.2¢ for St. Louis and +0.1¢ for Cincinnati against Chicago. So the shared Chicago-side factor is strongest in the early 1890s and weaker, though still present, on either side. Caveat: 1886–90 St. Louis is a weekly "comparative prices" table, not daily quotes averaged to the Chicago week, so part of the lower early correlation may be timing.

**Toledo confirms it (PR #17: 1886–89 and 1893–1900, 475 weeks).** On the 464 weeks with all three winter hubs quoted and no corner, the three deviations from Chicago-implied correlate pairwise at 0.80 (Toledo–Cincinnati), 0.62 (Cincinnati–St. Louis) and 0.59 (Toledo–St. Louis). One common factor carries 79% of the joint variance. The average of the other two hubs explains 63% of Cincinnati's variance, 61% of Toledo's and 41% of St. Louis's. Three markets on different rail routes rising and falling together against Chicago is hard to read as anything but a Chicago-side premium on No. 2 Red in store. St. Louis has the most idiosyncratic component, which fits its separate river and Gulf outlets.

## Next

- **Minneapolis freight benchmark.** PR #16 (docs/grade_premium.md) finds that grade explains little. Minneapolis No. 1 Northern futures ran 1.75–2.6¢ under Duluth's, under identical Minnesota grades, which puts the effective Minneapolis–Chicago cost nearer 3–4.5¢ than the 7.5¢ tariff. That matches the ~2¢ same-grade cash gap above. A Duluth-route freight basis for the map needs the Minneapolis–Duluth rail rate, which I haven't found yet. The ICC 1902 volume (`cu31924092554231`, Tables CLVIII–CLX) quotes Northern Pacific country-station rates as "to St. Paul or Duluth" and "between St. Paul, Minneapolis, or Duluth": one rate to either. That suggests Duluth and the Twin Cities were common points for country wheat, which would make Duluth plus the lake, not the all-rail tariff, the relevant outlet.

- Toledo 1891–1892 are still being harvested. That gives a second and third same-grade test of the 4-week half-life, and shows whether the corners stayed confined to Chicago.
- Milwaukee against Chicago No. 1 Northern from December 1897 is the cleanest spring pair (PR #13), but it needs a Milwaukee cash series.
