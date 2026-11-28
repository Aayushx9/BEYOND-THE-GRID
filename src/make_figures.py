"""Static figures (PNG) in the project's dark editorial style. Reads results/*.csv, writes figures/*.png."""
import json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, PowerNorm
from scipy import stats
from features import ROOT

RES, FIG = ROOT / "results", ROOT / "figures"; FIG.mkdir(exist_ok=True)
BG, SURF, LINE, TXT, MUTE, RED = "#131416", "#1C1D20", "#2C2E33", "#F2F2F0", "#8E9096", "#E2231A"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.edgecolor": LINE, "axes.labelcolor": MUTE,
                     "xtick.color": MUTE, "ytick.color": MUTE, "text.color": TXT, "axes.titlecolor": TXT, "axes.titleweight": "bold", "axes.titlesize": 14,
                     "axes.titlelocation": "left", "grid.color": LINE, "grid.linewidth": .6, "font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False})

def save(fig, name):
    fig.savefig(FIG / name, dpi=170, bbox_inches="tight"); plt.close(fig)

def fig_heatmap():
    h = pd.read_csv(RES / "a_grid_finish_heatmap.csv", index_col=0); hn = h.div(h.sum(axis=1), axis=0)
    bg = pd.read_csv(RES / "a_mean_finish_by_grid.csv"); bg = bg[bg.grid_pos <= 20]
    cmap = LinearSegmentedColormap.from_list("f1", [BG, "#4A1512", RED, "#FFFFFF"])
    fig, ax = plt.subplots(figsize=(7.2, 6.2))
    im = ax.imshow(hn.values, cmap=cmap, origin="upper", aspect="auto", extent=[.5, 20.5, 20.5, .5], norm=PowerNorm(gamma=.5, vmin=0, vmax=hn.values.max()))
    ax.plot([.5, 20.5], [.5, 20.5], color=MUTE, lw=1, ls="--"); ax.plot(bg["mean"], bg.grid_pos, color="#FFFFFF", lw=1.6)
    ax.set_xlabel("Finishing position (20 = 20th or lower)"); ax.set_ylabel("Starting grid position"); ax.set_xticks(range(2, 21, 2)); ax.set_yticks(range(2, 21, 2))
    ax.set_title("Where each grid slot ends up"); ax.spines[:].set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=.04, pad=.02); cb.set_label("Share of starts from that slot (square-root scale)", color=MUTE); cb.outline.set_visible(False)
    save(fig, "fig01_grid_vs_finish.png")

def fig_models():
    t = pd.read_csv(RES / "a_model_comparison.csv"); t = t[t.regime == "walk_forward"]
    cv = t[t.scope == "CV 2017-2024"].set_index("model"); fin = t[t.scope == "Final test 2025"].set_index("model")
    order = ["B0 finish = grid", "M1 grid only", "M2 + qualifying pace", "M3 + machinery", "M4 + driver & circuit", "Ridge (M4 features)", "GBM (M4 features)"]
    y = np.arange(len(order))[::-1]; fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh(y, cv.loc[order, "RMSE"], color=[RED if o == "M3 + machinery" else "#4A4C52" for o in order], height=.62)
    ax.scatter(fin.loc[order, "RMSE"], y, color="#FFFFFF", s=26, zorder=3, label="2025 test (frozen spec, partly verified)")
    for yi, o in zip(y, order): ax.text(cv.loc[o, "RMSE"] + .03, yi, f"{cv.loc[o, 'RMSE']:.2f}", va="center", color=TXT, fontsize=9.5)
    ax.set_yticks(y); ax.set_yticklabels(order); ax.set_xlim(3.6, 5.4); ax.set_xlabel("RMSE in finishing positions (bars: 2017-2024 expanding-window CV)")
    ax.set_title("Machinery helps. Driver history and complexity do not."); ax.legend(frameon=False, loc="lower right"); ax.grid(axis="x"); ax.set_axisbelow(True)
    save(fig, "fig02_model_comparison.png")

def fig_drivers():
    d = pd.read_csv(RES / "a_driver_overperformance.csv").sort_values("mean_beat")
    fig, ax = plt.subplots(figsize=(7.2, 8.4)); y = np.arange(len(d))
    for yi, r in zip(y, d.itertuples()):
        c = RED if r.sig_adjusted else "#6E7077"; ax.plot([r.adj_lo, r.adj_hi], [yi, yi], color=c, lw=1.2, alpha=.5); ax.plot([r.lo, r.hi], [yi, yi], color=c, lw=2.6, alpha=.9); ax.scatter(r.mean_beat, yi, color=c if r.sig_adjusted else TXT, s=30, zorder=3)
    ax.axvline(0, color=MUTE, lw=1); ax.set_yticks(y); ax.set_yticklabels(d.driver); ax.set_xlabel("Places gained vs expectation per race. Thick: 95% season-bootstrap CI. Thin: Bonferroni-adjusted")
    ax.set_title("Who beats grid + machinery expectation? (2017 to 2024)"); ax.grid(axis="x"); ax.set_axisbelow(True)
    save(fig, "fig03_driver_overperformance.png")

