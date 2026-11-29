# BEYOND THE GRID
### What actually decides a Formula 1 race: the driver, the team, the circuit, or chance?

A STAT 5600 statistical learning project on 228 Grand Prix (2014 to 2024). It separates what the starting grid explains from what team context, drivers and circuits add, and it is explicit about what the data cannot show.

**Live website:** https://aayushx9.github.io/BEYOND-THE-GRID/

## Website preview
> **Screenshot placeholder.** No screenshot has been captured yet. After deploying, take a screenshot of the live site, save it as `docs/images/website-preview.png`, and then replace this note with a Markdown image that points to that file.

## Overview
Formula 1 commentary tends to credit drivers for results. This project asks how much of a finishing position is actually explained by where a driver starts, by the team they drive for in that season, by the circuit, and by what goes wrong during the race, and how much is left over as noise.

It is built as a careful statistical study, not a leaderboard: models are validated season by season so they never see the future, every comparison is reported with uncertainty, and the data was audited against an independent source before any conclusion was drawn. Where the evidence is thin, the project says so.

## Four investigations
1. **Expected vs actual.** How well does the grid predict the finish, and who beats the expectation?
2. **Driver vs team context.** Teammate comparisons and variance components (the team-season component includes more than the car).
3. **Circuit characteristics.** Which circuits reward qualifying, and are circuit personalities real?
4. **Race unpredictability.** How do retirements change outcomes? (Safety cars and weather are not in the data, so they are not analysed.)

Strategy and pit stops (optional analysis E) were not pursued.

## Key findings
All numbers are generated from `results/`.
* **Grid.** It explains 39% of finishing-position variance; pole converts to a win 53% of the time.
* **Team machinery and historical form improve predictions.** Cross-validated RMSE (2017 to 2024): B0 5.00, B1 5.74, M1 4.51, M2 4.48, M3 4.26. M3 against M1: -0.25, 95% interval -0.32 to -0.18. In the strict season-frozen regime: -0.20, 95% interval -0.26 to -0.15. On the 2025 final test alone (frozen-specification, partly verified): -0.09, 95% interval -0.24 to +0.05 (MAE -0.12, 95% interval -0.21 to -0.02), the same direction but too noisy to confirm by itself.
* **Driver and circuit history add practically nothing.** M4 against M3: -0.002, 95% interval -0.004 to +0.000 (walk-forward). Gradient boosting against M3: +0.07, 95% interval +0.04 to +0.11.
* **Team-season context matters more than the driver.** The team-season component explains 34% of race-finish variance and the driver 5%; in qualifying 34% and 4%. The team-season component bundles everything shared by a team within a season (car performance, power unit, reliability, development, strategy and team organisation), so it is not a measure of physical car performance alone.
* **Few clear over- and underperformers.** After adjusting for 21 comparisons: Lewis Hamilton (+1.3 places per race, adjusted interval +0.9 to +1.7) stays clear of zero. Unadjusted: over Lewis Hamilton (+1.3), Max Verstappen (+1.1), Lando Norris (+0.6), Pierre Gasly (+0.3); under Valtteri Bottas (-0.5).
* **Circuits.** Grid-to-finish slopes run from 0.50 (Austin) to 0.74 (Shanghai) but the spread is within chance (p = 0.20). A small excess of driver-circuit effects remains (88 pairs against about 76 by chance), without any reliable individual specialist.
* **Retirements.** Each incident retirement is associated with 0.27 places of extra shuffling (interval 0.17 to 0.37) and 2.0 more points for cars from the back half (year fixed effects). Associations only.

## Explore the project
* **Interactive website:** https://aayushx9.github.io/BEYOND-THE-GRID/
* **Presentation:** [`presentation/BEYOND_THE_GRID.pptx`](presentation/BEYOND_THE_GRID.pptx), PDF [`presentation/BEYOND_THE_GRID.pdf`](presentation/BEYOND_THE_GRID.pdf), speaker script [`presentation/script.md`](presentation/script.md)
* **Notebook:** [`notebooks/beyond_the_grid.ipynb`](notebooks/beyond_the_grid.ipynb)
* **Data audit** (what was wrong, what was fixed, what remains unverified): [`DATA_AUDIT.md`](DATA_AUDIT.md), with the task log in [`notes/PROGRESS.md`](notes/PROGRESS.md)

## Methodology and modeling
* Baselines: B0 (finish = grid) and B1 (training mean). Models: M1 grid; M2 + qualifying pace; M3 + franchise form and reliability; M4 + driver and circuit history; ridge and gradient boosting on M4 features.
* Features use only information available before the race: the current grid and qualifying, plus results of earlier races. Constructor form follows the franchise across renames.
* Validation: expanding window by season, test seasons 2017 to 2024; 2025 final test; 2026 supplementary. **The 2025 test is a frozen-specification evaluation, not a never-seen test set**: its results were observed in earlier project iterations, and its rows are only partly verified. Every model is scored on identical observations. Metrics: RMSE, MAE, per-race Spearman, R-squared against the training mean, top-10 precision; paired race-cluster bootstrap for differences.
* Two information regimes: walk-forward (all earlier races) and season-frozen (previous seasons only). `tests/test_no_leakage.py` checks both.
* Driver effects: M3 residuals (by design, M4 contains driver history), season-cluster bootstrap, Bonferroni adjustment, mixed-model shrinkage.
* Teammates and variance: crossed random-effects model (team-season, driver, noise).
* Circuits: permutation tests, within-season permutation null for specialists. Retirements: regression with robust errors and year fixed effects.

