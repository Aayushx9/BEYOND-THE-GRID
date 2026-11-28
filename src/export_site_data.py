"""Package real results for the website (docs/data.js) and for the deck/README (results/key_numbers.json). Nothing is typed by hand."""
import json, numpy as np, pandas as pd
from features import load, add_features, ROOT, VERIFIED_LAST_YEAR

RES, DOCS = ROOT / "results", ROOT / "docs"; DOCS.mkdir(exist_ok=True)
r3 = lambda x: None if pd.isna(x) else round(float(x), 3)
SHORT = {"B0 finish = grid": "B0", "B1 training mean": "B1", "M1 grid only": "M1", "M2 + qualifying pace": "M2", "M3 + machinery": "M3", "M4 + driver & circuit": "M4", "Ridge (M4 features)": "Ridge", "GBM (M4 features)": "GBM"}

def main():
    df = add_features(load(False)); m3 = pd.read_csv(RES / "a_m3_oos_residuals.csv").set_index(["raceId", "driverId"]).beat
    A, C, D = (json.load(open(RES / f"{k}_summary.json")) for k in "acd")
    cons = sorted(df.constructor.unique()); cidx = {c: i for i, c in enumerate(cons)}
    chaos = pd.read_csv(RES / "d_race_chaos.csv").set_index("raceId"); race_list, race_rows = [], {}
    for rid, g in df.groupby("raceId", sort=False):
        c = chaos.loc[rid]
        race_list.append({"id": int(rid), "label": g.race_label.iloc[0], "year": int(g.year.iloc[0]), "gp": g.gp_name.iloc[0], "winner": c.winner, "wg": int(c.winner_grid), "inc": int(c.n_incident), "mech": int(c.n_mech),
                          "sur": r3(c.surprise_rmse), "move": r3(c.mean_abs_move), "sp": r3(c.spearman)})
        race_rows[int(rid)] = [[r.code, cidx[r.constructor], int(r.grid_pos), int(r.finish_pos), int(r.retired), r3(m3.get((rid, r.driverId), np.nan))] for r in g.itertuples()]
    heat = pd.read_csv(RES / "a_grid_finish_heatmap.csv", index_col=0); hn = heat.div(heat.sum(axis=1), axis=0)
    mbg = pd.read_csv(RES / "a_mean_finish_by_grid.csv"); mbg = mbg[mbg.grid_pos <= 20]
    mc = pd.read_csv(RES / "a_model_comparison.csv"); mw = mc[mc.regime == "walk_forward"]
    drv = pd.read_csv(RES / "a_driver_overperformance.csv")
    pr = pd.read_csv(RES / "b_pair_races.csv"); sp = pd.read_csv(RES / "b_season_pairs.csv"); pairs = []
    for s in sp.itertuples():
        g = pr[(pr.year == s.year) & (pr.constructor == s.constructor) & (pr.A == s.driver_A) & (pr.B == s.driver_B)].sort_values("round")
        pairs.append({"year": int(s.year), "team": s.constructor, "A": s.driver_A, "B": s.driver_B, "races": int(s.races), "qA": int(s.quali_A_wins), "qn": int(s.quali_n), "qgap": r3(s.mean_quali_gap_pct), "rA": int(s.race_A_ahead), "rn": int(s.race_n),
                      "fgap": r3(s.mean_finish_diff), "ptsA": float(s.points_A), "ptsB": float(s.points_B), "rows": [[r.race.split(" ", 1)[1], r3(r.q_diff), r3(r.fin_diff), int(r.dnf_A), int(r.dnf_B)] for r in g.itertuples()]})
    career = pd.read_csv(RES / "b_career_h2h.csv"); vc = pd.read_csv(RES / "b_variance_components.csv"); ct = pd.read_csv(RES / "c_circuit_table.csv")
    bins = pd.read_csv(RES / "d_incident_bins.csv"); top = pd.read_csv(RES / "d_top_surprise_races.csv"); reg = pd.read_csv(RES / "d_regression_move.csv", index_col=0)
    st, sb = pd.read_csv(RES / "a_top_surprises.csv"), pd.read_csv(RES / "a_worst_surprises.csv"); recs = lambda t: json.loads(t.round(3).to_json(orient="records"))
    mrec = mw.assign(model_short=mw.model.map(SHORT)); xs = pd.read_csv(RES / "audit_crosscheck_summary.csv").set_index("metric").value
    data = {"constructors": cons, "races": race_list, "rows": race_rows, "heat": [[round(v, 4) for v in row] for row in hn.values.tolist()], "meanByGrid": recs(mbg[["grid_pos", "mean", "se"]]), "models": recs(mrec),
            "drivers": recs(drv), "pairs": pairs, "career": recs(career), "variance": recs(vc), "circuits": recs(ct), "bins": recs(bins),
            "topRaces": recs(top[["race", "winner", "winner_grid", "n_incident", "n_mech", "surprise_rmse"]]), "topSurprises": recs(st.head(6)), "worstSurprises": recs(sb.head(6)), "moveReg": recs(reg.reset_index().rename(columns={"index": "term"}))}
    (DOCS / "data.js").write_text("window.BTG = " + json.dumps(data, separators=(",", ":"), ensure_ascii=False) + ";")

    pdiff = pd.read_csv(RES / "a_paired_differences.csv"); pdiff = pdiff[~pdiff.reference.astype(str).str.startswith("BEST")]
    def met(regime, scope):
        t = mc[(mc.regime == regime) & (mc.scope == scope)].set_index("model"); return {SHORT[m]: {c: r3(t.loc[m, c]) for c in ["RMSE", "MAE", "Spearman_per_race", "R2_vs_train_mean", "Top10_precision"]} for m in t.index}
    def dif(regime, scope):
        t = pdiff[(pdiff.regime == regime) & (pdiff.scope == scope)]; return {f"{SHORT[r.model]}|{SHORT[r.reference]}": {c: r3(getattr(r, c)) for c in ["dRMSE", "dRMSE_lo", "dRMSE_hi", "dMAE", "dMAE_lo", "dMAE_hi"]} for r in t.itertuples()}
    SC = ["CV 2017-2024", "Final test 2025", "Supplementary 2026 (provisional)"]
    models = {reg_: {s: met(reg_, s) for s in SC} for reg_ in ["walk_forward", "season_frozen"]}; diffs = {reg_: {s: dif(reg_, s) for s in SC} for reg_ in ["walk_forward", "season_frozen"]}
    raw = pd.read_csv(ROOT / "data/raw/f1db-races-race-results.csv", low_memory=False); raw = raw[(raw.year >= 2014) & (raw.year <= VERIFIED_LAST_YEAR)]
    ov = drv.sort_values("mean_beat", ascending=False)
    K = {"n_rows": int(len(df)), "n_races": int(df.raceId.nunique()), "n_drivers": int(df.driverId.nunique()), "n_constructors": int(df.constructorId.nunique()), "n_circuits": int(df.circuit.nunique()),
         "first_year": int(df.year.min()), "last_year": int(df.year.max()), "n_removed_rows": int(len(raw) - len(df)), "n_missing_quali": int(df.quali_gap_pct.isna().sum()) if "quali_gap_pct" in df else 0,
         "n_retired_classified": int(((df.retired == 1) & (df.dnf == 0)).sum()), "n_retired": int(df.retired.sum()), "dataset_tag": "v2026.21.0",
         "xcheck": {k: int(v) for k, v in xs.items()}, "models": models, "diffs": diffs, "selection": json.load(open(RES / "a_selection.json")),
         "drivers_over_unadj": [[r.driver, r3(r.mean_beat), r3(r.lo), r3(r.hi), r3(r.adj_lo), r3(r.adj_hi), int(r.races), int(r.seasons)] for r in ov.itertuples() if r.sig_unadjusted and r.mean_beat > 0],
         "drivers_under_unadj": [[r.driver, r3(r.mean_beat), r3(r.lo), r3(r.hi), r3(r.adj_lo), r3(r.adj_hi), int(r.races), int(r.seasons)] for r in ov.itertuples() if r.sig_unadjusted and r.mean_beat < 0],
         "drivers_adj": [r.driver for r in ov.itertuples() if r.sig_adjusted], "n_ranked": int(len(drv)),
         "vc": {r.outcome: [r3(r.share_team_season), r3(r.share_driver), r3(r.share_resid), r3(r.sd_team_season), r3(r.sd_driver)] for r in vc.itertuples()},
         "quali_edge_top": [[r.driver, r3(r.mean_quali_edge_pct), r3(r.quali_h2h_win), int(r.shared_quali), r3(r.q_lo), r3(r.q_hi)] for r in career.sort_values("mean_quali_edge_pct", ascending=False).head(4).itertuples()],
         "cmin_label": ct.sort_values("slope").iloc[0].circuit, "cmax_label": ct.sort_values("slope").iloc[-1].circuit, "slope_min": r3(ct.slope.min()), "slope_max": r3(ct.slope.max()),
         "bins": {str(r.incident_bin): [int(r.races), r3(r.mean_abs_move), r3(r.winner_grid), r3(r.back_half_points)] for r in bins.itertuples()},
         "A": A, "C": C, "D": D, "top_race": [top.iloc[0].race, top.iloc[0].winner, int(top.iloc[0].winner_grid)]}
    K = json.loads(json.dumps(K, default=float)); (RES / "key_numbers.json").write_text(json.dumps(K, indent=1))
    print("data.js KB:", (DOCS / "data.js").stat().st_size // 1024, "| rows", K["n_rows"], "races", K["n_races"], "| adj sig:", K["drivers_adj"], "| retired-classified", K["n_retired_classified"])

if __name__ == "__main__":
    main()
