# LakeWatch insights

Written automatically from the data products by `python -m lakewatch insights`. Every number below is computed, not typed.

Figure files are in `figures/` (P1-P3 are the charts shown on the Lake 2026 poster).

## 1. Scale of the analysis

136,800,000 pixel-year records (38 yearly maps x 3,600,000 pixels each) were scanned and aggregated with PySpark.

Figures: 

## 2. Satellite coverage

The analysis covers 1988-2021 (34 years). Maps for 1984-1987 are empty over the study area and are excluded.

Figures: `15_data_quality.png`

## 3. From outlines to tested lakes

181 lake outlines, 173 with usable satellite data, 115 trend-tested (at least 20 usable years that reached 5% water cover); 8 lakes never held detectable water.

Figures: `15_data_quality.png`

## 4. Winners and losers

25 of 115 lakes show a significant long-term decline in water cover, 22 a significant increase and 68 no clear trend (Theil-Sen slope, Mann-Kendall p < 0.05). After false-discovery control: 18 decline and 16 increase. With 115 tests, about 5.8 significant trends could arise by chance.

Figures: `01_lake_barcode.png`, `02_slope_chart.png`, `P1_winners_and_losers.png`

## 5. Lakes that lose water however you slice it

13 lakes lost more than 20 percentage points of water cover in all 3 early-versus-late comparison windows: Rampura (64 ha), Doddanekundi (41 ha), Dodda Bommasandra (38 ha), Doddagubbi (28 ha), Abbigere (13 ha), Chikkabegur (10 ha), Muppatu Kavalu Hosa (5 ha), Panattur (5 ha)...

Figures: `02_slope_chart.png`, `12_lorenz_loss.png`

## 6. Steepest trends (lakes of 10 ha or more)

Steepest decliners: Doddanekundi (41 ha, -1.69 pts/yr), Doddagubbi (28 ha, -1.05 pts/yr), Rampura (64 ha, -1.03 pts/yr). Steepest gainers: Ulsoor (40 ha, +1.74 pts/yr), Lalbagh (14 ha, +1.14 pts/yr), Madivala (90 ha, +0.96 pts/yr). Causes are not tested.

Figures: `P1_winners_and_losers.png`, `03_ranked_trends_ci.png`

## 7. Largest water-area changes (first window)

Biggest losses in hectares: Doddanekundi (-16.1 ha), Rampura (-14.0 ha), Dodda Bommasandra (-11.3 ha). Biggest gains: Yelahanka (+29.6 ha), Ulsoor (+24.4 ha), Madivala (+21.6 ha).

Figures: `08_loss_ledger.png`

## 8. The lakes shown on the poster

Rampura (64 ha): 32% to 10% water cover, -1.03 pts/yr; Doddanekundi (41 ha): 63% to 24% water cover, -1.69 pts/yr; Doddagubbi (28 ha): 54% to 23% water cover, -1.05 pts/yr; Madivala (90 ha): 41% to 65% water cover, +0.96 pts/yr; Ulsoor (40 ha): 5% to 66% water cover, +1.74 pts/yr; Lalbagh (14 ha): 27% to 56% water cover, +1.14 pts/yr.

Figures: `P3_before_after_poster_lakes.png`, `P2_year_by_year.png`, `06_before_after_panels.png`

## 9. Region-wide surface water

Permanent water in the study window averaged 5.74 km2 in 1988-1997 and 4.14 km2 in 2012-2021 (-28%); permanent plus seasonal water 37.94 to 31.36 km2 (-17%).

Figures: `17_region_water.png`

## 10. The net change depends on the comparison period

Net change in water-covered area inside the outlines for the 3 windows (1988-1997 vs 2012-2021; 1988-2000 vs 2010-2021; 1992-2001 vs 2015-2021): +108 ha, +10 ha, -116 ha. The sign flips with the window chosen because rainfall swings dominate totals, so lake-level trends are more reliable than one total.

Figures: `16_sensitivity_matrix.png`, `09_rainfall_vs_water.png`

## 11. Dry and wet years

Region-wide permanent water swings between 1.5 km2 (lowest, 1991) and 8.4 km2 (highest, 2001); single years can mislead, so trends use every year.

Figures: `17_region_water.png`, `09_rainfall_vs_water.png`

## 12. Do the declines survive removing the climate signal?

20 of 25 significant decliners remain significant declines after removing the climate signal (source: regional proxy (mean of the other lakes)).

Figures: `09_rainfall_vs_water.png`

## 13. Step changes

62 lakes show a significant step change (Pettitt test). Most common years: 2007 (8 lakes), 1998 (6 lakes), 2000 (6 lakes). Steps within one year of a Landsat sensor event: Landsat 7 scan-line failure 2003: 9, Landsat 5 imaging ends 2011: 10, Landsat 8 launch 2013: 6, Landsat 9 2021: 0. Steps bunched at a sensor event deserve scrutiny against imagery.

Figures: `10_changepoints.png`

## 14. Is the loss concentrated?

The top 10% of lakes (11 lakes) account for 74% of all lost water area.

Figures: `12_lorenz_loss.png`

## 15. Loss ledger by valley

Largest net loss by valley: K (-22.6 ha over 29 lakes; 9 significant decliners).

Figures: `08_loss_ledger.png`

## 16. Loss ledger by custodian

Largest net loss by custodian: EN (-1.1 ha over 1 lakes; 0 significant decliners).

Figures: `08_loss_ledger.png`

## 17. Robustness to analysis choices

Across 8 analysis variants the number of significant decliners ranges from 15 to 26, significant gainers from 9 to 24, persistent-loss lakes from 2 to 14.

Figures: `16_sensitivity_matrix.png`
