"""Analysis A, part 2: residuals, diagnostics and driver over/under-performance (row-verified seasons only: out-of-sample 2017-2024).

Expected finish = out-of-sample prediction of M3 (grid, qualifying pace, franchise form). M3 is used BY DESIGN here, not by model
selection: M4 contains driver history, which would absorb the very driver effect being measured.
beat = expected - actual (positive = beat expectation). Uncertainty: bootstrap over each driver's SEASONS (results within a season share
a common offset, so resampling single races would be overconfident), and a Bonferroni-adjusted interval across all ranked drivers.
"""
import json, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.stats.diagnostic import het_breuschpagan
from scipy import stats
from features import load, add_features, FEATURE_SETS, ROOT, VERIFIED_LAST_YEAR

RES = ROOT / "results"; MIN_RACES, MIN_SEASONS = 40, 4   # season-cluster bootstrap needs enough seasons per driver

def season_bootstrap(g, q, n_boot=4000, seed=7):
    rng = np.random.default_rng(seed); seasons = [s.beat.values for _, s in g.groupby("year")]
    sums, ns = np.array([s.sum() for s in seasons]), np.array([len(s) for s in seasons])
    idx = rng.integers(0, len(seasons), (n_boot, len(seasons))); means = sums[idx].sum(1) / ns[idx].sum(1)
    return [np.percentile(means, x) for x in q]

