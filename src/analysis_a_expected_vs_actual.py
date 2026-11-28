"""Analysis A: expected vs actual performance (model comparison).

Baselines (defined on the finishing position, 1 = winner):
  B0  "finish = grid"      : predict that every driver finishes where they start (no fitting).
  B1  "training mean"      : predict the average finishing position of the training seasons (no information).
Models (all linear unless stated): M1 grid; M2 + qualifying pace; M3 + machinery (franchise form, reliability);
  M4 + driver history and circuit history; Ridge (M4 features, penalty by race-grouped CV inside each training window);
  GBM (gradient boosting, M4 features, fixed hyperparameters).

Validation: expanding window by season. CV folds = test seasons 2017..2024 (train on all earlier seasons).
Final test = 2025, evaluated once with specifications fixed beforehand (see selection rule below). 2025 is only partly verified (calendar and winners, not row by row).
2026 (season in progress, partially verified) is reported separately as provisional.
Disclosure: 2025 is a FROZEN-SPECIFICATION evaluation, not a never-seen test set: its results were observed during earlier project iterations.
All models are scored on identical observations within every scope. Two information regimes are run (see features.py).
Selection rule (fixed in advance): the simplest model whose CV RMSE is within one bootstrap standard error of the best CV model.
"""
import json, numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LinearRegression, RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold
from features import load, add_features, FEATURE_SETS, ROOT

RES = ROOT / "results"; RES.mkdir(exist_ok=True)
CV_YEARS, FINAL_YEAR, PROV_YEAR = list(range(2017, 2025)), 2025, 2026
SCOPES = {"CV 2017-2024": CV_YEARS, "Final test 2025": [FINAL_YEAR], "Supplementary 2026 (provisional)": [PROV_YEAR]}
ORDER = ["B0 finish = grid", "B1 training mean", "M1 grid only", "M2 + qualifying pace", "M3 + machinery", "M4 + driver & circuit", "Ridge (M4 features)", "GBM (M4 features)"]
COMPLEXITY = ["B1 training mean", "B0 finish = grid", "M1 grid only", "M2 + qualifying pace", "M3 + machinery", "M4 + driver & circuit", "Ridge (M4 features)", "GBM (M4 features)"]
PAIRS = [("B0 finish = grid", None), ("M1 grid only", "B0 finish = grid"), ("M2 + qualifying pace", "M1 grid only"), ("M3 + machinery", "M2 + qualifying pace"), ("M3 + machinery", "M1 grid only"),
         ("M4 + driver & circuit", "M3 + machinery"), ("Ridge (M4 features)", "M3 + machinery"), ("GBM (M4 features)", "M3 + machinery")]

def fit_predict(name, tr, te):
    f = FEATURE_SETS
    if name == "B0 finish = grid": return te.grid_pos.values.astype(float)
    if name == "B1 training mean": return np.full(len(te), tr.finish_pos.mean())
    if name.startswith("Ridge"):
        cols = f["M4 + driver & circuit"]; cv = list(GroupKFold(5).split(tr, groups=tr.raceId))
        m = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20), cv=cv))
    elif name.startswith("GBM"):
        cols = f["M4 + driver & circuit"]; m = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=200, l2_regularization=1.0, random_state=0)
    else:
        cols = f[name]; m = LinearRegression()
    return m.fit(tr[cols], tr.finish_pos).predict(te[cols])

def predictions(df, regime):
    out = []
    for y in CV_YEARS + [FINAL_YEAR, PROV_YEAR]:
        tr, te = df[df.year < y], df[df.year == y]
        for name in ORDER:
            out.append(pd.DataFrame({"regime": regime, "model": name, "year": y, "raceId": te.raceId.values, "driverId": te.driverId.values,
                                     "pred": fit_predict(name, tr, te), "finish_pos": te.finish_pos.values, "train_mean": tr.finish_pos.mean()}))
    return pd.concat(out, ignore_index=True)

def metrics(g):
    e = g.finish_pos - g.pred
    if g.groupby("raceId").pred.nunique().max() == 1: sp = top = np.nan      # constant predictor: ranking metrics undefined
    else: sp = g.groupby("raceId").apply(lambda r: spearmanr(r.pred, r.finish_pos)[0] if r.pred.nunique() > 1 else np.nan).mean()
    if not np.isnan(sp) or g.groupby("raceId").pred.nunique().max() > 1:
        top = g.groupby("raceId").apply(lambda r: (r.assign(rk=r.pred.rank(method="first")).query("rk <= 10").finish_pos <= 10).mean()).mean()
    return pd.Series({"RMSE": np.sqrt((e ** 2).mean()), "MAE": e.abs().mean(), "Spearman_per_race": sp, "R2_vs_train_mean": 1 - (e ** 2).sum() / ((g.finish_pos - g.train_mean) ** 2).sum(),
                      "Top10_precision": top, "n_obs": len(g), "n_races": g.raceId.nunique()})

