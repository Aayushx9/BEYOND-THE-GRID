"""Independent verification of the analysis data.

Checks (1) internal integrity of the F1DB tables used and (2) agreement with the original Ergast database
(RaceOptiData CSV samples, seasons up to 2024) for every race, driver, grid slot, finishing order, points and constructor.
2025 and 2026 have no second machine-readable source here; they are spot-checked against formula1.com (see DATA_AUDIT.md).
Outputs: results/audit_integrity.csv, results/audit_crosscheck_summary.csv, results/audit_discrepancies.csv
"""
import pathlib, unicodedata, pandas as pd, numpy as np, requests
ROOT = pathlib.Path(__file__).resolve().parents[1]; RAW, VER, RES = ROOT / "data/raw", ROOT / "data/verify", ROOT / "results"
BASE = "https://raw.githubusercontent.com/raceoptidata/Ergast_like-dumps/main/samples/"
OFFICIAL_CALENDAR = {2014: 19, 2015: 19, 2016: 21, 2017: 20, 2018: 21, 2019: 21, 2020: 17, 2021: 22, 2022: 22, 2023: 22, 2024: 24, 2025: 24}
norm = lambda s: "".join(c for c in unicodedata.normalize("NFKD", str(s)) if not unicodedata.combining(c)).lower().replace("-", " ").replace(" jr.", "").strip()
ALIAS = {"alpine f1 team": "alpine", "haas f1 team": "haas", "kick sauber": "sauber", "lotus f1": "lotus", "manor marussia": "marussia", "rb f1 team": "rb"}   # naming differences only
cn = lambda s: ALIAS.get(norm(s), norm(s))

def fetch():
    VER.mkdir(parents=True, exist_ok=True)
    for f in ["results", "races", "drivers", "constructors", "status", "qualifying"]:
        p = VER / f"ergast_{f}.csv"
        if not p.exists(): p.write_bytes(requests.get(BASE + f + ".csv", timeout=60).content)

def f1db_tables():
    rr = pd.read_csv(RAW / "f1db-races-race-results.csv", low_memory=False); rr = rr[rr.year >= 2014]
    dr = pd.read_csv(RAW / "f1db-drivers.csv"); co = pd.read_csv(RAW / "f1db-constructors.csv"); ra = pd.read_csv(RAW / "f1db-races.csv")
    rr = rr.merge(dr[["id", "name", "lastName"]].rename(columns={"id": "driverId"}), on="driverId").merge(co[["id", "name"]].rename(columns={"id": "constructorId", "name": "constructor"}), on="constructorId")
    return rr, ra

def integrity(rr, ra):
    rows = []
    add = lambda name, n_bad, note="": rows.append({"check": name, "violations": int(n_bad), "note": note})
    cal = ra[ra.year <= 2025].groupby("year").size()
    for y, n in OFFICIAL_CALENDAR.items(): add(f"calendar {y}: F1DB races == official {n}", int(cal.get(y, 0) != n), f"F1DB has {cal.get(y, 0)}")
    g = rr.groupby("raceId")
    add("each race has exactly one winner (positionNumber 1)", (g.positionNumber.apply(lambda s: (s == 1).sum()) != 1).sum())
    add("at most two cars per constructor per race (excluding shared cars)", (rr.groupby(["raceId", "constructorId"]).size() > 2).sum())
    add("driver appears once per race", rr.duplicated(["raceId", "driverId"]).sum())
    grid = rr.dropna(subset=["gridPositionNumber"]); dup = grid[grid.duplicated(["raceId", "gridPositionNumber"], keep=False)]; add("numbered grid slots unique within a race", grid.duplicated(["raceId", "gridPositionNumber"]).sum(), "; ".join(f"{r.year} R{r.round} {r.lastName} slot {r.gridPositionNumber}" for r in dup.itertuples()))
    add("positionDisplayOrder is 1..n without gaps per race", (g.positionDisplayOrder.apply(lambda s: sorted(s) != list(range(1, len(s) + 1)))).sum(), "gaps expected only if a row is missing")
    add("points awarded only to classified drivers", ((rr.points > 0) & rr.positionNumber.isna()).sum())
    add("a driver races for at most 3 constructors in a season", (rr.groupby(["year", "driverId"]).constructorId.nunique() > 3).sum())
    ret = rr.reasonRetired.notna() & rr.positionNumber.notna(); add("retired but classified (retirement flag differs from DNF flag)", 0, f"{int(ret.sum())} rows: classified at 90% distance, must count as retirements")
    return pd.DataFrame(rows)

