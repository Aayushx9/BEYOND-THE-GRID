// Builds BEYOND_THE_GRID.pptx from real results (results/key_numbers.json, presentation/deck_data.json, notes.json).
const pptxgen = require("pptxgenjs");
const path = require("path");
const fs = require("fs");
const { applyTheme } = require("./apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const K = JSON.parse(fs.readFileSync(path.join(ROOT, "results/key_numbers.json")));
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "deck_data.json")));
const N = JSON.parse(fs.readFileSync(path.join(__dirname, "notes.json")));
const OUT = path.join(__dirname, "BEYOND_THE_GRID.pptx");

// Dark slot is lt1 so the background scheme colour is the near-black and text1 is white.
const THEME = { name: "Beyond the Grid", headFontFace: "Arial Narrow", bodyFontFace: "Arial",
  colors: { dk1: "F3F3F1", lt1: "111214", dk2: "9A9DA3", lt2: "1C1D20", accent1: "E2231A", accent2: "F3F3F1", accent3: "6E7178", accent4: "4A4D53", accent5: "2B2D32", accent6: "9A9DA3", hlink: "E2231A", folHlink: "9A9DA3" } };
const HEX = { red: "E2231A", white: "F3F3F1", mute: "9A9DA3", grey: "4A4D53", line: "2B2D32", surf: "1C1D20", bg: "111214" };

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Beyond the Grid"; pres.author = "Aayush";
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: "OPEN", background: { color: C.background1 }, objects: [] });
pres.defineSlideMaster({ title: "CONTENT", background: { color: C.background1 },
  objects: [
    { rect: { x: 0.5, y: 0.32, w: 0.9, h: 0.05, fill: { color: HEX.red } } },
    { text: { text: "BEYOND THE GRID", options: { x: 0.5, y: 5.22, w: 3, h: 0.25, fontSize: 9, bold: true, color: C.text2, margin: 0, isTextBox: true } } },
  ],
  slideNumber: { x: 9.0, y: 5.22, w: 0.5, h: 0.25, fontSize: 9, color: C.text2, align: "right" },
  placeholders: [{ placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.45, w: 9, h: 0.8, fontSize: 32, bold: true, color: C.text1, margin: 0, valign: "top" }, text: "" } }] });

const big = (s, o) => s.addText(o.t, Object.assign({ isTextBox: true, margin: 0, color: C.text1, bold: true, fontFace: THEME.headFontFace }, o));
const body = (s, t, o) => s.addText(t, Object.assign({ isTextBox: true, margin: 0, fontSize: 14, color: C.text2, fontFace: THEME.bodyFontFace, valign: "top" }, o));
const chartBase = { catAxisLabelColor: HEX.mute, valAxisLabelColor: HEX.mute, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, catAxisLabelFontFace: "Arial", valAxisLabelFontFace: "Arial",
  valGridLine: { color: HEX.line, size: 0.5 }, catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false, dataLabelColor: HEX.white, dataLabelFontSize: 11, dataLabelFontFace: "Arial", showLegend: false, plotArea: { fill: { color: HEX.bg } } };
const f2 = x => x.toFixed(2), pc = x => Math.round(x * 100);
const DM = K.diffs.walk_forward["CV 2017-2024"]["M3|M1"];
const vcF = K.vc["Race finish (share of field)"], vcQ = K.vc["Qualifying gap to pole (%)"];

