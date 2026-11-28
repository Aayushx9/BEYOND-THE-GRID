# Data

Nothing in `raw/` or `verify/` is committed. `python src/run_all.py` downloads both. `processed/results.csv` (one row per driver per Grand Prix, 2014 to 2026) is committed for convenience and is rebuilt by `src/build_dataset.py`.

| Folder | Source | How |
|---|---|---|
| `raw/` | [F1DB](https://github.com/f1db/f1db) CSV release `v2026.21.0` (CC BY 4.0) | `python src/download_data.py` (pinned tag; `--tag latest` for newer, which changes results) |
| `verify/` | Original Ergast database CSV samples via [RaceOptiData](https://github.com/raceoptidata/Ergast_like-dumps), seasons up to 2024 | downloaded by `python src/verify_data.py` |

Verification status: 2014 to 2024 row-verified; 2025 and 2026 partly verified (see `../DATA_AUDIT.md`). The `provisional` column in `processed/results.csv` flags rows that are not row-verified (2025 and 2026).
