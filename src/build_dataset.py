"""Clean F1DB tables into one analysis table: one row per driver per Grand Prix.

Scope: main Grand Prix races 2014-2026 (hybrid power-unit era, consistent
points system and qualifying format). Sprint races are excluded.
Output: data/processed/results.csv
"""
import pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
FIRST_YEAR = 2014

# Retirement reasons are split into contact/accident, mechanical failure, and other (never forced into either class)
INCIDENT = {"Collision", "Collision damage", "Accident", "Accident damage", "Spun off", "Damage", "Debris", "Accident on formation lap", "Fatal accident"}
OTHER = {"Puncture", "Puncture damage", "Tyre", "Tyre shortage", "Withdrew", "Unwell", "Retirement", "Pit stop issue", "Loose wheel", "Broken seat", "Safety switch"}
# Franchise lineage so that form carries across renames (documented in DATA_AUDIT.md)
FRANCHISE = {"marussia": "marussia-manor", "manor": "marussia-manor", "lotus-f1": "lotus-renault-alpine", "renault": "lotus-renault-alpine", "alpine": "lotus-renault-alpine",
             "sauber": "sauber-audi", "alfa-romeo": "sauber-audi", "kick-sauber": "sauber-audi", "audi": "sauber-audi",
             "force-india": "force-india-aston-martin", "racing-point": "force-india-aston-martin", "aston-martin": "force-india-aston-martin",
             "toro-rosso": "toro-rosso-racing-bulls", "alphatauri": "toro-rosso-racing-bulls", "rb": "toro-rosso-racing-bulls", "racing-bulls": "toro-rosso-racing-bulls"}

def parse_best_quali(df):
    """Best qualifying lap in ms (Q3, else Q2, else Q1, else session time)."""
    cols = ["q3Millis", "q2Millis", "q1Millis", "timeMillis"]
    return df[cols].bfill(axis=1).iloc[:, 0]

def build():
    rr = pd.read_csv(RAW / "f1db-races-race-results.csv", low_memory=False)
    races = pd.read_csv(RAW / "f1db-races.csv", low_memory=False)
    grid = pd.read_csv(RAW / "f1db-races-starting-grid-positions.csv", low_memory=False)
    qual = pd.read_csv(RAW / "f1db-races-qualifying-results.csv", low_memory=False)
    circ = pd.read_csv(RAW / "f1db-circuits.csv")
    gps = pd.read_csv(RAW / "f1db-grands-prix.csv")
    drv = pd.read_csv(RAW / "f1db-drivers.csv")
    con = pd.read_csv(RAW / "f1db-constructors.csv")

    rr = rr[rr.year >= FIRST_YEAR].copy()
    n_raw = len(rr)
    # Keep drivers who actually started and were not disqualified
    rr = rr[~rr.positionText.isin(["DNS", "DNP", "DSQ", "EX", "DNQ"])].copy()
    n_removed = n_raw - len(rr)

    # Final order: classified drivers first, then retirements by laps completed (F1DB display order)
    rr = rr.sort_values(["raceId", "positionDisplayOrder"])
    rr["finish_pos"] = rr.groupby("raceId").cumcount() + 1
    rr["dnf"] = rr.positionNumber.isna().astype(int)

    # Qualifying best lap and gap to pole, in percent
    q = qual[["raceId", "driverId", "q1Millis", "q2Millis", "q3Millis", "timeMillis", "positionNumber"]].copy()
    q["best_ms"] = parse_best_quali(q)
    q = q.rename(columns={"positionNumber": "quali_pos"})
    q["pole_ms"] = q.groupby("raceId").best_ms.transform("min")
    q["quali_gap_pct"] = (q.best_ms / q.pole_ms - 1) * 100
    rr = rr.merge(q[["raceId", "driverId", "best_ms", "quali_pos", "quali_gap_pct"]], on=["raceId", "driverId"], how="left")

    # Grid penalties
    g = grid[["raceId", "driverId", "gridPenaltyPositions"]].rename(columns={"gridPenaltyPositions": "grid_penalty"})
    rr = rr.merge(g, on=["raceId", "driverId"], how="left")
    rr["grid_penalty"] = pd.to_numeric(rr.grid_penalty, errors="coerce").fillna(0)

    # Effective grid slot: numbered slots first, pit-lane starters behind them in qualifying order
    rr["pit_lane_start"] = rr.gridPositionNumber.isna().astype(int)
    key = rr.gridPositionNumber.fillna(100 + rr.quali_pos.fillna(50))
    rr["grid_pos"] = key.groupby(rr.raceId).rank(method="first").astype(int)
    rr["field_size"] = rr.groupby("raceId").driverId.transform("size")

    # A retirement is any driver with a retirement reason OR not classified. (Drivers retiring late are still classified,
    # so "not classified" alone undercounts retirements.)
    rr["retired"] = (rr.reasonRetired.notna() | rr.positionNumber.isna()).astype(int)
    rr["incident_retired"] = (rr.retired.eq(1) & rr.reasonRetired.isin(INCIDENT)).astype(int)
    rr["other_retired"] = (rr.retired.eq(1) & (rr.reasonRetired.isin(OTHER) | rr.reasonRetired.isna())).astype(int)
    rr["mech_retired"] = (rr.retired - rr.incident_retired - rr.other_retired).astype(int)
    rr["franchise"] = rr.constructorId.map(lambda c: FRANCHISE.get(c, c))
    rr["provisional"] = (rr.year > 2024).astype(int)    # not row-verified
    rr["pit_stops"] = pd.to_numeric(rr.pitStops, errors="coerce")

    rc = races[["id", "date", "grandPrixId", "circuitId", "circuitType", "courseLength", "turns", "laps"]].rename(
        columns={"id": "raceId", "laps": "race_laps", "courseLength": "course_km"})
    rr = rr.merge(rc, on="raceId", how="left")
    rr = rr.merge(circ[["id", "name"]].rename(columns={"id": "circuitId", "name": "circuit"}), on="circuitId", how="left")
    rr = rr.merge(drv[["id", "name", "abbreviation"]].rename(columns={"id": "driverId", "name": "driver", "abbreviation": "code"}), on="driverId", how="left")
    rr = rr.merge(con[["id", "name"]].rename(columns={"id": "constructorId", "name": "constructor"}), on="constructorId", how="left")
    rr = rr.merge(gps[["id", "name"]].rename(columns={"id": "grandPrixId", "name": "gp_name"}), on="grandPrixId", how="left")
    rr["date"] = pd.to_datetime(rr.date)

    cols = ["raceId", "year", "round", "date", "grandPrixId", "gp_name", "circuitId", "circuit", "circuitType", "course_km", "turns",
            "race_laps", "driverId", "driver", "code", "constructorId", "constructor", "franchise", "grid_pos", "finish_pos",
            "quali_pos", "quali_gap_pct", "grid_penalty", "pit_lane_start", "dnf", "retired", "incident_retired", "mech_retired", "other_retired", "provisional",
            "reasonRetired", "points", "pit_stops", "field_size"]
    out = rr[cols].sort_values(["date", "raceId", "finish_pos"]).reset_index(drop=True)
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / "results.csv", index=False)
    print(f"{len(out)} driver-race rows | {out.raceId.nunique()} races | {out.year.min()}-{out.year.max()} "
          f"| removed {n_removed} non-starters/DSQ | missing quali gap {out.quali_gap_pct.isna().sum()}")
    return out

if __name__ == "__main__":
    build()
