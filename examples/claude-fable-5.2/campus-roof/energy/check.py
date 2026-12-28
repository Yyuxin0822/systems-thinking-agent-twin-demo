"""Validate the exported design. Reads graph.json, ledger.json, results.json; writes checks.txt.

Run after build.py:  python3 check.py
These are local checks only: no official DTDL parser was run and nothing was imported into Azure.
"""
import json
import math
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, "graph.json")))
L = json.load(open(os.path.join(HERE, "ledger.json")))
R = json.load(open(os.path.join(HERE, "results.json")))
BUNDLED = json.load(open(os.path.join(HERE, "model.json")))
P, D, K, PV, B = R["params"], R["design"], R["kpi"], R["pv"], R["building"]

lines, counts = [], defaultdict(int)


def rec(status, name, detail=""):
    counts[status] += 1
    lines.append(f"[{status:8s}] {name}" + (f" -- {detail}" if detail else ""))


def check(ok, name, detail=""):
    rec("PASS" if ok else "FAIL", name, detail)


def section(t):
    lines.append("")
    lines.append(f"== {t} ==")


twins = G["digitalTwinsGraph"]["digitalTwins"]
rels = G["digitalTwinsGraph"]["relationships"]
NS = "dtmi:com:example:"
ROLES = {NS + r + ";2" for r in ("InputTwin", "ProcessTwin", "OutputTwin")}
BMODEL = NS + "SpatiotemporalBoundary;2"
by_id = {t["$dtId"]: t for t in twins}
bnd = [t for t in twins if t["$metadata"]["$model"] == BMODEL]
assets = [t for t in twins if t["$metadata"]["$model"] in ROLES]

# ------------------------------------------------------------------ structure
section("1. Export structure (local checks against the bundled model.json)")
check(G["digitalTwinsFileInfo"] == {"fileVersion": "1.0.0"}, "Explorer envelope fileVersion 1.0.0")
check(G["digitalTwinsModels"] == BUNDLED, "digitalTwinsModels equals the bundled model.json definitions")
model_ids = {m["@id"] for m in BUNDLED}
check(all(t["$metadata"]["$model"] in model_ids for t in twins), "every twin references an exact model ID")
check(len(by_id) == len(twins), "twin IDs unique", f"{len(twins)} twins")
check(len({r["$relationshipId"] for r in rels}) == len(rels), "relationship IDs unique", f"{len(rels)} relationships")
check(len(bnd) == 1 and bnd[0].get("isEnvironment") is True and bnd[0].get("spaceExtent") and bnd[0].get("period"),
      "exactly one SpatiotemporalBoundary with spaceExtent, period, isEnvironment")
bnd = bnd[0]
check(all(set(t) <= {"$dtId", "$metadata", "name", "displayName", "system", "stock"} for t in assets),
      "asset twins carry only declared properties")
check(all(isinstance(t.get(k), str) and t[k] for t in assets for k in ("name", "displayName", "system")),
      "asset twins have name, displayName, system strings")
check(all(len(t["displayName"]) <= 30 for t in assets), "twin displayName <= 30 characters")

