"""Analysis B: the teammate showdown.

Teammates share (almost) the same car, so their differences remove most machinery effects.
1) Season-by-season head-to-head tables for every teammate pair.
2) Career head-to-head per driver, with bootstrap intervals.
3) Variance components (mixed model): how much of qualifying pace and race results is team-season (machine),
   driver, or leftover race-to-race noise.
"""
import json, numpy as np, pandas as pd, scipy.sparse as sp
import statsmodels.formula.api as smf
from features import load, add_features, ROOT

RES = ROOT / "results"

def pair_races(df):
    """One row per race per teammate pair (the two drivers with most starts for that constructor-season)."""
    out = []
    for (cid, yr), g in df.groupby(["constructorId", "year"]):
        top = g.driverId.value_counts().index[:2]
        if len(top) < 2: continue
        a_id, b_id = sorted(top)
        a = g[g.driverId == a_id].set_index("raceId"); b = g[g.driverId == b_id].set_index("raceId")
        common = a.index.intersection(b.index)
        for rid in common:
            ra, rb = a.loc[rid], b.loc[rid]
            out.append({"year": yr, "constructor": ra.constructor, "constructorId": cid, "raceId": rid, "round": ra["round"], "race": ra.race_label,
                        "A": ra.driver, "B": rb.driver, "A_id": a_id, "B_id": b_id,
                        "q_gap_A": ra.quali_gap_raw, "q_gap_B": rb.quali_gap_raw,
                        "fin_A": ra.finish_pos, "fin_B": rb.finish_pos, "dnf_A": ra.dnf, "dnf_B": rb.dnf, "pts_A": ra.points, "pts_B": rb.points})
    p = pd.DataFrame(out)
    p["q_diff"] = p.q_gap_B - p.q_gap_A                  # positive = A faster in qualifying (percent of lap time)
    p["both_classified"] = (p.dnf_A == 0) & (p.dnf_B == 0)
    p["fin_diff"] = np.where(p.both_classified, p.fin_B - p.fin_A, np.nan)   # positive = A ahead
    return p

def season_table(p):
    rows = []
    for (yr, cons, a, b), g in p.groupby(["year", "constructor", "A", "B"]):
        if len(g) < 8: continue
        q = g.dropna(subset=["q_diff"]); r = g.dropna(subset=["fin_diff"])
        rows.append({"year": yr, "constructor": cons, "driver_A": a, "driver_B": b, "races": len(g),
                     "quali_A_wins": int((q.q_diff > 0).sum()), "quali_n": len(q), "mean_quali_gap_pct": q.q_diff.mean(),
                     "race_A_ahead": int((r.fin_diff > 0).sum()), "race_n": len(r), "mean_finish_diff": r.fin_diff.mean() if len(r) else np.nan,
                     "sd_finish_diff": r.fin_diff.std() if len(r) > 2 else np.nan, "points_A": g.pts_A.sum(), "points_B": g.pts_B.sum()})
    return pd.DataFrame(rows)

def career_table(p, min_q=40):
    long = pd.concat([
        p.assign(driver=p.A, mate=p.B, qd=p.q_diff, fd=p.fin_diff),
        p.assign(driver=p.B, mate=p.A, qd=-p.q_diff, fd=-p.fin_diff)])
    rng = np.random.default_rng(11); rows = []
    for d, g in long.groupby("driver"):
        q = g.dropna(subset=["qd"]); r = g.dropna(subset=["fd"])
        if len(q) < min_q: continue
        bq = np.array([rng.choice(q.qd.values, len(q)).mean() for _ in range(1500)])
        rows.append({"driver": d, "shared_quali": len(q), "quali_h2h_win": (q.qd > 0).mean(), "mean_quali_edge_pct": q.qd.mean(),
                     "q_lo": np.percentile(bq, 2.5), "q_hi": np.percentile(bq, 97.5), "shared_races_both_finish": len(r),
                     "race_h2h_win": (r.fd > 0).mean() if len(r) else np.nan, "mean_finish_edge": r.fd.mean() if len(r) else np.nan,
                     "seasons": g.year.nunique(), "mates": g.mate.nunique()})
    return pd.DataFrame(rows).sort_values("mean_quali_edge_pct", ascending=False)

def variance_components(df, y, label):
    d = df.dropna(subset=[y]).copy()
    d["ts"] = d.constructorId + "_" + d.year.astype(str); d["one"] = 1
    m = smf.mixedlm(f"{y} ~ 1", d, groups=d["one"], re_formula="0",
                    vc_formula={"team_season": "0 + C(ts)", "driver": "0 + C(driverId)"}).fit(reml=True, method="lbfgs")
    vc = dict(zip(m.model.exog_vc.names, m.vcomp)); v_t, v_d, v_e = vc["team_season"], vc["driver"], m.scale
    tot = v_t + v_d + v_e
    # Best linear unbiased predictions of driver effects (mixed-model equations, sparse)
    Zt = sp.csr_matrix(pd.get_dummies(d.ts, dtype=float).values); Zd = pd.get_dummies(d.driverId, dtype=float)
    Z = sp.hstack([Zt, sp.csr_matrix(Zd.values)]).tocsr()
    lam = np.r_[np.full(Zt.shape[1], v_e / v_t), np.full(Zd.shape[1], v_e / v_d)]
    A = (Z.T @ Z + sp.diags(lam)).tocsc(); r = d[y].values - m.fe_params.iloc[0]
    b = sp.linalg.spsolve(A, Z.T @ r)
    eff = pd.Series(b[Zt.shape[1]:], index=Zd.columns)
    names = d.drop_duplicates("driverId").set_index("driverId").driver
    n = d.groupby("driverId").size()
    eff = pd.DataFrame({"driver": names.reindex(eff.index).values, "effect": eff.values, "n": n.reindex(eff.index).values})
    return {"outcome": label, "var_team_season": v_t, "var_driver": v_d, "var_resid": v_e, "share_team_season": v_t / tot,
            "share_driver": v_d / tot, "share_resid": v_e / tot, "sd_team_season": np.sqrt(v_t), "sd_driver": np.sqrt(v_d), "n": len(d)}, eff

def main():
    df = add_features(load(False))
    p = pair_races(df); p.to_csv(RES / "b_pair_races.csv", index=False)
    st = season_table(p); st.to_csv(RES / "b_season_pairs.csv", index=False)
    ct = career_table(p); ct.to_csv(RES / "b_career_h2h.csv", index=False)
    vcs, effs = [], {}
    for y, lab in [("quali_gap_raw", "Qualifying gap to pole (%)"), ("finish_pct", "Race finish (share of field)"), ("gain_pct", "Positions gained vs grid (share of field)")]:
        v, e = variance_components(df, y, lab); vcs.append(v); effs[y] = e
    vc = pd.DataFrame(vcs); vc.to_csv(RES / "b_variance_components.csv", index=False)
    effs["quali_gap_raw"].sort_values("effect").to_csv(RES / "b_driver_effects_quali.csv", index=False)
    effs["finish_pct"].sort_values("effect").to_csv(RES / "b_driver_effects_finish.csv", index=False)
    # Consistency: spread of the finishing-position gap within pairs
    pd.set_option("display.width", 220)
    print(vc.round(4).to_string()); print(ct.round(3).head(6).to_string()); print(ct.round(3).tail(4).to_string())
    print(effs["quali_gap_raw"].query("n>=40").sort_values("effect").round(3).head(6).to_string())
    print(len(st), "pair-seasons")

if __name__ == "__main__":
    main()