def fig_variance():
    v = pd.read_csv(RES / "b_variance_components.csv"); labels = ["Qualifying gap\nto pole", "Race finish\n(share of field)", "Positions gained\nvs grid"]
    fig, ax = plt.subplots(figsize=(7.4, 3.9)); left = np.zeros(3)
    for col, name, c in [("share_team_season", "Machinery (team-season)", RED), ("share_driver", "Driver", "#FFFFFF"), ("share_resid", "Race-to-race noise", "#3A3C41")]:
        ax.barh(labels, v[col] * 100, left=left, color=c, label=name, height=.58)
        for i, s in enumerate(v[col] * 100):
            if s > 4: ax.text(left[i] + s / 2, i, f"{s:.0f}%", ha="center", va="center", color=BG if c == "#FFFFFF" else TXT, fontweight="bold")
        left += v[col].values * 100
    ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("Share of variance (mixed-effects model)"); ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(.5, -.2))
    ax.set_title("Driver or machine?"); save(fig, "fig04_variance_components.png")

def fig_circuits():
    c = pd.read_csv(RES / "c_circuit_table.csv").sort_values("slope"); fig, ax = plt.subplots(figsize=(7.2, 7.4)); y = np.arange(len(c))
    ax.hlines(y, c.slope_lo, c.slope_hi, color="#5A5C62", lw=2); ax.scatter(c.slope, y, color=[RED if t == "STREET" else TXT for t in c.type], s=34, zorder=3)
    ax.axvline(c.slope.mean(), color=MUTE, lw=1, ls="--"); ax.set_yticks(y); ax.set_yticklabels(c.circuit)
    ax.set_xlabel("Finishing positions gained per grid position behind (slope, 95% CI)"); ax.set_title("Circuit DNA: how strongly the grid carries over")
    ax.grid(axis="x"); ax.set_axisbelow(True); ax.text(.99, .02, "red = street circuit", transform=ax.transAxes, ha="right", color=RED); save(fig, "fig05_circuit_slopes.png")

def fig_chaos():
    r = pd.read_csv(RES / "d_race_chaos.csv"); b = pd.read_csv(RES / "d_incident_bins.csv")
    fig, axs = plt.subplots(1, 2, figsize=(10.6, 4.2), gridspec_kw={"width_ratios": [1, 1.3]})
    axs[0].bar(b.incident_bin.astype(str), b.mean_abs_move, color=["#4A4C52"] * 3 + [RED], width=.62)
    for i, v in enumerate(b.mean_abs_move): axs[0].text(i, v + .05, f"{v:.2f}", ha="center", color=TXT)
    axs[0].set_xlabel("Incident retirements in the race"); axs[0].set_ylabel("Mean |grid - finish| among finishers"); axs[0].set_title("More crashes, more shuffling")
    rng = np.random.default_rng(1); jit = rng.uniform(-.18, .18, len(r))
    axs[1].scatter(r.n_incident + jit, r.mean_abs_move, s=14, color="#7A7C82", alpha=.7); 
    top = r.nlargest(4, "mean_abs_move")
    for t in top.itertuples(): axs[1].annotate(t.race, (t.n_incident, t.mean_abs_move), xytext=(5, 4), textcoords="offset points", color=TXT, fontsize=8.5)
    m, b0 = np.polyfit(r.n_incident, r.mean_abs_move, 1); xs = np.array([0, r.n_incident.max()]); axs[1].plot(xs, m * xs + b0, color=RED, lw=2)
    axs[1].set_xlabel("Incident retirements (jittered)"); axs[1].set_title("All 273 races"); axs[1].grid(True)
    save(fig, "fig06_chaos.png")

def fig_diagnostics():
    d = pd.read_csv(RES / "a_m3_oos_residuals.csv"); g = pd.read_csv(RES / "a_resid_by_grid.csv")
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.7))
    axs[0].scatter(d.pred, d.finish_pos - d.pred, s=5, color="#8E9096", alpha=.45); axs[0].axhline(0, color=RED, lw=1.5); axs[0].set_xlabel("Predicted finish"); axs[0].set_ylabel("Residual"); axs[0].set_title("Residuals vs predicted")
    axs[1].bar(g.grid_pos, g["std"], color="#4A4C52"); axs[1].set_xlabel("Grid position"); axs[1].set_ylabel("Residual SD"); axs[1].set_title("Residual spread by grid slot")
    stats.probplot(d.finish_pos - d.pred, dist="norm", plot=axs[2]); axs[2].get_lines()[0].set(color="#8E9096", markersize=3); axs[2].get_lines()[1].set(color=RED)
    axs[2].set_title("Normal Q-Q"); axs[2].set_xlabel("Theoretical quantiles"); axs[2].set_ylabel("")
    save(fig, "fig07_diagnostics.png")

def fig_teammates():
    c = pd.read_csv(RES / "b_career_h2h.csv").sort_values("mean_quali_edge_pct"); fig, ax = plt.subplots(figsize=(7.2, 7.6)); y = np.arange(len(c))
    ax.hlines(y, c.q_lo, c.q_hi, color="#5A5C62", lw=2); ax.scatter(c.mean_quali_edge_pct, y, color=[RED if (l > 0 or h < 0) else TXT for l, h in zip(c.q_lo, c.q_hi)], s=30, zorder=3)
    ax.axvline(0, color=MUTE, lw=1); ax.set_yticks(y); ax.set_yticklabels(c.driver); ax.set_xlabel("Average qualifying edge over teammates (% of lap time, 95% CI)")
    ax.set_title("Teammate head-to-head in qualifying"); ax.grid(axis="x"); ax.set_axisbelow(True); save(fig, "fig08_teammate_qualifying.png")

if __name__ == "__main__":
    for f in [fig_heatmap, fig_models, fig_drivers, fig_variance, fig_circuits, fig_chaos, fig_diagnostics, fig_teammates]: f()
    print("figures:", sorted(p.name for p in FIG.glob("*.png")))