// 1. Title
let s = pres.addSlide({ masterName: "OPEN" });
big(s, { t: "BEYOND", x: 0.5, y: 0.7, w: 5.2, h: 1.1, fontSize: 66 });
big(s, { t: "THE", x: 0.5, y: 1.62, w: 5.2, h: 1.1, fontSize: 66 });
big(s, { t: "GRID", x: 0.5, y: 2.54, w: 5.2, h: 1.1, fontSize: 66, color: C.accent1 });
body(s, "The hidden variables of Formula 1 performance", { x: 0.5, y: 3.72, w: 4.9, h: 0.6, fontSize: 17, color: C.text1 });
body(s, "What determines a Formula 1 race result?", { x: 0.5, y: 4.4, w: 5, h: 0.4, fontSize: 14 });
body(s, "STAT 5600 final project  |  Aayush  |  CU Boulder", { x: 0.5, y: 5.05, w: 5.5, h: 0.3, fontSize: 10 });
// Dumbbell chart: grid slot (ring) vs finish (dot), one aligned row per driver, Singapore GP 2026 (verified, see build_cover_data.py)
const CV = JSON.parse(fs.readFileSync(path.join(__dirname, "cover_data.json")));
const TEAM = { "Red Bull Racing": "3671C6", "Ferrari": "E8002D", "Mercedes": "27C5B0", "McLaren": "FF8000", "Racing Bulls": "6692FF", "Aston Martin": "229971", "Alpine": "2293D1", "Williams": "64C4FF", "Audi": "B8BCC2", "Haas F1 Team": "8A8E94", "Cadillac": "D9DBDE" };
const ROWH = 0.19, TOP = 0.78, NAMEX = 5.0, X0 = 6.55, STEP = 0.1295, px = p => X0 + (p - 1) * STEP;
const rowsSorted = CV.rows.slice().sort((a, b) => a.finish - b.finish);
const cy = i => TOP + i * ROWH + ROWH / 2;
// legend
const LY = 0.3;
s.addShape(pres.shapes.OVAL, { x: 5.0, y: LY - 0.07, w: 0.14, h: 0.14, fill: { color: C.background1 }, line: { color: HEX.white, width: 1.5 } });
body(s, "Grid slot", { x: 5.2, y: LY - 0.11, w: 0.8, h: 0.22, fontSize: 10, color: C.text1, valign: "middle" });
s.addShape(pres.shapes.OVAL, { x: 6.1, y: LY - 0.05, w: 0.1, h: 0.1, fill: { color: HEX.red }, line: { type: "none" } });
body(s, "Finish", { x: 6.27, y: LY - 0.11, w: 0.6, h: 0.22, fontSize: 10, color: C.text1, valign: "middle" });
s.addShape(pres.shapes.LINE, { x: 6.95, y: LY, w: 0.25, h: 0, line: { color: HEX.white, width: 2.25 } });
body(s, "Gained", { x: 7.26, y: LY - 0.11, w: 0.6, h: 0.22, fontSize: 10, color: C.text1, valign: "middle" });
s.addShape(pres.shapes.LINE, { x: 7.95, y: LY, w: 0.25, h: 0, line: { color: "6E7178", width: 2.25 } });
body(s, "Lost", { x: 8.26, y: LY - 0.11, w: 0.5, h: 0.22, fontSize: 10, color: C.text1, valign: "middle" });
// axis ticks and not-classified band
s.addShape(pres.shapes.RECTANGLE, { x: px(19.5), y: TOP, w: px(22.5) - px(19.5), h: ROWH * 22, fill: { color: C.background2 }, line: { type: "none" } });
[1, 5, 10, 15, 20].forEach(t => { s.addShape(pres.shapes.LINE, { x: px(t), y: TOP, w: 0, h: ROWH * 22, line: { color: HEX.line, width: 0.5 } });
  body(s, String(t), { x: px(t) - 0.2, y: TOP - 0.2, w: 0.4, h: 0.18, fontSize: 9, align: "center", color: C.text2 }); });
body(s, "Position", { x: NAMEX + 0.1, y: TOP - 0.2, w: 1.2, h: 0.18, fontSize: 9, color: C.text2 });
rowsSorted.forEach((r, i) => { const y = cy(i);
  s.addShape(pres.shapes.LINE, { x: NAMEX, y: TOP + (i + 1) * ROWH, w: 4.75, h: 0, line: { color: HEX.line, width: 0.4 } }); });
rowsSorted.forEach((r, i) => { const y = cy(i), gx = px(r.grid), fx = px(r.finish), gained = r.grid - r.finish;
  s.addShape(pres.shapes.RECTANGLE, { x: NAMEX, y: y - 0.065, w: 0.04, h: 0.13, fill: { color: TEAM[r.team] }, line: { type: "none" } });
  body(s, r.surname, { x: NAMEX + 0.1, y: y - 0.1, w: 1.35, h: 0.2, fontSize: 10.5, color: C.text1, valign: "middle", bold: false });
  if (gained !== 0) s.addShape(pres.shapes.LINE, { x: Math.min(gx, fx), y, w: Math.abs(gx - fx), h: 0, line: { color: gained > 0 ? HEX.white : "6E7178", width: gained > 0 ? 2.25 : 1.75 } });
  s.addShape(pres.shapes.OVAL, { x: gx - 0.075, y: y - 0.075, w: 0.15, h: 0.15, fill: { color: C.background1 }, line: { color: HEX.white, width: 1.5 } });
  s.addShape(pres.shapes.OVAL, { x: fx - 0.05, y: y - 0.05, w: 0.1, h: 0.1, fill: { color: HEX.red }, line: { type: "none" } });
  if (r.status === "NC" || r.status === "RET") body(s, r.status, { x: Math.max(fx, gx) + 0.12, y: y - 0.09, w: 0.4, h: 0.18, fontSize: 9, color: HEX.red, bold: true, valign: "middle" }); });