## Data, verification and limitations
* **Source:** [F1DB](https://github.com/f1db/f1db) (CC BY 4.0), release `v2026.21.0`, downloaded by `src/download_data.py`.
* **Historical (descriptive) analysis:** row-verified seasons 2014 to 2024, 4,581 driver starts, 228 races, 59 drivers, 21 constructors, 32 circuits. Sprint races excluded.
* **Verification:** 2014 to 2024 matched row by row with the original Ergast database (4,626 rows; points and constructors identical). Calendars match official counts through 2025. **2025 is only partly verified** (calendar and race winners, not row by row), so it is excluded from all descriptive analyses (teammates, circuits, retirements, driver residuals) and appears only as the final test year of the model comparison. See `DATA_AUDIT.md`.
* **2026 is provisional.** It is only partly verified (Singapore fully, 11 of 21 winners), so it is used only as a labelled supplementary test and for the cover chart of the deck (Singapore GP, checked against formula1.com; RET = retired but classified, NC = not classified).
* **Cleaning:** 47 non-starters and disqualified drivers removed and finishing order re-ranked; pit-lane starters placed behind the grid; qualifying gaps capped at 7%; late retirements that were still classified (97) count as retirements; constructors are linked across renames.
* **Limitations:** no safety car, weather, tyre or lap-time data.

### Verification status (read before citing any number)
| Seasons | Status | How it is used |
|---|---|---|
| **2014 to 2024** | **Row-verified**: every driver-race row matched against the original Ergast database (points and constructors identical; small, documented differences in grid slots and retiree order). | All descriptive analyses (teammates, circuits, retirements, driver residuals) and model training and cross-validation. |
| **2025** | **Partly verified**: official calendar and race winners only, not row by row (no second machine-readable source was available). | Only as the final test year of the model comparison. That test is a **frozen-specification evaluation, not a never-seen test set**, because its results were observed in earlier project iterations. Results that depend on 2025 are provisional. |
| **2026** | **Partly verified**: Singapore GP fully checked against formula1.com; winners confirmed for 11 of 21 races. | Only as a labelled supplementary test and for the cover chart of the deck. |

Details, evidence and the full list of corrected errors are in [`DATA_AUDIT.md`](DATA_AUDIT.md).

## Repository structure
```
BEYOND-THE-GRID/
├── README.md  DATA_AUDIT.md  LICENSE  requirements.txt  requirements-lock.txt
├── data/            README.md (download instructions); processed/results.csv; raw/ and verify/ are git-ignored and downloaded
├── src/             pipeline: download, verify, clean, features, analyses A to D, figures, site, reports; run_all.py
├── tests/           test_no_leakage.py, check_links.py
├── notebooks/       beyond_the_grid.ipynb (executed)
├── results/         CSV and JSON outputs of every analysis, including audit_*.csv
├── figures/         PNG figures
├── presentation/    BEYOND_THE_GRID.pptx and .pdf, script.md, build_deck.js and its inputs
├── docs/            GitHub Pages site (index.html, data.js, .nojekyll)
├── notes/           PROGRESS.md (task log)
└── .github/workflows/pages.yml
```

## Installation
Python 3.10 or newer (tested with 3.12; exact tested versions are in `requirements-lock.txt`).
```bash
git clone https://github.com/Aayushx9/BEYOND-THE-GRID.git
cd BEYOND-THE-GRID
python -m venv .venv && source .venv/bin/activate      # Windows: .venv/Scripts/activate
pip install -r requirements.txt
```

## Full reproduction
```bash
python src/run_all.py                 # 1. downloads F1DB (pinned release) and the Ergast verification sample,
                                      # 2. cleans data, runs all analyses and audits, 3. writes figures, docs/index.html,
                                      #    results/*.csv|json, DATA_AUDIT.md, README.md, presentation/script.md
python tests/test_no_leakage.py       # leakage tests (both information regimes)
python tests/check_links.py           # checks relative links and referenced files
```
Add `--skip-download` to reuse `data/raw/` and `data/verify/`. Runs are seeded and reproduce the committed `results/` files. `run_all.py` regenerates `README.md` from the results using `src/build_readme.py`, which overwrites this hand-edited version, so edit that script as well if you want changes to persist.

**Notebook** (requires `jupyter` or `nbclient`): open `notebooks/beyond_the_grid.ipynb` after the pipeline has run, or re-execute it with `jupyter nbconvert --to notebook --execute --inplace notebooks/beyond_the_grid.ipynb` from the `notebooks/` folder.

**Slide deck** (Node 18 or newer; LibreOffice only for the PDF):
```bash
python presentation/build_cover_data.py        # verifies the Singapore 2026 cover data against F1DB
cd presentation && npm install && node build_deck.js
soffice --headless --convert-to pdf BEYOND_THE_GRID.pptx
```
`presentation/apply_theme.js` is a helper copied unchanged from the Anthropic pptx skill (Apache 2.0, licence text alongside).

**Website** (static, in `docs/`; charts load Plotly and fonts from CDNs, data from `docs/data.js`). Preview locally with `python -m http.server -d docs 8000`. To publish: Settings, Pages, Source **GitHub Actions** (workflow `.github/workflows/pages.yml` publishes `docs/`), or **Deploy from a branch**, `main`, folder `/docs`.

## License and credits
Code is MIT licensed (the bundled `apply_theme.js` is Apache 2.0). Data: F1DB (CC BY 4.0); verification against the Ergast database via RaceOptiData samples. This is an independent student project and is not affiliated with Formula 1, the FIA or any team; names are used for identification only.
