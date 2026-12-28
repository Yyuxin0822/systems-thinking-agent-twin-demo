#!/usr/bin/env python3
"""Local checks on graph.json / ledger.json / results.json. Writes checks_report.json.
These are local structural and numerical checks only: no official DTDL parser was run and nothing was imported into Azure Digital Twins.
Run:  python3 check_export.py
"""
import json, math, sys
G = json.load(open("graph.json")); L = json.load(open("ledger.json")); R = json.load(open("results.json"))
M = json.load(open("model.json")); S = R["selected"]
tw = G["digitalTwinsGraph"]["digitalTwins"]; rl = G["digitalTwinsGraph"]["relationships"]
checks = []
def chk(cid, group, ok, detail):
    checks.append({"id": cid, "group": group, "status": "pass" if ok else "FAIL", "detail": detail})
TOL = 1e-4   # MWh

# ---------- structure
model_ids = {m["@id"] for m in M}
ids = [t["$dtId"] for t in tw]
chk("S01", "structure", G["digitalTwinsFileInfo"]["fileVersion"] == "1.0.0" and G["digitalTwinsModels"] == M, "Explorer envelope with bundled model definitions included unchanged")
chk("S02", "structure", len(ids) == len(set(ids)), "%d unique twin IDs" % len(ids))
chk("S03", "structure", all(t["$metadata"]["$model"] in model_ids for t in tw), "every twin references an exact bundled model ID")
bnd = [t for t in tw if t["$metadata"]["$model"].endswith("SpatiotemporalBoundary;2")]
assets = [t for t in tw if t not in bnd]
chk("S04", "structure", len(bnd) == 1 and bnd[0]["isEnvironment"] is True and isinstance(bnd[0]["spaceExtent"], str) and isinstance(bnd[0]["period"], str), "one boundary with spaceExtent, period, isEnvironment")
B = bnd[0]
twin_props = {"$dtId", "$metadata", "name", "displayName", "system", "stock"}
chk("S05", "structure", all(set(t) <= twin_props and all(isinstance(t[k], str) for k in ("name", "displayName", "system")) for t in assets), "twins carry only declared properties with string types")
chk("S06", "structure", all(len(t["displayName"]) <= 30 for t in assets), "twin displayName <= 30 characters")
stock_fields = {"quantityName": str, "displayName": str, "opening": float, "closing": float, "unit": str}
flow_fields = {"quantityName": str, "displayName": str, "value": float, "unit": str}
def rec_ok(rec, fields):
    return set(rec) == set(fields) and all(isinstance(rec[k], v) and (v is str or math.isfinite(rec[k])) for k, v in fields.items()) and len(rec["displayName"]) <= 30
stocks = {k: (t["$dtId"], v) for t in assets for k, v in t.get("stock", {}).items()}
chk("S07", "structure", all(rec_ok(v, stock_fields) for _, v in stocks.values()), "%d stock entries with full structure and finite numbers" % len(stocks))
rids = [r["$relationshipId"] for r in rl]
chk("S08", "structure", len(rids) == len(set(rids)), "%d unique relationship IDs" % len(rids))
names = {"flowsTo", "spatiallyContains", "boundedBy", "boundaryExchange"}
chk("S09", "structure", all(r["$relationshipName"] in names and r["$sourceId"] in ids and r["$targetId"] in ids for r in rl), "relationship names declared and endpoints exist")
fl = [r for r in rl if r["$relationshipName"] == "flowsTo"]
flows = {}
dup = False
for r in fl:
    for k, v in r["flow"].items():
        dup |= k in flows; flows[k] = (r["$sourceId"], r["$targetId"], v)
chk("S10", "structure", not dup and not (set(flows) & set(stocks)) and all(rec_ok(v, flow_fields) for *_, v in flows.values())
    and all(set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "name", "system", "flow"} for r in fl),
    "%d flow entries: unique IDs across graph, full structure, finite numbers" % len(flows))
chk("S11", "structure", all(v["value"] >= 0 for *_, v in flows.values()), "flow values nonnegative")
ex = [r for r in rl if r["$relationshipName"] == "boundaryExchange"]
chk("S12", "structure", all(r["$sourceId"] == B["$dtId"] and r["direction"] in ("inflow", "outflow") and isinstance(r["value"], float) and math.isfinite(r["value"]) and r["value"] >= 0
    and set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "direction", "system", "quantityName", "displayName", "value", "unit"} and len(r["displayName"]) <= 30 for r in ex),
    "%d boundary exchanges run from the boundary, nonnegative, declared properties only" % len(ex))