body(s, `${CV.season} ${CV.race}, ${CV.circuit} (round ${CV.round})`, { x: NAMEX, y: 5.03, w: 4.8, h: 0.2, fontSize: 10, color: C.text1 });
body(s, "Ordered by finish. RET: retired but classified. NC: not classified. Russell: grid penalty. Alonso, Stroll, Hadjar: pit-lane starts. Source: formula1.com official grid and classification.", { x: NAMEX, y: 5.23, w: 4.8, h: 0.32, fontSize: 7.5 });
s.addNotes(N["1"]);

// 2. The question
s = pres.addSlide({ masterName: "CONTENT" });
big(s, { t: "The question", x: 0.5, y: 0.5, w: 9, h: 0.7, fontSize: 32, valign: "top" });
big(s, { t: "Starting position isn't everything.", x: 0.5, y: 1.4, w: 4.4, h: 1.5, fontSize: 36, valign: "top" });
big(s, { t: `${pc(K.A.r2_grid_only)}%`, x: 0.5, y: 3.15, w: 2.2, h: 0.9, fontSize: 60, color: C.accent1 });
body(s, "of finishing-position variance is explained by the grid. The rest is driver, car, circuit and race conditions.", { x: 0.5, y: 4.05, w: 4.2, h: 0.8, fontSize: 13 });
const blocks = [["Driver", "Skill, consistency, race craft"], ["Car", "Machinery and reliability"], ["Circuit", "Overtaking, layout, grid value"], ["Conditions", "Incidents and race disruptions"]];
blocks.forEach((b, i) => { const y = 1.4 + i * 0.92;
  s.addShape(pres.shapes.RECTANGLE, { x: 5.4, y, w: 4.1, h: 0.78, fill: { color: C.background2 }, line: { color: HEX.line, width: 0.75 } });
  s.addShape(pres.shapes.RECTANGLE, { x: 5.4, y, w: 0.07, h: 0.78, fill: { color: i === 1 ? HEX.red : HEX.grey }, line: { type: "none" } });
  big(s, { t: b[0], x: 5.65, y: y + 0.1, w: 3.7, h: 0.32, fontSize: 18 }); body(s, b[1], { x: 5.65, y: y + 0.43, w: 3.7, h: 0.28, fontSize: 12 }); });
s.addNotes(N["2"]);

// 3. The data
s = pres.addSlide({ masterName: "CONTENT" });
big(s, { t: "The data", x: 0.5, y: 0.5, w: 9, h: 0.7, fontSize: 32, valign: "top" });
[[K.n_races, "Grand Prix"], [K.n_rows.toLocaleString("en-US"), "driver starts"], [K.n_drivers, "drivers"], [K.n_constructors, "constructors"]].forEach((st, i) => {
  big(s, { t: String(st[0]), x: 0.5 + i * 1.55, y: 1.45, w: 1.5, h: 0.8, fontSize: 40 }); body(s, st[1], { x: 0.5 + i * 1.55, y: 2.2, w: 1.5, h: 0.3, fontSize: 12 }); });
s.addChart(pres.charts.BAR, [{ name: "Races", labels: D.seasons.labels, values: D.seasons.values }], Object.assign({}, chartBase, { x: 0.4, y: 2.75, w: 6.2, h: 2.35, barDir: "col", chartColors: D.seasons.labels.map(() => HEX.grey), showValue: true, dataLabelPosition: "outEnd", valAxisHidden: true, valGridLine: { style: "none" }, valAxisMaxVal: 28, barGapWidthPct: 40 }));
body(s, `Source: F1DB open dataset, ${K.dataset_tag}`, { x: 6.9, y: 1.45, w: 2.6, h: 0.5, fontSize: 12, color: C.text1 });
body(s, `Seasons ${K.first_year} to ${K.last_year}, cross-checked row by row against Ergast. 2025 and 2026 are not row-verified and are excluded from descriptive analyses.`, { x: 6.9, y: 2.0, w: 2.6, h: 1.2, fontSize: 11.5 });
body(s, "Features use only pre-race information. Validation trains on earlier seasons only, and tests enforce it.", { x: 6.9, y: 3.3, w: 2.6, h: 0.8, fontSize: 11.5 });
body(s, "Limit: no safety car or weather data. Chaos is measured through retirements.", { x: 6.9, y: 4.25, w: 2.6, h: 0.7, fontSize: 11.5, color: C.accent1 });
s.addNotes(N["3"]);

