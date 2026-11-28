"""Leakage-safe feature engineering.

Two information regimes (both use only information available before lights out):
  walk_forward  : current grid/qualifying + results of every strictly earlier race (including earlier races of the same season).
  season_frozen : current grid/qualifying + results of PREVIOUS SEASONS only. Form, driver history and circuit history are frozen
                  at their pre-season values, so nothing from the season being predicted enters them (strictest reading).
Franchise lineage (e.g. Toro Rosso -> AlphaTauri -> RB -> Racing Bulls) is used so team form carries across renames.
"""
import pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERIFIED_LAST_YEAR = 2024      # 2014-2024 row-verified against Ergast. 2025 (calendar and winners only) and 2026 (partly) are NOT row-verified:
                               # they are used only as labelled test years in Analysis A and never in descriptive analyses
QUALI_GAP_CAP = 7.0            # percent of pole lap (107% rule scale); 99th percentile of raw gaps is 16%
CIRCUIT_LABEL = {
    "Albert Park": "Melbourne", "Americas": "Austin", "Catalunya": "Barcelona", "Enzo e Dino Ferrari": "Imola",
    "Gilles Villeneuve": "Montreal", "Hermanos Rodríguez": "Mexico City", "José Carlos Pace": "Interlagos",
    "Marina Bay": "Singapore", "Red Bull Ring": "Spielberg", "Sirius": "Sochi", "Spa-Francorchamps": "Spa",
    "Yas Marina": "Abu Dhabi", "Hockenheimring": "Hockenheim", "İstanbul Park": "Istanbul", "Nürburgring": "Nurburgring",
    "Portimão": "Portimao", "Madring": "Madrid"}

def load(include_provisional=False):
    df = pd.read_csv(ROOT / "data" / "processed" / "results.csv", parse_dates=["date"])
    if not include_provisional: df = df[df.year <= VERIFIED_LAST_YEAR]
    df["points"] = df.points.fillna(0)
    df["circuit"] = df.circuit.replace(CIRCUIT_LABEL)
    df["race_label"] = df.year.astype(str) + " " + df.gp_name
    return df.sort_values(["date", "raceId", "grid_pos"]).reset_index(drop=True)

def add_features(df, regime="walk_forward"):
    assert regime in ("walk_forward", "season_frozen")
    df = df.copy()
    df["finish_pct"] = df.finish_pos / df.field_size
    df["grid_pct"] = df.grid_pos / df.field_size
    df["gain"] = df.grid_pos - df.finish_pos            # positive = moved forward
    df["gain_pct"] = df.gain / df.field_size

    df["quali_gap_raw"] = df.quali_gap_pct.clip(upper=QUALI_GAP_CAP)       # NaN kept (used for teammate comparisons)
    # Qualifying pace is known before the race. A missing gap means no representative lap: use the cap.
    df["quali_gap_pct"] = df.quali_gap_pct.fillna(QUALI_GAP_CAP).clip(upper=QUALI_GAP_CAP)
    df["team_quali_now"] = df.groupby(["raceId", "constructorId"]).quali_gap_pct.transform("mean")
    df["quali_edge_vs_team"] = df.quali_gap_pct - df.team_quali_now

    # Franchise form from previous races only (rolling over the last 8 / 20 races, shifted by one)
    t = (df.groupby(["franchise", "raceId", "date"])
           .agg(t_fin=("finish_pct", "mean"), t_q=("quali_gap_pct", "mean"), t_mech=("mech_retired", "mean"))
           .reset_index().sort_values("date"))
    for col, w, name in [("t_fin", 8, "team_form"), ("t_q", 8, "team_quali_form"), ("t_mech", 20, "team_mech_rate")]:
        t[name] = t.groupby("franchise", group_keys=False)[col].apply(lambda s: s.shift(1).rolling(w, min_periods=1).mean())
    df = df.merge(t[["franchise", "raceId", "team_form", "team_quali_form", "team_mech_rate"]], on=["franchise", "raceId"], how="left")
    df["team_form"] = df.team_form.fillna(0.5)                       # fixed priors for an entry with no history
    df["team_quali_form"] = df.team_quali_form.fillna(df.team_quali_now)
    df["team_mech_rate"] = df.team_mech_rate.fillna(0.10)

    # Driver's shrunk average of past position gains (pseudo-count 10 races)
    df = df.sort_values(["date", "raceId", "grid_pos"])
    g = df.groupby("driverId")
    past_sum = g.gain_pct.transform(lambda s: s.shift(1).expanding().sum()).fillna(0)
    df["driver_gain_prior"] = past_sum / (g.cumcount() + 10)

    # Circuit overtaking level from earlier races at the same circuit (shrunk toward all earlier races)
    race_tbl = (df.assign(abs_gain=df.gain_pct.abs()).groupby(["raceId", "circuitId", "date"], sort=False)
                  .abs_gain.mean().reset_index().sort_values("date"))
    race_tbl["year"] = race_tbl.date.dt.year
    race_tbl["global_prior"] = race_tbl.abs_gain.shift(1).expanding().mean().fillna(0.0)
    if regime == "season_frozen":      # shrinkage target uses previous seasons only
        yr_mean = {y: race_tbl[race_tbl.year < y].abs_gain.mean() for y in race_tbl.year.unique()}
        race_tbl["global_prior"] = race_tbl.year.map(yr_mean).fillna(0.0)
    prior, hist = {}, {}
    for r in race_tbl.itertuples():
        s, n = hist.get(r.circuitId, (0.0, 0))
        prior[r.raceId] = (s + 2 * r.global_prior) / (n + 2)
        hist[r.circuitId] = (s + r.abs_gain, n + 1)
    df["circuit_move_prior"] = df.raceId.map(prior)

    if regime == "season_frozen":      # keep only the pre-season value (first race of the season) for every entity
        df = df.sort_values(["date", "raceId", "grid_pos"])
        for col, keys in [("team_form", ["franchise", "year"]), ("team_quali_form", ["franchise", "year"]), ("team_mech_rate", ["franchise", "year"]),
                          ("driver_gain_prior", ["driverId", "year"]), ("circuit_move_prior", ["circuitId", "year"])]:
            df[col] = df.groupby(keys)[col].transform("first")
    df["street"] = (df.circuitType == "STREET").astype(int)
    df["grid_x_move"] = df.grid_pos * df.circuit_move_prior
    return df.sort_values(["date", "raceId", "grid_pos"]).reset_index(drop=True)

FEATURE_SETS = {
    "M1 grid only": ["grid_pos"],
    "M2 + qualifying pace": ["grid_pos", "quali_gap_pct", "grid_penalty", "pit_lane_start"],
    "M3 + machinery": ["grid_pos", "quali_gap_pct", "grid_penalty", "pit_lane_start",
                       "team_quali_now", "team_form", "team_quali_form", "team_mech_rate"],
    "M4 + driver & circuit": ["grid_pos", "quali_gap_pct", "grid_penalty", "pit_lane_start",
                              "team_quali_now", "team_form", "team_quali_form", "team_mech_rate",
                              "driver_gain_prior", "circuit_move_prior", "street", "grid_x_move"],
}

if __name__ == "__main__":
    d = add_features(load(True)); print(d.shape, d.isna().sum()[d.isna().sum() > 0].to_dict())
