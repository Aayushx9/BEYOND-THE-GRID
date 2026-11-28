# DATA_AUDIT: Beyond the Grid

Audit of the data, features, models and written claims of the original project, and what was changed. Evidence files are in `results/audit_*.csv`; the checks are reproducible with `python src/verify_data.py`.

## 1. Bottom line
* **No fabricated race results were found in the F1DB data.** For 2014 to 2024, every one of the 4,626 driver-race rows matched the original Ergast database on driver, constructor and points. Calendar sizes match the official calendars for 2014 to 2025. **Only 2014 to 2024 is row-verified.**
* **The original analysis did contain real errors**: a retirement flag that missed late retirements, constructor form that reset when a team was renamed, a global fill that used future qualifying data, a false statement about residual spread, untested model claims, and driver rankings with overconfident intervals. All are fixed below, and the conclusions that depended on them were re-derived.
* **2025 and 2026 are only partly verified.** 2025 was checked on calendar and winners only; 2026 on one full race and 11 of 21 winners. Neither enters any descriptive analysis (teammates, circuits, retirements, driver residuals). 2025 appears only as the final test year and 2026 only as a supplementary test, both labelled.
* **2025 is a frozen-specification evaluation, not a never-seen test set**: its results were observed in earlier project iterations.

## 2. What was verified, and how
| Item | Method | Result |
|---|---|---|
| Source and version | F1DB CSV release `v2026.21.0` (pinned in `src/download_data.py`) | reproducible |
| Races, drivers, constructors, grid, finishing order, points, 2014 to 2024 | row-by-row join with the original Ergast database (RaceOptiData CSV samples) | 4,626 of 4,626 Ergast rows matched; points differ in 0; constructor differs in 0 after naming aliases |
| Grid slots | same join | 93 differences: 45 are pit-lane starts (F1DB records the real start, Ergast the qualifying slot) and 48 are one-slot shifts caused by those starts and by penalties |
| Final order | same join | 6 swaps between adjacent retired or lapped cars; negligible |
| Rows only in F1DB | same join | 2 (Merhi and Stevens, 2015 Australia, "did not participate"; excluded from the analysis) |
| Calendar sizes 2014 to 2025 | compared with official calendar counts | 12 of 12 seasons match |
| Winners 2025 | F1DB winners read against publicly reported 2025 results | consistent by manual comparison; no independent machine-readable second source was available, so 2025 is **partly verified, NOT row-verified** |
| 2026 Singapore GP | full official grid and classification on formula1.com, all 22 drivers and teams | exact match (see `presentation/build_cover_data.py`) |
| 2026 winners | official or major-outlet reports | confirmed for Australia, China, Japan, Miami, Monaco, Barcelona, Britain, Hungary, Netherlands, Singapore, Las Vegas (11 of 21) |
| 2026 entry list | formula1.com 2026 line-ups and race result tables | 22 drivers, 11 teams, matches the Singapore result sheet |

Internal integrity checks on the analysed table (20 checks, 19 with zero violations; the calendar checks are summarised above and the rest are listed here):

| Check | Violations | Note |
|---|---|---|
| each race has exactly one winner (positionNumber 1) | 0 |  |
| at most two cars per constructor per race (excluding shared cars) | 0 |  |
| driver appears once per race | 0 |  |
| numbered grid slots unique within a race | 1 | 2015 R4 Stevens slot 20.0; 2015 R4 Button slot 20.0 |
| positionDisplayOrder is 1..n without gaps per race | 0 | gaps expected only if a row is missing |
| points awarded only to classified drivers | 0 |  |
| a driver races for at most 3 constructors in a season | 0 |  |
| retired but classified (retirement flag differs from DNF flag) | 0 | 112 rows: classified at 90% distance, must count as retirements |

## 3. Not verified (stated, not hidden)
* **2026**: 10 of 21 race winners and all other grids and finishes except Singapore were not independently checked. Substitute drivers appearing in F1DB for some 2026 races (for example Lawson and Tsunoda swaps, Hirakawa and Camara) were not individually verified, apart from Camara in Las Vegas, which the official result confirms. 2026 is therefore excluded from historical analyses.
* **2025**: checked against the calendar and race winners only, not row by row. Results that depend on 2025 (the final-test evaluation) are provisional.
* Official FIA PDFs were not machine-parsed for any season.
* Retirement-reason categories follow F1DB text; 97 cars that retired late but were classified are now counted as retirements, and the incident / mechanical split cannot be audited against stewards' reports.

