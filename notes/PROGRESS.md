# PROGRESS (audit and rebuild) : COMPLETE except items under "Outstanding"

## Completed
- [x] 1. Independent cross-check of F1DB vs original Ergast (2014-2024): src/verify_data.py, results/audit_*.csv
- [x] 2. Integrity checks, calendar check, 2026 spot verification (Singapore full; 11 of 21 winners)
- [x] 3. Audit of code, notebook, site and deck text: DATA_AUDIT.md (16 findings)
- [x] 4. Features fixed: retirement definition, franchise lineage, no all-data fills, regimes walk_forward and season_frozen; tests/test_no_leakage.py passes for both
- [x] 5. Analysis A rebuilt: identical observations, B0/B1 baselines, RMSE/MAE/Spearman/R2/top-10, paired bootstrap, CV 2017-2024, final test 2025, 2026 supplementary
- [x] 6. B, C, D rebuilt on verified 2014-2025 only; unsupported claims removed
- [x] 7. Figures, website (docs/index.html, data.js), deck (7 slides, slide 1 Singapore 2026 cover kept), script (789 words) regenerated from results
- [x] 8. README, DATA_AUDIT.md, notebook (executed, 0 errors), run_all.py end to end, zip packaged

## Outstanding / remaining uncertainty
- 2026: only Singapore fully verified; 10 of 21 winners and all other 2026 rows unverified. Excluded from historical analyses.
- 2025: verified by calendar and winners only, not row by row (no second machine-readable source).
- 2025 final test is a frozen-spec test (2025/2026 were seen in earlier iterations).
- Website only smoke-tested in jsdom (no browser available); open docs/index.html to check layout.
- Deck PDF is a LibreOffice render; native fonts (Arial Narrow) may differ in PowerPoint.

## Second QC pass (completed)
- [x] Verification status made explicit everywhere: 2014-2024 row-verified; 2025 partly verified (calendar + winners); 2026 partly verified (Singapore + 11 of 21 winners)
- [x] No second machine-readable source for 2025, so 2025-dependent results are labelled provisional; teammate, circuit, retirement AND driver-residual analyses regenerated on 2014-2024 only (228 races, 4,581 starts). 2025 kept only as the labelled final test of Analysis A
- [x] 2025 stated as a frozen-specification evaluation, not a never-seen test set (README, DATA_AUDIT, site, deck, script, notebook, code docstrings)
- [x] Slide 1: RET (retired, classified) vs NC (not classified); Singapore 2026 data and driver names unchanged
- [x] Slide 4: signed interval shown (-0.32 to -0.18)
- [x] Stray literal-brace directories deleted
- [x] Hardcoded claims made data-driven (circuit correlations, specialists, driver lists); numbers changed because 2025 left the descriptive analyses (e.g. only Hamilton clear after adjustment, circuit slope p = 0.20)
- [x] Regenerated notebook (0 errors), website data/page, deck, PDF, README, DATA_AUDIT; leakage tests pass (both regimes)

## Outstanding
- 2025 and 2026 remain not row-verified; 2025 final-test results are provisional.
- Website only smoke-tested in jsdom (no browser available).

## Publication prep (completed)
- [x] Removed superseded artifacts (original deck backup, unused fig09), caches, stray directories; moved this log to notes/
- [x] Deck build made portable (local apply_theme.js with Apache 2.0 notice, presentation/package.json)
- [x] .gitignore, data/README.md, requirements-lock.txt, tests/check_links.py added; README rewritten (verification table, install, reproduction, Pages)
- [x] Clean-room run in a fresh copy reproduced all 54 compared result, figure, site and doc files byte for byte; leakage tests and link check pass
- Placeholders left for the owner: GitHub username in README links, repository creation, Pages setup
