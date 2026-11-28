"""Data for the Slide 1 dumbbell chart: Singapore Grand Prix 2026 (round 17).

OFFICIAL holds the starting grid and race classification transcribed from formula1.com (retrieved 2026-11-23):
  https://www.formula1.com/en/results/2026/races/1296/singapore/starting-grid
  https://www.formula1.com/en/results/2026/races/1296/singapore/race-result
The script cross-checks every driver against the F1DB table used in the analysis and stops on any mismatch.
"""
import json, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RACE_ID = 1166
# surname, team, official grid slot, official race position, status
OFFICIAL = [
    ("Verstappen", "Red Bull Racing", 1, 1, ""), ("Leclerc", "Ferrari", 2, 2, ""), ("Antonelli", "Mercedes", 4, 3, ""),
    ("Norris", "McLaren", 5, 4, ""), ("Piastri", "McLaren", 6, 5, ""), ("Hamilton", "Ferrari", 3, 6, ""),
    ("Lawson", "Racing Bulls", 8, 7, ""), ("Hulkenberg", "Audi", 10, 8, ""), ("Russell", "Mercedes", 19, 9, "grid penalty"),
    ("Hadjar", "Red Bull Racing", 22, 10, "pit lane"), ("Gasly", "Alpine", 7, 11, ""), ("Bearman", "Haas F1 Team", 11, 12, ""),
    ("Ocon", "Haas F1 Team", 12, 13, ""), ("Sainz", "Williams", 13, 14, ""), ("Lindblad", "Racing Bulls", 9, 15, ""),
    ("Alonso", "Aston Martin", 20, 16, "pit lane"), ("Perez", "Cadillac", 17, 17, ""),
    ("Albon", "Williams", 16, 18, "RET"),            # retired on lap 59 but classified 18th (RET); NC = not classified
    ("Bottas", "Cadillac", 18, 19, ""),
    ("Stroll", "Aston Martin", 21, 20, "NC"), ("Colapinto", "Alpine", 15, 21, "NC"), ("Bortoleto", "Audi", 14, 22, "NC"),  # not classified, ordered by laps (36, 29, 7)
]
FIX = {"Hülkenberg": "Hulkenberg", "Pérez": "Perez", "Carlos Sainz Jr.": "Sainz", "Alexander Albon": "Albon"}

def main():
    rr = pd.read_csv(ROOT / "data/raw/f1db-races-race-results.csv", low_memory=False)
    dr = pd.read_csv(ROOT / "data/raw/f1db-drivers.csv").set_index("id")
    g = rr[rr.raceId == RACE_ID].copy()
    g["surname"] = g.driverId.map(dr.name).map(lambda n: FIX.get(n, n.split()[-1].replace("ü", "u").replace("é", "e")))
    g = g.sort_values("positionDisplayOrder"); g["finish"] = range(1, len(g) + 1)
    g["grid"] = g.gridPositionNumber.fillna(0)
    pit = g[g.gridPositionNumber.isna()]
    # pit-lane starters take the slots behind the numbered grid, in the official order (Alonso 20, Stroll 21, Hadjar 22)
    order = {"Alonso": 20, "Stroll": 21, "Hadjar": 22}
    for i in pit.index: g.loc[i, "grid"] = order[g.loc[i, "surname"]]
    f1db = {r.surname: (int(r.grid), int(r.finish)) for r in g.itertuples()}
    assert len(f1db) == 22 == len(OFFICIAL)
    for sn, team, grid, fin, st in OFFICIAL:
        assert f1db[sn] == (grid, fin), (sn, f1db[sn], grid, fin)
    assert sorted(o[2] for o in OFFICIAL) == list(range(1, 23)) and sorted(o[3] for o in OFFICIAL) == list(range(1, 23))
    out = {"race": "Singapore Grand Prix", "season": 2026, "round": 17, "circuit": "Marina Bay Street Circuit",
           "rows": [dict(surname=a, team=b, grid=c, finish=d, status=e) for a, b, c, d, e in OFFICIAL]}
    json.dump(out, open(ROOT / "presentation/cover_data.json", "w"), indent=1)
    print("verified 22 drivers against F1DB; wrote cover_data.json")

if __name__ == "__main__":
    main()