def main():
    df = add_features(load(False), "walk_forward")
    oos = pd.read_csv(RES / "oos_predictions.csv"); oos = oos[(oos.regime == "walk_forward") & (oos.model == "M3 + machinery") & (oos.year <= VERIFIED_LAST_YEAR)]
    m3 = oos.merge(df[["raceId", "driverId", "driver", "constructor", "franchise", "circuit", "gp_name", "race_label", "date", "grid_pos", "dnf", "retired", "field_size", "incident_retired", "mech_retired"]], on=["raceId", "driverId"])
    m3["beat"] = m3.pred - m3.finish_pos; m3.to_csv(RES / "a_m3_oos_residuals.csv", index=False)

    elig = [d for d, g in m3.groupby("driver") if len(g) >= MIN_RACES and g.year.nunique() >= MIN_SEASONS]; k = len(elig); rows = []
    for d in elig:
        g = m3[m3.driver == d]; lo, hi = season_bootstrap(g, [2.5, 97.5]); alo, ahi = season_bootstrap(g, [2.5 / k, 100 - 2.5 / k])
        yrs = sorted(g.year.unique()); teams = g.groupby("constructor").year.agg(["min", "max"])
        rows.append({"driver": d, "races": len(g), "seasons": len(yrs), "first_season": yrs[0], "last_season": yrs[-1], "mean_beat": g.beat.mean(), "lo": lo, "hi": hi, "adj_lo": alo, "adj_hi": ahi,
                     "pct_races_beating": (g.beat > 0).mean(), "retired_rate": g.retired.mean(), "constructors": "; ".join(f"{c} {r['min']}-{r['max']}" for c, r in teams.iterrows())})
    drv = pd.DataFrame(rows).sort_values("mean_beat", ascending=False)
    drv["sig_unadjusted"] = (drv.lo > 0) | (drv.hi < 0); drv["sig_adjusted"] = (drv.adj_lo > 0) | (drv.adj_hi < 0)
    mm = smf.mixedlm("beat ~ 1", m3, groups=m3["driver"]).fit(reml=True)
    drv["shrunk"] = mm.params["Intercept"] + drv.driver.map({k_: v.iloc[0] for k_, v in mm.random_effects.items()})
    drv.to_csv(RES / "a_driver_overperformance.csv", index=False)
    icc = float(mm.cov_re.iloc[0, 0] / (mm.cov_re.iloc[0, 0] + mm.scale))

    cols = ["driver", "constructor", "race_label", "grid_pos", "finish_pos", "pred", "beat"]
    m3.sort_values("beat", ascending=False).head(15)[cols].to_csv(RES / "a_top_surprises.csv", index=False); m3.sort_values("beat").head(15)[cols].to_csv(RES / "a_worst_surprises.csv", index=False)

    # In-sample diagnostics of M3 on all verified data (for interpretation, not for evaluation)
    X = sm.add_constant(df[FEATURE_SETS["M3 + machinery"]]); plain = sm.OLS(df.finish_pos, X).fit(); ols = sm.OLS(df.finish_pos, X).fit(cov_type="HC3")
    pd.DataFrame({"coef": ols.params, "se": ols.bse, "lo": ols.conf_int()[0], "hi": ols.conf_int()[1], "p": ols.pvalues}).to_csv(RES / "a_m3_coefficients.csv")
    bp = het_breuschpagan(plain.resid, X); by_grid_res = df.assign(res=plain.resid).groupby("grid_pos").res.agg(["mean", "std"]).reset_index(); by_grid_res.to_csv(RES / "a_resid_by_grid.csv", index=False)
    m4 = sm.OLS(df.finish_pos, sm.add_constant(df[FEATURE_SETS["M4 + driver & circuit"]])).fit(cov_type="HC3")
    inter = {"coef": float(m4.params["grid_x_move"]), "p": float(m4.pvalues["grid_x_move"]), "ci": [float(x) for x in m4.conf_int().loc["grid_x_move"]]}
    pd.crosstab(df.grid_pos.clip(upper=20), df.finish_pos.clip(upper=20)).to_csv(RES / "a_grid_finish_heatmap.csv")
    bg = df.groupby("grid_pos").finish_pos.agg(["mean", "std", "count"]).reset_index(); bg["se"] = bg["std"] / np.sqrt(bg["count"]); bg.to_csv(RES / "a_mean_finish_by_grid.csv", index=False)
    g1 = sm.OLS(df.finish_pos, sm.add_constant(df[["grid_pos"]])).fit()
    sd = by_grid_res.set_index("grid_pos")["std"]
    summary = {"n_rows": int(len(df)), "n_races": int(df.raceId.nunique()), "r_spearman_grid_finish": float(stats.spearmanr(df.grid_pos, df.finish_pos)[0]), "r2_grid_only": float(g1.rsquared), "r2_m3_insample": float(plain.rsquared),
               "grid_slope_m1": float(g1.params["grid_pos"]), "bp_p": float(bp[1]), "resid_sd_peak_grid": int(sd.idxmax()), "resid_sd_front_1_6": float(sd.loc[1:6].mean()), "resid_sd_mid_7_14": float(sd.loc[7:14].mean()), "resid_sd_back_15_plus": float(sd.loc[15:].mean()),
               "resid_skew": float(stats.skew(plain.resid)), "resid_kurt": float(stats.kurtosis(plain.resid)), "driver_icc_beat": icc, "driver_sd_beat": float(np.sqrt(mm.cov_re.iloc[0, 0])), "resid_sd_beat": float(np.sqrt(mm.scale)), "interaction_grid_x_circuit_move": inter,
               "pole_win_rate": float(((df.grid_pos == 1) & (df.finish_pos == 1)).sum() / (df.grid_pos == 1).sum()), "mean_finish_from_pole": float(df[df.grid_pos == 1].finish_pos.mean()),
               "n_drivers_ranked": k, "n_sig_unadjusted": int(drv.sig_unadjusted.sum()), "n_sig_adjusted": int(drv.sig_adjusted.sum()), "oos_seasons": "2017-2024"}
    json.dump(summary, open(RES / "a_summary.json", "w"), indent=1)
    pd.set_option("display.width", 220); print(json.dumps(summary, indent=0)[:1400]); print(drv[drv.sig_unadjusted | drv.sig_adjusted][["driver", "races", "seasons", "mean_beat", "lo", "hi", "adj_lo", "adj_hi", "sig_adjusted"]].round(2).to_string(index=False))

if __name__ == "__main__":
    main()