def paired(g, scope, regime, n_boot=2000, seed=42):
    rng = np.random.default_rng(seed); races = np.sort(g.raceId.unique()); idx = {r: i for i, r in enumerate(races)}
    g = g.assign(e=g.finish_pos - g.pred, ri=g.raceId.map(idx)); mats = {}
    for m, d in g.groupby("model"):
        mats[m] = (np.bincount(d.ri, d.e ** 2, len(races)), np.bincount(d.ri, d.e.abs(), len(races)), np.bincount(d.ri, minlength=len(races)))
    B = rng.integers(0, len(races), (n_boot, len(races))); rows = []
    stat = lambda m, sel: (np.sqrt(mats[m][0][sel].sum(-1) / mats[m][2][sel].sum(-1)), mats[m][1][sel].sum(-1) / mats[m][2][sel].sum(-1))
    full = np.arange(len(races))[None, :]
    for m, ref in PAIRS:
        if ref is None: continue
        (r1, a1), (r0, a0) = stat(m, B), stat(ref, B); (f1, fa1), (f0, fa0) = stat(m, full), stat(ref, full)
        rows.append({"regime": regime, "scope": scope, "model": m, "reference": ref, "dRMSE": float(f1[0] - f0[0]), "dRMSE_lo": float(np.percentile(r1 - r0, 2.5)), "dRMSE_hi": float(np.percentile(r1 - r0, 97.5)),
                     "dRMSE_se": float((r1 - r0).std()), "dMAE": float(fa1[0] - fa0[0]), "dMAE_lo": float(np.percentile(a1 - a0, 2.5)), "dMAE_hi": float(np.percentile(a1 - a0, 97.5))})
    # SE of every model vs the best CV model (for the selection rule)
    if scope.startswith("CV"):
        best = min(mats, key=lambda m: stat(m, full)[0][0])
        for m in mats:
            (r1, _), (r0, _) = stat(m, B), stat(best, B)
            rows.append({"regime": regime, "scope": scope, "model": m, "reference": f"BEST:{best}", "dRMSE": float(stat(m, full)[0][0] - stat(best, full)[0][0]), "dRMSE_se": float((r1 - r0).std())})
    return rows

def main():
    allp, tabs, diffs, by_year, sel = [], [], [], [], {}
    for regime in ["walk_forward", "season_frozen"]:
        df = add_features(load(True), regime); p = predictions(df, regime); allp.append(p)
        for scope, yrs in SCOPES.items():
            g = p[p.year.isin(yrs)]
            counts = g.groupby("model").size(); assert counts.nunique() == 1, "models scored on different observations"
            t = g.groupby("model").apply(metrics).reset_index(); t["regime"], t["scope"] = regime, scope; tabs.append(t)
            diffs += paired(g, scope, regime)
        by_year.append(p.groupby(["regime", "model", "year"]).apply(metrics).reset_index())
        d = pd.DataFrame([r for r in diffs if r["regime"] == regime and r["scope"].startswith("CV") and str(r["reference"]).startswith("BEST")])
        best = d.reference.iloc[0].split(":", 1)[1]
        ok = [m for m in COMPLEXITY if m in set(d.model) and d[d.model == m].dRMSE.iloc[0] <= d[d.model == m].dRMSE_se.iloc[0]]
        sel[regime] = {"best_cv_model": best, "selected_model": ok[0]}
    pd.concat(allp).to_csv(RES / "oos_predictions.csv", index=False)
    pd.concat(tabs).to_csv(RES / "a_model_comparison.csv", index=False); pd.DataFrame(diffs).to_csv(RES / "a_paired_differences.csv", index=False)
    pd.concat(by_year).to_csv(RES / "a_model_by_year.csv", index=False); json.dump(sel, open(RES / "a_selection.json", "w"), indent=1)
    t = pd.concat(tabs); pd.set_option("display.width", 220)
    print(t[t.regime == "walk_forward"].pivot(index="model", columns="scope", values="RMSE").reindex(ORDER).round(3)); print(sel)

if __name__ == "__main__":
    main()
