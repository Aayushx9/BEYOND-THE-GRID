"""Leakage checks. Scramble outcomes (finish, retirements, points) from 2024 onward, keep grid/qualifying/team identity, then verify:
 1. walk_forward: features of every race before 2024 are unchanged, and the first scrambled race's features do not depend on its own result.
 2. season_frozen: features of ALL 2024 races are unchanged (nothing from the test season enters), as are all earlier races."""
import sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from features import load, add_features, FEATURE_SETS

OUTCOME_FEATS = sorted({c for fs in FEATURE_SETS.values() for c in fs} - {"grid_pos", "quali_gap_pct", "grid_penalty", "pit_lane_start", "team_quali_now", "street"})

def scrambled(base, start_year, end_year=9999):
    p, rng = base.copy(), np.random.default_rng(0)
    m = (p.year >= start_year) & (p.year <= end_year)
    p.loc[m, "finish_pos"] = rng.integers(1, 21, m.sum())
    p.loc[m, ["dnf", "retired", "incident_retired", "mech_retired", "other_retired"]] = rng.integers(0, 2, (m.sum(), 5))
    p.loc[m, "points"] = rng.integers(0, 25, m.sum())
    return p

def test_walk_forward():
    base = load(True); a, b = add_features(base), add_features(scrambled(base, 2024))
    cut = base[base.year == 2024].date.min(); early = a.date < cut
    assert np.allclose(a.loc[early, OUTCOME_FEATS], b.loc[early, OUTCOME_FEATS]), "walk_forward: early features changed"
    m = a.raceId == a[a.date >= cut].raceId.iloc[0]
    assert np.allclose(a.loc[m, OUTCOME_FEATS], b.loc[m, OUTCOME_FEATS]), "walk_forward: a race's features depend on its own result"

def test_season_frozen():
    base = load(True); a, b = add_features(base, "season_frozen"), add_features(scrambled(base, 2024, 2024), "season_frozen")
    m = a.year <= 2024
    assert np.allclose(a.loc[m, OUTCOME_FEATS], b.loc[m, OUTCOME_FEATS]), "season_frozen: test-season results leaked into 2024 features"

if __name__ == "__main__":
    test_walk_forward(); test_season_frozen(); print("leakage tests passed")