// 4. Expected vs actual
s = pres.addSlide({ masterName: "CONTENT" });
big(s, { t: "Expected vs. actual", x: 0.5, y: 0.5, w: 9, h: 0.7, fontSize: 32, valign: "top" });
s.addImage({ path: path.join(ROOT, "figures/fig01_grid_vs_finish.png"), x: 0.4, y: 1.3, w: 4.2, h: 3.62 });
body(s, "Error in finishing places, season-ahead validation 2017 to 2024", { x: 4.9, y: 1.3, w: 4.6, h: 0.3, fontSize: 12, color: C.text1 });
s.addChart(pres.charts.BAR, [{ name: "RMSE", labels: D.models.labels, values: D.models.values }], Object.assign({}, chartBase, { x: 4.8, y: 1.55, w: 4.8, h: 2.35, barDir: "bar", chartColors: [HEX.grey, HEX.grey, HEX.red, HEX.grey, HEX.grey], showValue: true, dataLabelFormatCode: "0.00", dataLabelPosition: "outEnd", valAxisHidden: true, valGridLine: { style: "none" }, valAxisMinVal: 3.5, valAxisMaxVal: 5.3, catAxisOrientation: "maxMin", barGapWidthPct: 45 }));
big(s, { t: `-${f2(Math.abs(DM.dRMSE))}`, x: 4.9, y: 3.98, w: 1.7, h: 0.8, fontSize: 40, color: C.accent1 });
body(s, `change in RMSE (places) from adding the car vs the grid-only line, 95% interval ${DM.dRMSE_lo.toFixed(2)} to ${DM.dRMSE_hi.toFixed(2)}. Driver and circuit history add almost nothing.`, { x: 6.6, y: 4.0, w: 2.9, h: 0.9, fontSize: 12 });
body(s, "2025 final test: frozen-specification (results seen in earlier iterations), partly verified.", { x: 4.9, y: 4.9, w: 4.6, h: 0.25, fontSize: 9 });
s.addNotes(N["4"]);

// 5. Driver vs machine
s = pres.addSlide({ masterName: "CONTENT" });
big(s, { t: "Driver vs. machine", x: 0.5, y: 0.5, w: 9, h: 0.7, fontSize: 32, valign: "top" });
body(s, "Share of variance by source (mixed-effects model)", { x: 0.5, y: 1.3, w: 5.2, h: 0.3, fontSize: 12, color: C.text1 });
s.addChart(pres.charts.BAR, [{ name: "Machinery (team-season)", labels: D.variance.labels, values: D.variance.team }, { name: "Driver", labels: D.variance.labels, values: D.variance.driver }, { name: "Noise", labels: D.variance.labels, values: D.variance.noise }],
  Object.assign({}, chartBase, { x: 0.4, y: 1.55, w: 5.4, h: 3.4, barDir: "bar", barGrouping: "percentStacked", chartColors: [HEX.red, HEX.white, HEX.line], showValue: false, showLegend: true, legendPos: "b", legendColor: HEX.mute, legendFontSize: 10, catAxisOrientation: "maxMin", valAxisHidden: true, valGridLine: { style: "none" }, barGapWidthPct: 50 }));
big(s, { t: `${pc(vcF[0])}%`, x: 6.2, y: 1.5, w: 1.6, h: 0.8, fontSize: 50, color: C.accent1 }); big(s, { t: `${pc(vcF[1])}%`, x: 8.0, y: 1.5, w: 1.5, h: 0.8, fontSize: 50 });
body(s, "team-season", { x: 6.2, y: 2.3, w: 1.6, h: 0.3, fontSize: 12 }); body(s, "driver", { x: 8.0, y: 2.3, w: 1.5, h: 0.3, fontSize: 12 });
body(s, "Race finishing position. In qualifying it is " + pc(vcQ[0]) + "% against " + pc(vcQ[1]) + "%.", { x: 6.2, y: 2.75, w: 3.3, h: 0.7, fontSize: 13 });
body(s, `Teammates share a car, so their gap is the cleanest read on the driver. ${K.quali_edge_top[0][0]} has the largest career qualifying edge.`, { x: 6.2, y: 3.6, w: 3.3, h: 1.1, fontSize: 13, color: C.text1 });
s.addNotes(N["5"]);