cont = [(r["$sourceId"], r["$targetId"]) for r in rl if r["$relationshipName"] == "spatiallyContains"]
parent = {}
multi = False
for a, b in cont:
    multi |= b in parent; parent[b] = a
def cyc(n):
    seen = set()
    while n in parent:
        if n in seen: return True
        seen.add(n); n = parent[n]
    return False
chk("S13", "structure", not multi and not any(cyc(n) for n in parent), "containment is a tree (no cycles, one parent each)")
bb = [r for r in rl if r["$relationshipName"] == "boundedBy"]
site = bb[0]["$sourceId"] if bb else None
chk("S14", "structure", len(bb) == 1 and bb[0]["$targetId"] == B["$dtId"], "site twin boundedBy the boundary")
def root(n):
    while n in parent: n = parent[n]
    return n
onsite = {t["$dtId"] for t in assets if root(t["$dtId"]) == site}
containers = {a for a, _ in cont}
touch = {r["$sourceId"] for r in fl} | {r["$targetId"] for r in fl} | {r["$targetId"] for r in ex} | {a for a, _ in stocks.values()}
chk("S15", "structure", not (containers & touch), "no stock, flow or exchange attached to a container twin (site, building)")
chk("S16", "structure", all(r["$targetId"] in onsite for r in ex), "boundary exchanges end at on-site assets")
exp_stock = {k for k, (a, _) in stocks.items() if a in onsite}
exp_flow = {k for k, (s, t, _) in flows.items() if s in onsite or t in onsite}
chk("S17", "structure", set(B["stockIds"]) == exp_stock and set(B["flowIds"]) == exp_flow and all(v is True for v in list(B["stockIds"].values()) + list(B["flowIds"].values())),
    "boundary stockIds/flowIds list exactly the in-boundary stocks (%d) and flows (%d)" % (len(exp_stock), len(exp_flow)))
bsd = B["boundarySystemDefinition"]
systems = {t["system"] for t in assets} | {r["system"] for r in fl + ex}
chk("S18", "structure", set(bsd) == {"energy"} == systems and set(bsd["energy"]) == {"flowUnit", "stockUnit", "flowToStockFactor"}, "one boundarySystemDefinition entry for the one requested system; all twins and flows use it")
fu, su = bsd["energy"]["flowUnit"], bsd["energy"]["stockUnit"]
chk("S19", "structure", all(v["unit"] == fu for *_, v in flows.values()) and all(r["unit"] == fu for r in ex) and all(v["unit"] == su for _, v in stocks.values()), "one flow unit (%s) and one stock unit (%s) throughout" % (fu, su))
leaf = [t["$dtId"] for t in assets if t["$dtId"] not in containers]
chk("S20", "structure", all(t in touch for t in leaf), "every non-container twin has at least one populated flow, exchange or stock")

# ---------- ledger agreement
lf = {f["flowId"]: f for f in L["flows"]}; ls = {s["stockId"]: s for s in L["stocks"]}; lx = {x["exchangeId"]: x for x in L["boundaryExchanges"]}
chk("L01", "ledger", set(lf) == set(flows) and all(abs(lf[k]["value"] - flows[k][2]["value"]) < 1e-9 and lf[k]["source"] == flows[k][0] and lf[k]["target"] == flows[k][1] for k in flows), "ledger flows match graph flows (IDs, endpoints, values)")
chk("L02", "ledger", set(ls) == set(stocks) and all(abs(ls[k]["opening"] - stocks[k][1]["opening"]) < 1e-9 and abs(ls[k]["closing"] - stocks[k][1]["closing"]) < 1e-9 for k in stocks), "ledger stocks match graph stocks")
chk("L03", "ledger", set(lx) == {r["$relationshipId"] for r in ex} and all(abs(lx[r["$relationshipId"]]["value"] - r["value"]) < 1e-9 for r in ex), "ledger exchanges match graph exchanges")

# ---------- balances from the graph alone
fac = bsd["energy"]["flowToStockFactor"]
worst = 0.0; rows = []
for a in leaf:
    fin = sum(v["value"] for s, t, v in flows.values() if t == a) + sum(r["value"] for r in ex if r["$targetId"] == a and r["direction"] == "inflow")
    fout = sum(v["value"] for s, t, v in flows.values() if s == a) + sum(r["value"] for r in ex if r["$targetId"] == a and r["direction"] == "outflow")
    dS = sum(v["closing"] - v["opening"] for (o, v) in stocks.values() if o == a)
    if a not in onsite:
        rows.append({"asset": a, "in": fin, "out": fout, "note": "off-site, not balanced"}); continue
    res = (fin - fout) * fac - dS; worst = max(worst, abs(res))
    rows.append({"asset": a, "in": round(fin, 4), "out": round(fout, 4), "stock_change": round(dS, 4), "residual": round(res, 7)})