## 4. Findings and corrections
| # | Problem found | Evidence | Fix |
|---|---|---|---|
| 1 | **Retirements undercounted.** "Retired" meant "not classified", so drivers who retired but were classified (90% rule) were treated as finishers. | 97 cases in 2014 to 2024 (for example Albon, Singapore 2026, 59 laps, overheating, classified 18th) | New `retired` flag = retirement reason or not classified; incident, mechanical and other split rebuilt; chaos and reliability features use it |
| 2 | **Constructor form reset at renames.** Form was keyed by constructor id, so Toro Rosso, AlphaTauri, RB and Racing Bulls (and Force India, Racing Point, Aston Martin; Sauber, Alfa Romeo; Lotus, Renault, Alpine) were treated as new teams. | those ids fall back to a fixed prior in the first races | Franchise lineage map in `build_dataset.py`; form follows the franchise |
| 3 | **Future information in a fill.** Missing qualifying gaps were filled with medians computed over the whole dataset. | `features.py` (old) | Missing gap set to the 7% cap for prediction features, excluded from teammate comparisons |
| 4 | **Global-mean fills.** First-race fallbacks used overall means (caught by the leakage test during development). | test failure | Fixed constants |
| 5 | **Leakage standard too weak for the requested reading.** Walk-forward features include earlier races of the season being predicted. That is legitimate pre-race information, but not what "no information from the test season" asks for. | design | Two regimes: walk-forward and season-frozen (previous seasons only). `tests/test_no_leakage.py` scrambles later results and checks both. Conclusions are reported for both |
| 6 | **False statement:** "residual spread is largest in the middle of the grid". | residual SD is 4.8 for starts 1 to 6, 4.3 for 7 to 14, 3.6 from 15 on, peaking at P5 | Text and figure title corrected |
| 7 | **Hard-coded statistic** (Breusch-Pagan "below 0.001") in the page text. | `build_site.py` (old) | Computed from the results (p = 3.5e-24) |
| 8 | **Untested model claims.** "Driver and circuit history add nothing" and "gradient boosting is worse" had no paired test; the only interval was against the grid-only model. | old results | Paired race-cluster bootstrap for every adjacent comparison (`a_paired_differences.csv`) |
| 9 | **Single, partly verified test period.** The "holdout" was 2026, an unfinished season. | old design | CV 2017 to 2024, final test 2025, 2026 as separate supplementary. All models scored on identical observations (asserted in code). Disclosure: 2025 and 2026 were seen in earlier iterations, so 2025 is a frozen-specification test, not never-seen |
| 10 | **Incomplete metrics and inconsistent reading.** RMSE only. The line fitted to the grid lowers RMSE but not MAE. | CV: M1 vs B0 RMSE -0.50, MAE +0.01 | Added MAE, per-race Spearman, R-squared against the training mean and top-10 precision; baselines defined (B0 finish = grid, B1 training mean) |
| 11 | **Overconfident driver intervals.** Races were resampled as if independent, and every ranked driver was tested at 95% with no multiplicity adjustment. | four drivers called "clear" | Season-cluster bootstrap, at least 4 seasons, Bonferroni adjustment. Result: 1 driver(s) clear after adjustment (Lewis Hamilton); Max Verstappen, Lando Norris, Pierre Gasly, Valtteri Bottas are significant only before adjustment |
| 12 | **Driver-circuit specialists** compared with a null that mixed chance and season effects, with different seeds giving different p. | old p between 0.01 and 0.03 | Within-season permutation null kept; now 88 pairs against about 76 expected (excess exists, no individual claim is reliable) |
| 13 | **Unsupported or over-strong text.** "Chaos is the main route by which a poor start becomes a good result", "chaos moves the middle far more than the top", circuit pole-conversion differences "not distinguishable from season variation" (never tested), "a swap of cars moves a result far more than a swap of drivers". | no test behind them | Removed or reworded; descriptive metrics are labelled descriptive |
| 14 | **Misleading team labels.** Driver tables carried a "latest team", which can read as a current-grid association for historical drivers. | `a_driver_overperformance.csv` (old) | Replaced by constructors with year ranges |
| 15 | **Hand-typed conclusions** in the notebook. | notebook | Notebook rebuilt; conclusions read from the results files |
| 16 | **2026 mixed into historical results** (273 races). | counts | Descriptive analyses use row-verified 2014 to 2024 only (228 races, 4,581 starts) |
| 17 | **Verification overstated (second QC pass).** 2014 to 2025 had been described as verified, but 2025 was only partly verified, and 2025 fed the teammate, circuit, retirement and driver analyses. | see section 3 | Those analyses now use 2014 to 2024 only; 2025 is used only as the labelled final test with its limitation; the frozen-specification disclosure is explicit everywhere |
| 18 | **Presentation details.** Slide 1 labelled late retirements and non-classified cars both "DNF"; slide 4 showed the paired interval as positive magnitudes. | deck | Slide 1 now uses RET (retired, classified) and NC (not classified); slide 4 shows the signed interval. Two empty directories with literal brace names, created by a shell mistake, were deleted |

## 5. Corrected headline results
* Grid explains 39% of finishing-position variance; pole converts to a win 53% of the time.
* Cross-validated RMSE (2017 to 2024): B0 5.00, B1 5.74, M1 4.51, M2 4.48, M3 4.26. M3 against M1: -0.25, 95% interval -0.32 to -0.18. Originally reported: -0.23 (0.17 to 0.29) over 2017 to 2025, plus a "2026 holdout" agreement.
* 2025 final test (frozen specification, partly verified): M3 against M1 -0.09, 95% interval -0.24 to +0.05 (MAE -0.12, 95% interval -0.21 to -0.02). The direction agrees, but one season cannot confirm it alone.
* M4 (driver and circuit history) against M3: -0.002, 95% interval -0.004 to +0.000 walk-forward; -0.012, 95% interval -0.019 to -0.003 season-frozen. Gradient boosting against M3: +0.07, 95% interval +0.04 to +0.11.
* Variance shares: team-season 34% and driver 5% for race finish; 34% and 4% for qualifying.
* Drivers: Lewis Hamilton (+1.3 places per race, adjusted interval +0.9 to +1.7) stay clear of zero.
* Circuits: slope spread within chance (p = 0.20); no relation to turns, length or street layout.
* Retirements: +0.27 places of shuffling per incident retirement (interval 0.17 to 0.37); associations only.

## 6. Conclusions that were dropped or weakened
* "Two drivers clearly fall short" (and the earlier list of four clear drivers): withdrawn; see the adjusted driver result above.
* "The car improves predictions" stays, but is supported by cross-validation, not by the single 2025 test season.
* "Chaos is the main route to a good result from a poor start": withdrawn.

## 7. Limitations that remain
No safety car, weather, tyre or lap-time data. Teammates are not identical. Lagged form does not capture in-season car development, so driver effects can absorb it. Circuit results rest on 5 to 15 races per circuit. 2025 is a frozen-specification evaluation, not a never-seen test set, on partly verified data. 2026 is provisional.
