"""Analysis C: circuit DNA. Which tracks reward qualifying, which shuffle the order, and do drivers have 'specialist' circuits?"""
import json, numpy as np, pandas as pd
from scipy import stats
from features import load, add_features, ROOT

RES = ROOT / "results"
MIN_RACES = 5

def slope(g):
    x, y = g.grid_pos.values.astype(float), g.finish_pos.values.astype(float)
    xc = x - x.mean()
    b = (xc * (y - y.mean())).sum() / (xc ** 2).sum()
    e = y - y.mean() - b * xc
    se = np.sqrt((xc ** 2 * e ** 2).sum()) / (xc ** 2).sum()            # HC0 robust SE
    return b, se

def race_stats(g):
    fin = g[g.dnf == 0]
    return pd.Series({"spearman": stats.spearmanr(g.grid_pos, g.finish_pos)[0], "abs_move": (fin.grid_pos - fin.finish_pos).abs().mean(),
                      "pole_won": float(g[g.grid_pos == 1].finish_pos.iloc[0] == 1), "winner_grid": g[g.finish_pos == 1].grid_pos.iloc[0],
                      "dnf_rate": g.retired.mean(), "pit_stops": g.pit_stops.mean()})

def main():
    df = add_features(load(False))
    rs = df.groupby("raceId").apply(race_stats).reset_index().merge(df.drop_duplicates("raceId")[["raceId", "circuit", "circuitType", "course_km", "turns", "year"]], on="raceId")
    n = rs.groupby("circuit").raceId.nunique(); keep = n[n >= MIN_RACES].index
    rows = []
    for c in keep:
        g = df[df.circuit == c]; b, se = slope(g); r = rs[rs.circuit == c]
        rows.append({"circuit": c, "type": r.circuitType.iloc[0], "length_km": r.course_km.iloc[0], "turns": r.turns.iloc[0], "races": len(r),
                     "slope": b, "slope_lo": b - 1.96 * se, "slope_hi": b + 1.96 * se, "mean_spearman": r.spearman.mean(), "mean_abs_move": r.abs_move.mean(),
                     "pole_win_rate": r.pole_won.mean(), "mean_winner_grid": r.winner_grid.mean(), "retire_rate": r.dnf_rate.mean(), "mean_pit_stops": r.pit_stops.mean()})
    ct = pd.DataFrame(rows).sort_values("slope", ascending=False); ct.to_csv(RES / "c_circuit_table.csv", index=False)

    # Permutation test: is the spread of circuit slopes bigger than chance? (shuffle circuit labels across whole races)
    sub = df[df.circuit.isin(keep)]
    race_circ = sub.drop_duplicates("raceId").set_index("raceId").circuit
    def spread(lbl):
        s = sub.assign(c=sub.raceId.map(lbl)); bs = [slope(g)[0] for _, g in s.groupby("c")]
        return np.std(bs)
    obs = spread(race_circ); rng = np.random.default_rng(3); perm = []
    for _ in range(500):
        perm.append(spread(pd.Series(rng.permutation(race_circ.values), index=race_circ.index)))
    p_perm = float((np.array(perm) >= obs).mean())

    # Circuit characteristics vs how strongly the grid predicts the result (exploratory, n = circuits)
    corr = {}
    for col in ["turns", "length_km"]:
        r, p = stats.spearmanr(ct[col], ct.slope); corr[col] = {"rho": float(r), "p": float(p)}
    street = ct.assign(s=(ct.type == "STREET").astype(int)); r, p = stats.spearmanr(street.s, street.slope); corr["street"] = {"rho": float(r), "p": float(p)}

    # Driver/team x circuit specialists, based on out-of-sample residuals from model M3 (2017-2026)
    m3 = pd.read_csv(RES / "a_m3_oos_residuals.csv")
    def spec_table(m, col, circ):
        t = m.assign(c=circ).groupby([col, "c"]).beat.agg(["mean", "std", "count"]).reset_index()
        t = t[t["count"] >= 4].copy(); t["t"] = t["mean"] / (t["std"] / np.sqrt(t["count"]))
        return t
    spec, spec_summary = [], {}
    rng2 = np.random.default_rng(5)
    for kind, col in [("driver", "driver"), ("constructor", "constructor")]:
        obs_t = spec_table(m3, col, m3.circuit)
        # Null: shuffle circuit labels among each driver's (or team's) races WITHIN a season, which keeps season-level
        # model misfit intact. Plain t-tests ignore that residuals in one season share a common offset.
        null = []
        for _ in range(200):
            shuf = m3.groupby([col, "year"]).circuit.transform(lambda s: rng2.permutation(s.values))
            null.append(int((spec_table(m3, col, shuf).t.abs() > 2).sum()))
        n_obs = int((obs_t.t.abs() > 2).sum())
        spec_summary[kind] = {"combos": int(len(obs_t)), "abs_t_gt_2_observed": n_obs, "abs_t_gt_2_null_mean": float(np.mean(null)),
                              "null_95th_pct": float(np.percentile(null, 95)), "permutation_p": float((np.array(null) >= n_obs).mean())}
        obs_t = obs_t.rename(columns={col: "name", "c": "circuit", "mean": "mean_beat", "count": "races"}); obs_t["kind"] = kind
        spec.append(obs_t[["kind", "name", "circuit", "races", "mean_beat", "t"]])
    sp = pd.concat(spec); sp.to_csv(RES / "c_specialists.csv", index=False)

    summ = {"circuits_analysed": int(len(ct)), "races_in_circuit_table": int(ct.races.sum()), "slope_spread_sd": float(obs), "slope_permutation_p": p_perm,
            "circuit_feature_corr_with_slope": corr, "specialists": spec_summary,
            "highest_slope": ct.iloc[0].circuit, "lowest_slope": ct.iloc[-1].circuit}
    json.dump(summ, open(RES / "c_summary.json", "w"), indent=1)
    pd.set_option("display.width", 220)
    print(json.dumps(summ, indent=1)); print(ct.round(2).to_string())
    print(sp[sp.kind == "driver"].sort_values("t", ascending=False).head(5).round(2).to_string())

if __name__ == "__main__":
    main()