chk("B01", "balance", worst < TOL, "each on-site asset: inflows - outflows = stock change; worst residual %.2e MWh" % worst)
bin_ = sum(v["value"] for s, t, v in flows.values() if s not in onsite and t in onsite) + sum(r["value"] for r in ex if r["direction"] == "inflow")
bout = sum(v["value"] for s, t, v in flows.values() if s in onsite and t not in onsite) + sum(r["value"] for r in ex if r["direction"] == "outflow")
bdS = sum(v["closing"] - v["opening"] for k, (o, v) in stocks.items() if o in onsite)
chk("B02", "balance", abs((bin_ - bout) * fac - bdS) < TOL, "boundary: in %.3f - out %.3f = stock change %.3f MWh (residual %.2e)" % (bin_, bout, bdS, (bin_ - bout) * fac - bdS))
P = L["idPrefix"]; fv = lambda k: flows[P + k][2]["value"]
el_in = fv("f-canopy-dc") + fv("f-facade-dc") + fv("f-grid-import") + fv("f-batt-discharge")
conv = next(r["value"] for r in ex if r["$relationshipId"] == P + "x-switchboard-loss")
el_out = sum(fv(k) for k in ("f-grid-export", "f-batt-charge", "f-el-lighting", "f-el-equipment", "f-el-elevators", "f-el-ahu", "f-el-gshp")) + conv
chk("B03", "balance", abs(el_in - el_out) < TOL, "electricity-only balance at switchboard: in %.3f = out %.3f MWh" % (el_in, el_out))

# ---------- goal and KPIs recomputed from the graph
gen_ac = fv("f-canopy-dc") + fv("f-facade-dc") - conv
batt_loss = next(r["value"] for r in ex if r["$relationshipId"] == P + "x-battery-loss")
use = sum(fv(k) for k in ("f-el-lighting", "f-el-equipment", "f-el-elevators", "f-el-ahu", "f-el-gshp")) + batt_loss
ratio = gen_ac / use
chk("K01", "goal", ratio >= 1.05, "GOAL on-site generation / annual use = %.1f / %.1f MWh = %.1f %% (target >= 105 %%)" % (gen_ac, use, ratio * 100))
chk("K02", "consistency", abs(ratio - S["ratio"]) < 1e-6 and abs(ratio - L["kpis"]["K1_goal_generation_over_use"]["value"]) < 1e-5, "graph-derived ratio equals results.json and ledger.json")
net = fv("f-grid-export") - fv("f-grid-import")
chk("K03", "consistency", abs(net - (gen_ac - use)) < TOL, "net grid export %.1f MWh = generation - use (battery state of charge cyclic)" % net)
sn = R["sensitivity"]
chk("K04", "robustness", sn["year25_ratio"] >= 1.05, "year-25 modules (x%.3f): %.1f %%" % (sn["year25_degradation_factor"], sn["year25_ratio"] * 100))
chk("K05", "robustness", sn["combined_adverse_year25_ratio"] >= 1.05, "use +15 %%, solar -5 %%, year-25 modules: %.1f %%" % (sn["combined_adverse_year25_ratio"] * 100))
for k, v in R["options"].items():
    checks.append({"id": "OPT-" + k, "group": "design option", "status": "pass" if v["ratio"] >= 1.05 else "FAIL", "detail": "%s: %.1f kWp, %.1f / %.1f MWh = %.1f %% (rejected options are reported for the record)" % (k, v["kwp"], v["gen_ac_mwh"], v["use_mwh"], v["ratio"] * 100)})