// 6. Circuits and chaos
s = pres.addSlide({ masterName: "CONTENT" });
big(s, { t: "Circuits and chaos", x: 0.5, y: 0.5, w: 9, h: 0.7, fontSize: 32, valign: "top" });
body(s, "Circuit DNA", { x: 0.5, y: 1.3, w: 3.5, h: 0.3, fontSize: 14, color: C.text1, bold: true });
big(s, { t: `p = ${f2(K.C.slope_permutation_p)}`, x: 0.5, y: 1.7, w: 3.6, h: 0.9, fontSize: 48 });
body(s, `Grid-to-finish slopes run from ${f2(K.slope_min)} (${K.cmin_label}) to ${f2(K.slope_max)} (${K.cmax_label}). Permutation test: that spread is within chance.`, { x: 0.5, y: 2.65, w: 3.6, h: 1.1, fontSize: 13 });
body(s, "Apparent driver specialists are mostly good or bad seasons, with only a small excess over chance.", { x: 0.5, y: 3.8, w: 3.6, h: 0.7, fontSize: 13 });
body(s, "Points scored per race by cars starting P11 or lower, by incident retirements", { x: 4.6, y: 1.3, w: 4.9, h: 0.5, fontSize: 12, color: C.text1 });
s.addChart(pres.charts.BAR, [{ name: "Points", labels: D.bins.labels, values: D.bins.points }], Object.assign({}, chartBase, { x: 4.5, y: 1.8, w: 5.0, h: 2.45, barDir: "col", chartColors: [HEX.grey, HEX.grey, HEX.grey, HEX.red], showValue: true, dataLabelFormatCode: "0.0", dataLabelPosition: "outEnd", valAxisHidden: true, valGridLine: { style: "none" }, valAxisMaxVal: 22, barGapWidthPct: 45 }));
big(s, { t: `+${f2(K.D.move_per_incident)}`, x: 4.6, y: 4.3, w: 1.5, h: 0.7, fontSize: 34, color: C.accent1 });
body(s, "places of reshuffling per incident retirement", { x: 6.1, y: 4.38, w: 3.4, h: 0.5, fontSize: 12 });
s.addNotes(N["6"]);

// 7. Takeaway
s = pres.addSlide({ masterName: "CONTENT" });
big(s, { t: "The takeaway", x: 0.5, y: 0.5, w: 9, h: 0.7, fontSize: 32, valign: "top" });
const rows = [[`${pc(K.A.r2_grid_only)}%`, "The grid sets the baseline", "Pole converts to a win " + pc(K.A.pole_win_rate) + "% of the time, yet most of the result stays open."],
  [`-${f2(Math.abs(DM.dRMSE))}`, "The car improves predictions", "Driver and circuit history add almost nothing. The 2025 test alone is too noisy to confirm."],
  [`${pc(vcF[0])}% vs ${pc(vcF[1])}%`, "Machine beats driver", "Team-season versus driver share of finishing-position variance."],
  [`+${f2(K.D.move_per_incident)}`, "Retirements reshuffle the order", "Circuit reputations and driver specialists are weaker than they sound."]];
rows.forEach((r, i) => { const y = 1.3 + i * 0.78;
  s.addShape(pres.shapes.LINE, { x: 0.5, y, w: 9, h: 0, line: { color: HEX.line, width: 0.75 } });
  big(s, { t: r[0], x: 0.5, y: y + 0.1, w: 2.6, h: 0.6, fontSize: 30, color: i === 1 ? C.accent1 : C.text1 }); big(s, { t: r[1], x: 3.2, y: y + 0.1, w: 3.2, h: 0.55, fontSize: 18, valign: "middle" });
  body(s, r[2], { x: 6.4, y: y + 0.1, w: 3.1, h: 0.6, fontSize: 11, valign: "middle" }); });
body(s, "Limits: no safety car or weather data. Teammates are not identical. The final test is a single season.", { x: 0.5, y: 4.5, w: 9, h: 0.4, fontSize: 12, color: C.accent1 });
s.addNotes(N["7"]);

pres.writeFile({ fileName: OUT }).then(() => applyTheme(OUT, THEME)).then(() => console.log("wrote", OUT));
