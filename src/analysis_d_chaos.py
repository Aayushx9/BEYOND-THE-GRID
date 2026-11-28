"""Analysis D: the chaos factor (plus a short reliability look).

F1DB has no safety-car, weather or lap-by-lap data, so chaos is measured with proxies available for every race:
incident retirements (collisions, accidents, spins), mechanical retirements, and how far the finishing order
drifted from the grid. Safety-car and weather effects are NOT measured here.
"""
import json, numpy as np, pandas as pd, statsmodels.formula.api as smf
from scipy import stats
from features import load, add_features, ROOT

RES = ROOT / "results"

def main():
    df = add_features(load(False))
    m3 = pd.read_csv(RES / "a_m3_oos_residuals.csv")
    surprise = m3.groupby("raceId").apply(lambda g: np.sqrt((g.beat ** 2).mean())).rename("surprise_rmse")
    rows = []
    for rid, g in df.groupby("raceId"):
        fin = g[g.dnf == 0]; w = g[g.finish_pos == 1].iloc[0]
        rows.append({"raceId": rid, "race": g.race_label.iloc[0], "year": g.year.iloc[0], "circuit": g.circuit.iloc[0], "street": int(g.street.iloc[0]),
                     "n_incident": int(g.incident_retired.sum()), "n_mech": int(g.mech_retired.sum()), "n_dnf": int(g.retired.sum()),
                     "spearman": stats.spearmanr(g.grid_pos, g.finish_pos)[0], "mean_abs_move": (fin.grid_pos - fin.finish_pos).abs().mean(),
                     "winner": w.driver, "winner_team": w.constructor, "winner_grid": int(w.grid_pos),
                     "back_half_points": g[g.grid_pos > 10].points.sum(), "back_half_gain": g[g.grid_pos > 10].gain.mean()})
    r = pd.DataFrame(rows).merge(surprise, on="raceId", how="left")
    r.to_csv(RES / "d_race_chaos.csv", index=False)

    # Regression: what is associated with the finishing order drifting away from the grid?
    f = "mean_abs_move ~ n_incident + n_mech + street + I(year - 2014)"
    mod = smf.ols(f, r).fit(cov_type="HC3"); coef = pd.DataFrame({"coef": mod.params, "lo": mod.conf_int()[0], "hi": mod.conf_int()[1], "p": mod.pvalues})
    mod2 = smf.ols("spearman ~ n_incident + n_mech + street + I(year - 2014)", r).fit(cov_type="HC3")
    coef2 = pd.DataFrame({"coef": mod2.params, "lo": mod2.conf_int()[0], "hi": mod2.conf_int()[1], "p": mod2.pvalues})
    mod3 = smf.ols("back_half_points ~ n_incident + n_mech + C(year)", r).fit(cov_type="HC3")      # year fixed effects absorb points-system and field-size changes
    pts = {"points_per_incident": float(mod3.params["n_incident"]), "points_per_incident_ci": [float(x) for x in mod3.conf_int().loc["n_incident"]], "points_per_incident_p": float(mod3.pvalues["n_incident"])}
    coef.to_csv(RES / "d_regression_move.csv"); coef2.to_csv(RES / "d_regression_spearman.csv")

    r["incident_bin"] = pd.cut(r.n_incident, [-1, 0, 1, 2, 99], labels=["0", "1", "2", "3+"])
    bins = r.groupby("incident_bin", observed=True).agg(races=("raceId", "size"), mean_abs_move=("mean_abs_move", "mean"), spearman=("spearman", "mean"),
                                                        winner_grid=("winner_grid", "mean"), back_half_points=("back_half_points", "mean"), back_half_gain=("back_half_gain", "mean")).reset_index()
    bins.to_csv(RES / "d_incident_bins.csv", index=False)
    top = r.dropna(subset=["surprise_rmse"]).sort_values("surprise_rmse", ascending=False).head(10)
    top.to_csv(RES / "d_top_surprise_races.csv", index=False)
    rho_s = stats.spearmanr(r.dropna(subset=["surprise_rmse"]).n_dnf, r.dropna(subset=["surprise_rmse"]).surprise_rmse)

    # Reliability: mechanical retirements per car-race by constructor (>= 100 car-races)
    rel = df.groupby("constructor").agg(car_races=("raceId", "size"), mech_rate=("mech_retired", "mean"), incident_rate=("incident_retired", "mean"), first=("year", "min"), last=("year", "max")).reset_index()
    rel = rel[rel.car_races >= 100].sort_values("mech_rate", ascending=False); rel.to_csv(RES / "f_reliability_by_constructor.csv", index=False)
    yr = df.groupby("year").agg(mech=("mech_retired", "mean"), incident=("incident_retired", "mean")).reset_index(); yr.to_csv(RES / "f_dnf_by_year.csv", index=False)

    summ = {**pts, "races": int(len(r)), "mean_other_retirements": float(df.groupby("raceId").other_retired.sum().mean()), "mean_incident_retireds": float(r.n_incident.mean()), "mean_mech_retireds": float(r.n_mech.mean()),
            "move_per_incident": float(coef.loc["n_incident", "coef"]), "move_per_incident_ci": [float(coef.loc["n_incident", "lo"]), float(coef.loc["n_incident", "hi"])],
            "move_per_incident_p": float(coef.loc["n_incident", "p"]), "move_per_mech": float(coef.loc["n_mech", "coef"]), "move_per_mech_ci": [float(coef.loc["n_mech", "lo"]), float(coef.loc["n_mech", "hi"])],
            "move_per_mech_p": float(coef.loc["n_mech", "p"]), "street_effect_move": float(coef.loc["street", "coef"]), "street_p": float(coef.loc["street", "p"]),
            "year_trend_move": float(coef.loc["I(year - 2014)", "coef"]), "year_trend_p": float(coef.loc["I(year - 2014)", "p"]),
            "r2_move": float(mod.rsquared), "surprise_vs_dnf_rho": float(rho_s[0]), "surprise_vs_dnf_p": float(rho_s[1]),
            "winner_from_outside_top3_share": float((r.winner_grid > 3).mean()), "winner_from_pole_share": float((r.winner_grid == 1).mean())}
    json.dump(summ, open(RES / "d_summary.json", "w"), indent=1)
    pd.set_option("display.width", 220)
    print(json.dumps(summ, indent=1)); print(coef.round(3)); print(bins.round(2).to_string()); print(top[["race", "winner", "winner_grid", "n_incident", "n_mech", "surprise_rmse"]].round(2).to_string())
    print(rel.round(3).head(5).to_string())

if __name__ == "__main__":
    main()