# ---------- physical / performance plausibility
pv, th, I = S["pv"], S["thermal"], R["inputs"]
chk("P01", "physical", fv("f-canopy-dc") / next(r["value"] for r in ex if r["$relationshipId"] == P + "x-solar-canopy") < I["PV"]["eff_stc"], "canopy DC output / incident sunlight = %.3f < STC module efficiency %.3f" % (pv["canopy_dc_mwh"] / pv["canopy_solar_in_mwh"], I["PV"]["eff_stc"]))
chk("P02", "performance", 900 <= pv["canopy_yield_kwh_kwp"] <= 1150 and 0.75 <= pv["canopy_pr"] <= 0.88, "canopy yield %.0f kWh/kWp, performance ratio %.2f, inside the expected band for a cool 47.6 N marine site (900-1,150; 0.75-0.88)" % (pv["canopy_yield_kwh_kwp"], pv["canopy_pr"]))
chk("P03", "performance", abs(pv["ghi_kwh_m2"] - sum(g * d for g, d in zip(I["CLIMATE"]["ghi_kwh_m2_day"], [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]))) < 0.5, "hourly irradiance sums back to the monthly input (%.0f kWh/m2/yr)" % pv["ghi_kwh_m2"])
ql_h = sum(m["loss_at_heat_set"] for m in th["monthly"]); ql_c = sum(m["loss_at_cool_set"] for m in th["monthly"])
env = next(r["value"] for r in ex if r["$relationshipId"] == P + "x-envelope-loss")
chk("P04", "physical", ql_h <= env <= ql_c, "envelope heat loss %.0f MWh lies between the loss at the heating set-point (%.0f) and at the cooling set-point with open windows (%.0f)" % (env, ql_h, ql_c))
bo = R["borefield"]
chk("P05", "performance", bo["peak_w_per_m"] <= 45 and bo["annual_extraction_kwh_per_m"] <= 60, "borefield peak extraction %.1f W/m (limit 45) and %.1f kWh/m/yr (limit 60)" % (bo["peak_w_per_m"], bo["annual_extraction_kwh_per_m"]))
chk("P06", "performance", th["peak_heat_kw"] <= 70, "design heat load %.1f kW <= 70 kW heat pump capacity" % th["peak_heat_kw"])
d = S["dispatch"]
chk("P07", "performance", S["peak_pv_ac_kw"] <= 190, "peak PV AC %.0f kW <= 190 kW inverter rating (clipping not modelled)" % S["peak_pv_ac_kw"])
chk("P08", "performance", d["peak_export_kw"] <= 250 * 0.9 and d["peak_import_kw"] <= 250 * 0.9, "peak export %.0f kW and peak import %.0f kW within the assumed 250 kVA service at 0.9 pf (service size is an assumption)" % (d["peak_export_kw"], d["peak_import_kw"]))
# ---------- spatial
site_a = I["SITE"]["site_area_m2"]
chk("X01", "spatial", pv["canopy_plan_m2"] <= site_a, "PV canopy plan %.0f m2 <= site %.0f m2 (needs zero setback at canopy level: assumption)" % (pv["canopy_plan_m2"], site_a))
spandrel = I["SITE"]["plate_w_m"] * 1.2 * 4
chk("X02", "spatial", pv["facade_module_m2"] <= spandrel, "facade PV %.0f m2 <= %.1f m2 south spandrel area on floors 3-6 (32 m x 1.2 m x 4)" % (pv["facade_module_m2"], spandrel))
npos = (int((I["SITE"]["plate_w_m"] - 3) // 6) + 1) * (int((I["SITE"]["plate_d_m"] - 3) // 6) + 1)
chk("X03", "spatial", I["PLANT"]["boreholes"] <= npos, "%d boreholes <= %d positions at 6 m spacing inside the 32 m x 25 m footprint" % (I["PLANT"]["boreholes"], npos))
chk("X04", "spatial", abs(I["SITE"]["plate_m2"] * I["SITE"]["storeys"] - I["SITE"]["gfa_m2"]) < 1e-6 and I["SITE"]["plate_m2"] <= site_a, "6 x 800 m2 = 4,800 m2 GFA; plate 800 m2 <= site 940 m2")

untested = [
 "No official DTDL parser validation and no import into Azure Digital Twins was performed.",
 "No hourly dynamic building simulation or measured weather file; thermal loads use a monthly quasi-steady method.",
 "Zoning (height, canopy to the property line), structural design of the canopy, glare and overshadowing of and by neighbours.",
 "Utility interconnection limit for about 183 kW of export.",
 "Multi-year borefield temperature drift (net extraction about 8 MWh/yr).",
 "Costs, embodied carbon and operational carbon (no utility-specific data); occupant comfort and tenant plug-load compliance.",
]
rep = {"summary": {"total": len(checks), "passed": sum(c["status"] == "pass" for c in checks), "failed": [c["id"] for c in checks if c["status"] != "pass"]},
       "goal": {"ratio": ratio, "generation_ac_mwh": gen_ac, "use_mwh": use, "met": ratio >= 1.05},
       "checks": checks, "asset_balances": rows, "untested": untested}
json.dump(rep, open("checks_report.json", "w"), indent=1)
for c in checks: print("%-5s %-28s %-4s %s" % (c["status"], c["id"], "", c["detail"]))
print(rep["summary"])