allowed = {"flowsTo": {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "name", "system", "flow"},
           "spatiallyContains": {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"},
           "boundedBy": {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"},
           "boundaryExchange": {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "direction",
                                "system", "quantityName", "displayName", "value", "unit"}}
ok_names = all(r["$relationshipName"] in allowed and set(r) == allowed[r["$relationshipName"]] for r in rels)
check(ok_names, "relationships use declared names and exactly the declared properties")
ok_ends = True
for r in rels:
    s, t, n = by_id.get(r["$sourceId"]), by_id.get(r["$targetId"]), r["$relationshipName"]
    if s is None or t is None:
        ok_ends = False
    elif n in ("flowsTo", "spatiallyContains"):
        ok_ends &= s in assets and t in assets
    elif n == "boundedBy":
        ok_ends &= s in assets and t is bnd
    elif n == "boundaryExchange":
        ok_ends &= s is bnd and t in assets
check(ok_ends, "relationship endpoints exist and match declared source/target types")

flows, stocks, flow_ok, stock_ok = {}, {}, True, True
dup = False
for r in rels:
    if r["$relationshipName"] == "flowsTo":
        for fid, q in r["flow"].items():
            dup |= fid in flows
            flows[fid] = (r["$sourceId"], r["$targetId"], q)
            flow_ok &= set(q) == {"quantityName", "displayName", "value", "unit"} and \
                isinstance(q["value"], (int, float)) and math.isfinite(q["value"]) and q["value"] >= 0 and \
                len(q["displayName"]) <= 30 and q["unit"] == "kWh/year"
for t in assets:
    for sid, q in t.get("stock", {}).items():
        dup |= sid in stocks or sid in flows
        stocks[sid] = (t["$dtId"], q)
        stock_ok &= set(q) == {"quantityName", "displayName", "opening", "closing", "unit"} and \
            all(isinstance(q[k], (int, float)) and math.isfinite(q[k]) for k in ("opening", "closing")) and \
            len(q["displayName"]) <= 30 and q["unit"] == "kWh"
check(flow_ok and len(flows) > 0, "flow map entries populated: names, finite nonnegative values, kWh/year",
      f"{len(flows)} flows")
check(stock_ok and len(stocks) > 0, "stock map entries populated: names, finite opening/closing, kWh",
      f"{len(stocks)} stocks")
check(not dup, "stock and flow IDs unique across the graph")
exch = [r for r in rels if r["$relationshipName"] == "boundaryExchange"]
check(all(r["direction"] in ("inflow", "outflow") and math.isfinite(r["value"]) and r["value"] >= 0
          and len(r["displayName"]) <= 30 for r in exch),
      "boundary exchanges: valid direction, finite nonnegative value", f"{len(exch)} exchanges")

contains = [(r["$sourceId"], r["$targetId"]) for r in rels if r["$relationshipName"] == "spatiallyContains"]
site = [r["$sourceId"] for r in rels if r["$relationshipName"] == "boundedBy"]
check(len(site) == 1, "one site twin linked to the boundary with boundedBy")
site = site[0]
inside = {c for p_, c in contains} | {site}
check(all(p_ == site for p_, c in contains) and len({c for _, c in contains}) == len(contains),
      "containment is a single-level tree under the site twin (no cycles)")
check("stock" not in by_id[site] and not any(site in (s, t) for s, t, _ in flows.values())
      and not any(r["$targetId"] == site for r in exch), "no stocks, flows or exchanges on the site container")
exp_flows = {f for f, (s, t, _) in flows.items() if s in inside or t in inside}
exp_stocks = {s for s, (tid, _) in stocks.items() if tid in inside}
check(set(bnd["flowIds"]) == exp_flows and all(v is True for v in bnd["flowIds"].values()),
      "boundary flowIds = every flow with an end inside")
check(set(bnd["stockIds"]) == exp_stocks and all(v is True for v in bnd["stockIds"].values()),
      "boundary stockIds = every stock inside")
bsd = bnd["boundarySystemDefinition"]
check(list(bsd) == ["energy"] and bsd["energy"] == {"flowUnit": "kWh/year", "stockUnit": "kWh", "flowToStockFactor": 1.0},
      "one boundarySystemDefinition entry for the requested system")
check(all(t["system"] == "energy" for t in assets) and
      all(r["system"] == "energy" for r in rels if "system" in r), "all twins and flows use system 'energy'")
check(all(r["$targetId"] in inside for r in exch), "boundary exchanges attach to on-site assets only")
rec("UNTESTED", "official DTDL parser validation and Azure Digital Twins import", "not run in this environment")

# ------------------------------------------------------------------ balances
section("2. Energy balance per asset, from graph.json (kWh/year; in - out - stock change)")
TOL = 1.0  # kWh/year; values are rounded to 0.1 kWh in the export
net = defaultdict(lambda: [0.0, 0.0])
for fid, (s, t, q) in flows.items():
    net[s][1] += q["value"]
    net[t][0] += q["value"]
for r in exch:
    net[r["$targetId"]][0 if r["direction"] == "inflow" else 1] += r["value"]
dstock = defaultdict(float)
for sid, (tid, q) in stocks.items():
    dstock[tid] += (q["closing"] - q["opening"]) * bsd["energy"]["flowToStockFactor"]
for t in assets:
    tid = t["$dtId"]
    if tid == site:
        continue
    i, o = net[tid]
    if tid not in inside:
        rec("INFO", f"{tid} (off-site, not balanced)", f"supplies {o:,.1f}")
        continue
    resid = i - o - dstock[tid]
    check(abs(resid) <= TOL, f"{tid} balance", f"in {i:,.1f}  out {o:,.1f}  dStock {dstock[tid]:.1f}  residual {resid:+.2f}")

section("3. Boundary balance")
b_in = sum(r["value"] for r in exch if r["direction"] == "inflow") + \
    sum(q["value"] for s, t, q in flows.values() if s not in inside and t in inside)
b_out = sum(r["value"] for r in exch if r["direction"] == "outflow") + \
    sum(q["value"] for s, t, q in flows.values() if s in inside and t not in inside)
b_ds = sum(dstock[t] for t in inside)
check(abs(b_in - b_out - b_ds) <= 3.0, "whole-boundary energy balance",
      f"in {b_in:,.1f}  out {b_out:,.1f}  dStock {b_ds:.1f}  residual {b_in - b_out - b_ds:+.2f}")
rec("INFO", "PV array balance closes by construction", "exc-pv-losses is a closure term, not an independent estimate")

# ------------------------------------------------------------------ agreement
section("4. Export agrees with ledger and calculations")
check(set(L["flows"]) == set(flows) and all(abs(L["flows"][f]["value"] - flows[f][2]["value"]) < 1e-9 and
                                              L["flows"][f]["source"] == flows[f][0] and
                                              L["flows"][f]["target"] == flows[f][1] for f in flows),
      "ledger flows match graph flows (IDs, endpoints, values)")
check(set(L["stocks"]) == set(stocks) and all(L["stocks"][s]["opening"] == stocks[s][1]["opening"] and
                                                L["stocks"][s]["closing"] == stocks[s][1]["closing"] for s in stocks),
      "ledger stocks match graph stocks")
ex_by = {r["$relationshipId"]: r for r in exch}
check(set(L["exchanges"]) == set(ex_by) and all(L["exchanges"][x]["value"] == ex_by[x]["value"] and
                                                 L["exchanges"][x]["direction"] == ex_by[x]["direction"] for x in ex_by),
      "ledger exchanges match graph exchanges")
fv = {f: q["value"] for f, (_, _, q) in flows.items()}
pairs = [("cr-en-flw-pv-dc", D["pv_dc"]), ("cr-en-flw-pv-ac", D["pv_ac"]),
         ("cr-en-flw-grid-import", R["grid_import_design"]), ("cr-en-flw-hp-elec-cool", D["elec_cool"]),
         ("cr-en-flw-hp-elec-heat", D["elec_heat"]), ("cr-en-flw-other-loads", B["other_loads"]),
         ("cr-en-flw-zone-cooling", D["cool_th"]), ("cr-en-flw-zone-heating", D["heat_th"]),
         ("cr-en-flw-roof-south-gain", D["south"]["gain"]), ("cr-en-flw-roof-south-loss", D["south"]["loss"]),
         ("cr-en-flw-roof-north-gain", D["north"]["gain"]), ("cr-en-flw-roof-north-loss", D["north"]["loss"]),
         ("cr-en-flw-pv-roof-heat", abs(D["pv_to_roof"]))]
check(len(pairs) == len(flows) and all(abs(fv[f] - v) <= 0.051 for f, v in pairs),
      "every exported flow equals its results.json value (to 0.1 kWh)")
graph_saving = R["grid_import_baseline"] - fv["cr-en-flw-grid-import"]
check(abs(graph_saving - K["saving_total_y1"]) <= 0.2 and abs(L["kpi"]["primary"]["year1"] - K["saving_total_y1"]) <= 0.051,
      "KPI recomputed from exported grid import equals reported saving",
      f"{R['grid_import_baseline']:,.1f} - {fv['cr-en-flw-grid-import']:,.1f} = {graph_saving:,.1f} kWh/year")
check(all(u.get("reason") and u.get("id") for u in L["unresolved"]) and len(L["schemaLimitations"]) > 0,
      "unresolved quantities and schema limitations recorded in ledger.json", f"{len(L['unresolved'])} unresolved")

# ------------------------------------------------------------------ goal
section("5. Goal")
T = K["target"]
check(K["saving_total_y1"] >= T, "GOAL: building grid electricity saved vs dark roof >= 16,900 kWh/year (year 1)",
      f"{K['saving_total_y1']:,.0f} kWh/year = cool roof and PV shading {K['saving_demand']:,.0f} + PV {K['pv_ac_y1']:,.0f}")
check(K["saving_total_eol"] >= T, "goal still met in year 25 (0.5 %/year PV degradation)",
      f"{K['saving_total_eol']:,.0f} kWh/year")
check(K["saving_demand"] >= T, "strict reading: demand-side saving alone (PV not counted) >= 16,900 kWh/year",
      f"{K['saving_demand']:,.0f} kWh/year; the roof finish alone cannot reach the goal in this climate")

# ------------------------------------------------------------------ evidence
section("6. Physical plausibility and performance evidence")
ghi = R["climate"]["ghi_annual_kwh_m2"]
check(1300 <= ghi <= 1500, "annual GHI in the range published for the Chicago area (1,300-1,500 kWh/m2)", f"{ghi:.0f}")
ratio = PV["poa_south_kwh_m2"] / ghi
check(1.05 <= ratio <= 1.15, "south 20 degree plane / horizontal irradiation ratio 1.05-1.15 at 42 N", f"{ratio:.3f}")
check(0.70 <= PV["poa_north_kwh_m2"] / ghi <= 0.90, "north 20 degree plane / horizontal ratio 0.70-0.90",
      f"{PV['poa_north_kwh_m2'] / ghi:.3f}")
y = PV["specific_yield_kwh_per_kwp"]
check(1150 <= y <= 1400, "PV specific yield within typical fixed-tilt range for the US upper Midwest "
      "(1,150-1,400 kWh/kWp)", f"{y:.0f} kWh/kWp")
check(0.75 <= PV["performance_ratio"] <= 0.86, "PV performance ratio 0.75-0.86", f"{PV['performance_ratio']:.3f}")
v = R["variants"]["cool S / cool N"]
area = 2 * P["area_plane"]
cs, hp = v["saving_cool"] / area, -v["saving_heat"] * P["cop_heat"] / area
check(0.5 <= cs <= 5.0, "cool-roof cooling electricity saving per m2 within the range reported for cold-climate "
      "commercial roofs (about 0.5-5 kWh/m2/year)", f"{cs:.2f} kWh/m2/year")
check(0.5 <= hp <= 6.0, "cool-roof heating penalty (heat) per m2 plausible (0.5-6 kWh_th/m2/year)", f"{hp:.2f}")
# independent closed-form check of the hourly solver on the north plane
h_r = 4 * P["emittance"] * 5.670e-8 * 283.0 ** 3
up = 1.0 / (1.0 / P["u_roof"] - 1.0 / (P["h_conv"] + h_r))
dq_closed = up * (R["albedo_north"] - P["albedo_dark"]) * PV["poa_north_kwh_m2"] / (P["h_conv"] + h_r + up) * P["area_plane"]
bn, dn = R["baseline"]["north"], D["north"]
dq_model = (bn["gain"] - bn["loss"]) - (dn["gain"] - dn["loss"])
check(abs(dq_closed - dq_model) / dq_closed < 0.01, "independent closed-form check of roof heat-flux change (north plane)",
      f"closed form {dq_closed:,.0f} vs hourly model {dq_model:,.0f} kWh_th/year")
check(D["cool_th"] > 0 and D["heat_th"] > 0, "roof-attributable cooling and heating duties are positive")

# ------------------------------------------------------------------ constraints
section("7. Spatial, socio-economic and environmental constraints")
ridge, slope_len, setback = 50.0, 20.0, 0.9
usable = (ridge - 2 * setback) * (slope_len - 2 * setback)
check(PV["module_area_m2"] <= usable, "PV array fits the south plane inside 0.9 m fire/maintenance setbacks "
      "(assumed 50 m x 20 m plane)", f"{PV['module_area_m2']:.1f} m2 of {usable:.0f} m2 usable ({100 * PV['module_area_m2'] / usable:.1f} %)")
check(PV["inverter_kw_ac"] <= B["min_load_kw"], "all PV output self-consumed: inverter AC rating <= assumed minimum building load",
      f"{PV['inverter_kw_ac']:.0f} kW <= {B['min_load_kw']:.1f} kW (assumption A11/A12)")
check(PV["kwp"] / PV["inverter_kw_ac"] <= 1.25, "inverter DC/AC ratio <= 1.25 (clipping negligible)",
      f"{PV['kwp'] / PV['inverter_kw_ac']:.2f}")
load_kpa = (21.5 / P["module_area"] + 2.5) * 9.81 / 1000.0
rec("UNTESTED", "roof structure can carry the PV dead load and wind uplift",
    f"added dead load about {load_kpa:.2f} kPa over {PV['module_area_m2']:.0f} m2; needs a structural engineer's check")
ECON = dict(pv_usd_per_wdc=2.20, coating_premium_usd_m2=2.0, elec_usd_kwh=0.13, om_usd_kwp_yr=18.0,
            grid_kgco2_kwh=0.40, pv_embodied_kgco2_kwp=700.0)
capex = PV["kwp"] * 1000 * ECON["pv_usd_per_wdc"] + area * ECON["coating_premium_usd_m2"]
mean_saving = 0.5 * (K["saving_total_y1"] + K["saving_total_eol"])
annual = mean_saving * ECON["elec_usd_kwh"] - PV["kwp"] * ECON["om_usd_kwp_yr"]
payback = capex / annual
check(payback <= P["life_years"], "simple payback within the 25-year PV life (indicative prices, no incentives)",
      f"capex ${capex:,.0f}, net saving ${annual:,.0f}/year, payback {payback:.1f} years")
co2 = K["saving_total_y1"] * ECON["grid_kgco2_kwh"] / 1000
emb = PV["kwp"] * ECON["pv_embodied_kgco2_kwp"] / 1000
check(emb / co2 <= 5, "carbon payback of PV embodied emissions <= 5 years (indicative factors)",
      f"avoids {co2:.1f} tCO2e/year at 0.40 kg/kWh; embodied about {emb:.1f} tCO2e; payback {emb / co2:.1f} years")
pk_b, pk_d = R["baseline"]["peak_cool_w_per_m2"], D["peak_cool_w_per_m2"]
red = 1 - (pk_d["south"] + pk_d["north"]) / (pk_b["south"] + pk_b["north"])
check(red > 0, "co-benefit: peak roof heat gain in cooling hours reduced", f"{100 * red:.0f} % lower than dark roof "
      f"({pk_b['south']:.1f}/{pk_b['north']:.1f} -> {pk_d['south']:.1f}/{pk_d['north']:.1f} W/m2 south/north)")
check(v["saving_heat"] < 0, "trade-off recorded: cool finish raises heating electricity",
      f"{-v['saving_heat']:,.0f} kWh/year heating penalty against {v['saving_cool']:,.0f} kWh/year cooling saving")
rec("UNTESTED", "glare toward neighbouring buildings from the white south plane and modules", "no site context given")
rec("UNTESTED", "utility interconnection approval and campus electrical capacity", "no utility or campus data given")

# ------------------------------------------------------------------ sensitivity
section("8. Sensitivity (frozen design, one assumption changed)")
for name, s in R["sensitivity"].items():
    check(s["meets_y1"] and s["meets_eol"], f"sensitivity: {name}",
          f"demand {s['saving_demand']:,.0f}, total year 1 {s['saving_total_y1']:,.0f}, year 25 {s['saving_total_eol']:,.0f} kWh/year")

lines.insert(0, "Campus roof energy system - validation report (generated by check.py)")
lines.append("")
lines.append("SUMMARY: " + ", ".join(f"{counts[k]} {k}" for k in ("PASS", "FAIL", "UNTESTED", "INFO")))
fails = [l for l in lines if l.startswith("[FAIL")]
lines.append("FAILED CHECKS:" if fails else "FAILED CHECKS: none")
lines.extend(fails)
txt = "\n".join(lines) + "\n"
open(os.path.join(HERE, "checks.txt"), "w").write(txt)
print(txt)
