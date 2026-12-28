#!/usr/bin/env python3
"""Independent checks on the exported graph.json / ledger.json (reads the export, not the calc internals,
except for the cross-check against calc_results.json). Writes check_report.json. Exit code 1 if any check fails.
These are local checks only: no official DTDL parser run and no Azure Digital Twins import was performed.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
G = json.load(open(os.path.join(ROOT, "graph.json"))); L = json.load(open(os.path.join(ROOT, "ledger.json")))
R = json.load(open(os.path.join(ROOT, "calc_results.json"))); M = json.load(open(os.path.join(ROOT, "model.json")))
TW = G["digitalTwinsGraph"]["digitalTwins"]; RL = G["digitalTwinsGraph"]["relationships"]
NS = "dtmi:com:example:"; TOL = 1e-6
checks = []
def chk(cid, group, name, ok, detail, status=None):
    checks.append(dict(id=cid, group=group, name=name, status=status or ("pass" if ok else "fail"), detail=detail))

bnd = [t for t in TW if t["$metadata"]["$model"] == NS + "SpatiotemporalBoundary;2"]
assets = [t for t in TW if t not in bnd]; ids = [t["$dtId"] for t in TW]
B = bnd[0] if bnd else {}
site = [r["$sourceId"] for r in RL if r["$relationshipName"] == "boundedBy"]
inside = {r["$targetId"] for r in RL if r["$relationshipName"] == "spatiallyContains"}
flowrels = [r for r in RL if r["$relationshipName"] == "flowsTo"]
stocks = {sid: (t["$dtId"], s) for t in assets for sid, s in t.get("stock", {}).items()}
flows = {fid: (r["$sourceId"], r["$targetId"], q) for r in flowrels for fid, q in r["flow"].items()}

# ---------------- structure
models = {m["@id"] for m in M}
chk("S1", "structure", "exactly one boundary, isEnvironment true, spaceExtent and period set", len(bnd) == 1 and B.get("isEnvironment") is True and B.get("spaceExtent") and B.get("period"), f"{len(bnd)} boundary twin(s)")
chk("S2", "structure", "every twin references a model ID defined in model.json", all(t["$metadata"]["$model"] in models for t in TW), f"{len(TW)} twins")
chk("S3", "structure", "asset twins use Input/Process/Output roles and carry name, displayName, system as strings",
    all(t["$metadata"]["$model"] in (NS + "InputTwin;2", NS + "ProcessTwin;2", NS + "OutputTwin;2") and all(isinstance(t.get(k), str) for k in ("name", "displayName", "system")) for t in assets), f"{len(assets)} asset twins")
allowed_t = {"$dtId", "$metadata", "name", "displayName", "system", "stock"}; allowed_b = {"$dtId", "$metadata", "spaceExtent", "period", "isEnvironment", "stockIds", "flowIds", "boundarySystemDefinition"}
chk("S4", "structure", "no undeclared properties on twins or boundary", all(set(t) <= allowed_t for t in assets) and set(B) <= allowed_b, "")
relids = [r["$relationshipId"] for r in RL]
allids = ids + relids + list(stocks) + list(flows)
n_stock = sum(len(t.get("stock", {})) for t in assets); n_flow = sum(len(r["flow"]) for r in flowrels)
chk("S5", "structure", "twin, relationship, stock and flow IDs unique across graph", len(set(allids)) == len(allids) and n_stock == len(stocks) and n_flow == len(flows), f"{len(allids)} IDs")
chk("S6", "structure", "relationship names valid and endpoints exist with correct target type",
    all(r["$relationshipName"] in ("flowsTo", "spatiallyContains", "boundedBy") and r["$sourceId"] in ids and r["$targetId"] in ids
        and ((r["$targetId"] == B["$dtId"]) == (r["$relationshipName"] == "boundedBy")) for r in RL), f"{len(RL)} relationships")
sk = {"quantityName": str, "displayName": str, "opening": float, "closing": float, "unit": str}
fk = {"quantityName": str, "displayName": str, "value": float, "unit": str}
ok_s = all(set(s) == set(sk) and all(isinstance(s[k], v) for k, v in sk.items()) and math.isfinite(s["opening"]) and math.isfinite(s["closing"]) and s["opening"] >= 0 and s["closing"] >= 0 for _, s in stocks.values())
ok_f = all(set(q) == set(fk) and all(isinstance(q[k], v) for k, v in fk.items()) and math.isfinite(q["value"]) and q["value"] > 0 for *_, q in flows.values())
chk("S7", "structure", "stock and flow map entries match schema; values finite, non-negative (flows > 0)", ok_s and ok_f, f"{len(stocks)} stocks, {len(flows)} flows")
dn = [t["displayName"] for t in assets] + [s["displayName"] for _, s in stocks.values()] + [q["displayName"] for *_, q in flows.values()]
chk("S8", "structure", "displayName labels <= 30 characters", all(0 < len(x) <= 30 for x in dn), f"longest {max(len(x) for x in dn)}")
chk("S9", "structure", "site twin bound to boundary; containment is a one-level tree without cycles", len(site) == 1 and all(r["$sourceId"] == site[0] for r in RL if r["$relationshipName"] == "spatiallyContains") and site[0] not in inside, f"{len(inside)} on-site assets")
chk("S10", "structure", "site/container twin carries no stock; every asset twin has a flow or a stock", "stock" not in next(t for t in assets if t["$dtId"] == site[0])
    and all(t["$dtId"] == site[0] or t.get("stock") or any(t["$dtId"] in (f[0], f[1]) for f in flows.values()) for t in assets), "")
exp_s = {sid for sid, (tw, _) in stocks.items() if tw in inside}
exp_f = {fid for fid, (s, d, _) in flows.items() if s in inside or d in inside}
chk("S11", "structure", "boundary stockIds/flowIds list exactly the inside stocks and the flows with an end inside", set(B["stockIds"]) == exp_s and set(B["flowIds"]) == exp_f and all(v is True for v in list(B["stockIds"].values()) + list(B["flowIds"].values())), f"{len(exp_s)} stocks, {len(exp_f)} flows")
bsd = B["boundarySystemDefinition"]
chk("S12", "structure", "one boundarySystemDefinition entry for the requested system; units used consistently", list(bsd) == ["materials"] and all(s["unit"] == bsd["materials"]["stockUnit"] for _, s in stocks.values())
    and all(q["unit"] == bsd["materials"]["flowUnit"] for *_, q in flows.values()) and all(t["system"] == "materials" for t in assets) and all(r["system"] == "materials" for r in flowrels), json.dumps(bsd))
chk("S13", "structure", "Explorer envelope present (fileVersion 1.0.0, models, graph)", G["digitalTwinsFileInfo"]["fileVersion"] == "1.0.0" and G["digitalTwinsModels"] == M, "models embedded in graph.json")

# ---------------- physical balances (mass, t)
k = bsd["materials"]["flowToStockFactor"]
worst = 0.0; rows = []
for t in assets:
    i = t["$dtId"]
    if i not in inside: continue
    fin = sum(q["value"] for s, d, q in flows.values() if d == i); fout = sum(q["value"] for s, d, q in flows.values() if s == i)
    ds = sum(s["closing"] - s["opening"] for s in t.get("stock", {}).values())
    res = k * (fin - fout) - ds; worst = max(worst, abs(res)); rows.append(dict(twin=i, inflow=fin, outflow=fout, stockChange=ds, residual=res))
chk("P1", "physical", "mass balance closes on every on-site asset (inflow - outflow = stock change)", worst < TOL, f"worst residual {worst:.6f} t over {len(rows)} assets")
bin_ = sum(q["value"] for s, d, q in flows.values() if d in inside and s not in inside); bout = sum(q["value"] for s, d, q in flows.values() if s in inside and d not in inside)
dS = sum(s["closing"] - s["opening"] for tw, s in stocks.values() if tw in inside)
chk("P2", "physical", "boundary mass balance closes (imports - exports = change in on-site stock)", abs(k * (bin_ - bout) - dS) < TOL, f"in {bin_:.0f} t, out {bout:.0f} t, stock change {dS:.0f} t")
P = L["idPrefix"]
mrf_in = sum(q["value"] for s, d, q in flows.values() if d == P + "mrf"); mrf_res = sum(q["value"] for s, d, q in flows.values() if s == P + "mrf")
chk("P3", "physical", "off-site MRF residue does not exceed MRF input", mrf_res <= mrf_in, f"input {mrf_in:.0f} t, residue {mrf_res:.0f} t")

# ---------------- KPI recomputed from the graph + ledger fate tags
fate = {fid: L["quantities"][fid]["fate"] for fid in flows}
sinks_on = {i for i in inside if next(t for t in assets if t["$dtId"] == i)["$metadata"]["$model"] == NS + "OutputTwin;2"}
onsite = sum(q["value"] for fid, (s, d, q) in flows.items() if d in sinks_on)
off_rec = sum(q["value"] for fid, (s, d, q) in flows.items() if d not in inside and s in inside and fate[fid] in ("recycling", "reuse")) + mrf_in - mrf_res
landfill = sum(q["value"] for fid, (s, d, q) in flows.items() if d == P + "landfill"); haz = sum(q["value"] for fid, (s, d, q) in flows.items() if d == P + "haz")
generated = sum(s["opening"] for tw, s in stocks.values() if tw in inside) + bin_
diverted = onsite + off_rec; goal = L["goal"]["target_t"]
backfill = sum(q["value"] for fid, (s, d, q) in flows.items() if fate[fid] == "backfilling")
chk("K0", "performance", "waste accounting closes: generated = diverted + landfill + hazardous", abs(generated - diverted - landfill - haz) < TOL, f"{generated:.0f} = {diverted:.0f} + {landfill:.0f} + {haz:.0f} t")
chk("K1", "performance", "GOAL: >= 20,100 t construction waste diverted from landfill", diverted >= goal, f"diverted {diverted:.0f} t vs {goal:.0f} t (margin {diverted - goal:+.0f} t, {100 * (diverted / goal - 1):+.1f} %)")
chk("K2", "performance", "share of diverted mass in reuse/recycling-grade use (not backfilling) >= 2/3", 1 - backfill / diverted >= 2 / 3, f"{1 - backfill / diverted:.3f}")
chk("K3", "performance", "share of diverted mass kept on site >= 0.80", onsite / diverted >= 0.80, f"{onsite / diverted:.3f}")
itA = L["iterations"][0]
chk("K5", "performance", "iteration A (pre-revision design) against the goal - superseded, recorded for traceability", itA["goalMet"], f"diverted {itA['diverted_t']:.0f} t: goal not met, design revised to iteration B", status="superseded-fail" if not itA["goalMet"] else "pass")
sc = L["sensitivity"]["diverted_t_by_arisings_scale"]
chk("K6", "performance", "robustness: goal still met if actual arisings are 5 % below the assumed inventory", sc["0.95"] >= goal, f"at -5 % arisings diverted {sc['0.95']} t; break-even at {100 * (L['sensitivity']['breakevenArisingsScale'] - 1):.1f} % arisings")
cap = L["capacities"]
placed = {kk: sum(s["closing"] for sid, (tw, s) in stocks.items() if tw == P + kk) for kk in cap["sinkCapacity_t"]}
chk("E1", "performance", "placed recycled aggregate <= geometric capacity of each park sink", all(placed[kk] <= v + TOL for kk, v in cap["sinkCapacity_t"].items()), json.dumps(placed))
chk("E2", "performance", "crusher monthly capacity (rain-derated) >= peak monthly demolition feed", cap["crusherCapacity_t_per_month"] >= cap["peakDemolitionFeed_t_per_month"], f"{cap['crusherCapacity_t_per_month']} vs {cap['peakDemolitionFeed_t_per_month']} t/month")
chk("E3", "performance", "coarse (>20 mm) product needed <= assumed achievable crusher split", cap["coarseFractionNeeded"] <= cap["coarseFractionAchievable_assumed"], f"{cap['coarseFractionNeeded']} vs {cap['coarseFractionAchievable_assumed']} (assumed, no plant trial)")
endrow = L["schedule"][-1]
chk("E4", "performance", "schedule: product available when each sink is built; stockpiles empty at period end", R["schedule"]["placement_shortfall_t"] == 0 and endrow["feed_stock_t"] == 0 and endrow["product_stock_t"] == 0, f"shortfall {R['schedule']['placement_shortfall_t']} t")

# ---------------- spatial / SEE
chk("C1", "spatial", "peak stockpile footprint fits the 5,000 m2 crushing yard", cap["yardAreaNeededAtPeak_m2"] <= cap["yardArea_m2"], f"{cap['yardAreaNeededAtPeak_m2']} m2 needed at peak stock {cap['peakYardStock_t']} t")
chk("C2", "spatial", "assumed existing and proposed land-use areas each sum to the 26,000 m2 site", R["areas_m2"]["existing"] == R["site_m2"] == R["areas_m2"]["park"], json.dumps(R["areas_m2"]))
see = L["see"]
chk("C3", "SEE", "truck movements and haulage lower than landfill-plus-virgin-import baseline", see["design_truck_loads"] < see["baseline_truck_loads"] and see["design_tkm"] < see["baseline_tkm"], f"{see['design_truck_loads']} vs {see['baseline_truck_loads']} loads; {see['design_tkm']} vs {see['baseline_tkm']} t.km (assumed distances)")
chk("C4", "SEE", "indicative cost lower than baseline (illustrative unit rates)", see["cost_design_usd"] < see["cost_baseline_usd"], f"USD {see['cost_design_usd']} vs {see['cost_baseline_usd']}", status="indicative-pass" if see["cost_design_usd"] < see["cost_baseline_usd"] else "fail")
chk("C5", "SEE", "indicative transport and aggregate-production CO2e lower than baseline (assumed factors)", see["co2e_avoided_t"] > 0, f"{see['co2e_avoided_t']} t CO2e avoided", status="indicative-pass" if see["co2e_avoided_t"] > 0 else "fail")
for cid, grp, nm, why in [
 ("U1", "performance", "pre-demolition audit confirming the assumed 21,438 t arisings inventory", "no survey data; inventory is geometry x density from assumed dimensions"),
 ("U2", "SEE", "leachate quality (pH, TPH, PAH, metals) of recycled aggregate against reuse criteria", "needs lab testing of each stockpile lot; 15 m quay buffer and wetland exclusion are precautionary only"),
 ("U3", "performance", "grading and compaction compliance of products (sub-base, capillary break, fill)", "needs plant trial and geotechnical testing"),
 ("U4", "SEE", "off-site facility acceptance, capacity, haul distances and MRF recovery rates", "no facilities identified; rates and distances assumed"),
 ("U5", "SEE", "dust, noise and stockpile runoff during wet-season and storm events", "no dispersion, noise or runoff modelling done"),
 ("U6", "structure", "official DTDL parser validation and Azure Digital Twins Explorer import", "not run; local structural checks only")]:
    chk(cid, grp, nm, None, why, status="untested")

# ---------------- ledger / calc agreement
Bc = R["iteration_B"]
calc = {(f["src"], f["dst"], f["material"]): f["t"] for f in Bc["flows"]}
g = {(s[len(P):], d[len(P):], L["quantities"][fid]["material"]): q["value"] for fid, (s, d, q) in flows.items()}
chk("L1", "agreement", "every flow in the calculation is in the graph with the same value, and vice versa", calc == g, f"{len(calc)} calc flows, {len(g)} graph flows")
chk("L2", "agreement", "every graph stock and flow has a ledger record, and no ledger record lacks a graph entry", set(L["quantities"]) == set(stocks) | set(flows), f"{len(L['quantities'])} ledger records")
chk("L3", "agreement", "KPI values recomputed from graph equal ledger and calculation values", abs(diverted - L["kpis"][0]["value"]) < TOL and abs(diverted - Bc["diverted"]) < TOL and abs(landfill - L["totals_t"]["landfill"]) < TOL and abs(haz - L["totals_t"]["haz"]) < TOL, f"diverted {diverted:.0f} t")
inv_ok = all(abs(stocks[f"{P}stk-{tw}-{m}"][1]["opening"] - v) < TOL for tw, d in Bc["inventory"].items() for m, v in d.items())
chk("L4", "agreement", "opening stocks equal the calculated inventory", inv_ok, "")

rep = dict(summary={s: sum(1 for c in checks if c["status"] == s) for s in sorted({c["status"] for c in checks})},
           recomputed=dict(generated_t=generated, diverted_t=diverted, onsite_t=onsite, offsite_recycled_t=off_rec, landfill_t=landfill, hazardous_t=haz, backfill_t=backfill),
           assetBalances=rows, checks=checks)
json.dump(rep, open(os.path.join(ROOT, "check_report.json"), "w"), indent=1)
for c in checks: print(f"{c['status']:16s} {c['id']:4s} {c['name']} :: {c['detail']}")
print(rep["summary"])
sys.exit(1 if any(c["status"] == "fail" for c in checks) else 0)