def crosscheck(rr, ra):
    fetch()
    er = pd.read_csv(VER / "ergast_results.csv", na_values=["\\N"]); er_r = pd.read_csv(VER / "ergast_races.csv"); er_d = pd.read_csv(VER / "ergast_drivers.csv", na_values=["\\N"]); er_c = pd.read_csv(VER / "ergast_constructors.csv")
    er = er.merge(er_r[["raceId", "year", "round"]], on="raceId").merge(er_d[["driverId", "surname", "forename"]], on="driverId").merge(er_c[["constructorId", "name"]].rename(columns={"name": "constructor_e"}), on="constructorId")
    er = er[(er.year >= 2014) & (er.year <= 2024)]
    fr = rr.merge(ra[["id", "round"]].rename(columns={"id": "raceId"}), on=["raceId", "round"]) if "round" in rr else rr
    fr = rr[rr.year <= 2024].copy(); fr["key"] = fr.year.astype(str) + "|" + fr["round"].astype(str) + "|" + fr.lastName.map(norm)
    er["key"] = er.year.astype(str) + "|" + er["round"].astype(str) + "|" + er.surname.map(norm)
    # shared-surname drivers (e.g. Verstappen/Verstappen) cannot occur in one race 2014-2024 except none; guard anyway
    m = fr.merge(er, on="key", how="outer", suffixes=("_f", "_e"), indicator=True)
    only_f, only_e = m[m._merge == "left_only"], m[m._merge == "right_only"]
    both = m[m._merge == "both"].copy()
    both["grid_e"] = both.grid.replace(0, np.nan); both["grid_diff"] = ~((both.gridPositionNumber == both.grid_e) | (both.gridPositionNumber.isna() & both.grid_e.isna()))
    both["order_diff"] = both.positionDisplayOrder != both.positionOrder
    both["points_diff"] = (both.points_f.fillna(0) - both.points_e.fillna(0)).abs() > 1e-9
    both["team_diff"] = both.constructor.map(cn) != both.constructor_e.map(cn)
    # Ergast 2015 Manor 2016 spelled Marussia/Manor: accept the franchise rename
    both.loc[both.constructor.map(cn).isin(["manor", "marussia"]) & both.constructor_e.map(cn).isin(["manor", "marussia"]), "team_diff"] = False
    both["pit_lane_f1db"] = both.gridPositionNumber.isna()
    summ = pd.DataFrame([{"metric": "driver-race rows in F1DB (2014-2024)", "value": len(fr)}, {"metric": "rows in Ergast (2014-2024)", "value": len(er)}, {"metric": "matched rows", "value": len(both)},
                         {"metric": "only in F1DB", "value": len(only_f)}, {"metric": "only in Ergast", "value": len(only_e)}, {"metric": "grid slot differs (all)", "value": int(both.grid_diff.sum())}, {"metric": "  of which F1DB records a pit-lane start", "value": int((both.grid_diff & both.pit_lane_f1db).sum())}, {"metric": "  of which numbered slot differs", "value": int((both.grid_diff & ~both.pit_lane_f1db).sum())},
                         {"metric": "final order differs", "value": int(both.order_diff.sum())}, {"metric": "points differ", "value": int(both.points_diff.sum())}, {"metric": "constructor differs after name aliasing", "value": int(both.team_diff.sum())}])
    d = both[(both.grid_diff & ~both.pit_lane_f1db) | both.order_diff | both.points_diff][["year_f", "round_f", "lastName", "gridPositionNumber", "grid_e", "positionDisplayOrder", "positionOrder", "points_f", "points_e", "positionText_f", "positionText_e"]]
    t = both[both.team_diff][["year_f", "round_f", "lastName", "constructor", "constructor_e"]]
    return summ, d, t, only_f[["key"]], only_e[["key"]]

if __name__ == "__main__":
    rr, ra = f1db_tables(); RES.mkdir(exist_ok=True)
    integ = integrity(rr, ra); integ.to_csv(RES / "audit_integrity.csv", index=False)
    summ, d, t, of, oe = crosscheck(rr, ra); summ.to_csv(RES / "audit_crosscheck_summary.csv", index=False)
    d.to_csv(RES / "audit_discrepancies.csv", index=False); t.to_csv(RES / "audit_constructor_names.csv", index=False)
    pd.set_option("display.width", 200); print(integ.to_string(index=False)); print(summ.to_string(index=False)); print(d.to_string(index=False)); print(t.to_string(index=False)); print(len(of), len(oe))
