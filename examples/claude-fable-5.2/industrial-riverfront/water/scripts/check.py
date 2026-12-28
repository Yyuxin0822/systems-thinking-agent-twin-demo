#!/usr/bin/env python3
"""Checks the exported design. Reads graph.json, ledger.json, model.json and
results/calc_results.json; does not import design.py.

Run after design.py:  python3 scripts/check.py   (writes results/check_report.json)
Exit code 1 if any check fails. These are local checks only: no DTDL parser was
run and nothing was imported into Azure Digital Twins.
"""
import json
import math
import os
import sys
from collections import defaultdict

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load = lambda n: json.load(open(os.path.join(OUT, n)))
graph, ledger, models, res = load("graph.json"), load("ledger.json"), load("model.json"), load("results/calc_results.json")
twins = graph["digitalTwinsGraph"]["digitalTwins"]
rels = graph["digitalTwinsGraph"]["relationships"]
checks = []


def check(group, name, ok, detail):
    checks.append({"group": group, "check": name, "status": "pass" if ok else "FAIL", "detail": detail})


# ------------------------------------------------------------ structure ----
ids = [t["$dtId"] for t in twins]
model_ids = {m["@id"] for m in models}
check("structure", "envelope and bundled models", graph["digitalTwinsFileInfo"] == {"fileVersion": "1.0.0"}
      and graph["digitalTwinsModels"] == models, "fileVersion 1.0.0; models identical to model.json")
check("structure", "unique twin ids with design prefix", len(ids) == len(set(ids)) and all(i.startswith(ledger["idPrefix"]) for i in ids), "%d twins" % len(ids))
check("structure", "exact model references", all(t["$metadata"]["$model"] in model_ids for t in twins), "all $model ids exist in model.json")
bnds = [t for t in twins if t["$metadata"]["$model"].endswith("SpatiotemporalBoundary;2")]
check("structure", "one boundary", len(bnds) == 1, "%d boundary twin(s)" % len(bnds))
B = bnds[0]
assets = [t for t in twins if t is not B]
TWIN_PROPS = {"$dtId", "$metadata", "name", "displayName", "system", "stock"}
ok = all(set(t) <= TWIN_PROPS and all(isinstance(t[k], str) for k in ("name", "displayName", "system")) for t in assets)
check("structure", "twin properties declared and typed", ok, "name/displayName/system strings; no undeclared properties")
dn = [t["displayName"] for t in assets]
stock_ids, bad = [], []
for t in assets:
    for sid, s in t.get("stock", {}).items():
        stock_ids.append(sid)
        dn.append(s["displayName"])
        if set(s) != {"quantityName", "displayName", "opening", "closing", "unit"} or not all(
                isinstance(s[k], float) and math.isfinite(s[k]) and s[k] >= 0 for k in ("opening", "closing")):
            bad.append(sid)
check("structure", "stock map entries", not bad and len(stock_ids) == len(set(stock_ids)), "%d stocks, unique ids, finite doubles" % len(stock_ids))
rid = [r["$relationshipId"] for r in rels]
check("structure", "unique relationship ids", len(rid) == len(set(rid)), "%d relationships" % len(rid))
flow_ids, bad, flow_rel = [], [], {}
ALLOWED = {"flowsTo": {"name", "system", "flow"}, "spatiallyContains": set(), "boundedBy": set(),
           "boundaryExchange": {"direction", "system", "quantityName", "displayName", "value", "unit"}}
BASE = {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"}
for r in rels:
    n = r["$relationshipName"]
    if n not in ALLOWED or set(r) - BASE != ALLOWED[n] or r["$sourceId"] not in ids or r["$targetId"] not in ids:
        bad.append(r["$relationshipId"])
        continue
    if n == "flowsTo":
        if B["$dtId"] in (r["$sourceId"], r["$targetId"]):
            bad.append(r["$relationshipId"])
        for fid, f in r["flow"].items():
            flow_ids.append(fid)
            flow_rel[fid] = r
            dn.append(f["displayName"])
            if set(f) != {"quantityName", "displayName", "value", "unit"} or not (isinstance(f["value"], float) and math.isfinite(f["value"]) and f["value"] > 0):
                bad.append(fid)
    elif n == "boundaryExchange":
        dn.append(r["displayName"])
        if r["$sourceId"] != B["$dtId"] or r["direction"] not in ("inflow", "outflow") or not (isinstance(r["value"], float) and math.isfinite(r["value"]) and r["value"] >= 0):
            bad.append(r["$relationshipId"])
    elif n == "boundedBy" and r["$targetId"] != B["$dtId"]:
        bad.append(r["$relationshipId"])
check("structure", "relationship names, endpoints, properties, finite values", not bad, "bad: %s" % bad if bad else "all valid")
check("structure", "unique flow ids", len(flow_ids) == len(set(flow_ids)) and not set(flow_ids) & set(stock_ids), "%d flows" % len(flow_ids))
check("structure", "display names <= 30 characters", all(0 < len(d) <= 30 for d in dn), "longest %d" % max(len(d) for d in dn))
cont = defaultdict(list)
for r in rels:
    if r["$relationshipName"] == "spatiallyContains":
        cont[r["$sourceId"]].append(r["$targetId"])
onsite = set()
def walk(n, seen):
    for c in cont[n]:
        if c in seen:
            return False
        onsite.add(c)
        if not walk(c, seen | {c}):
            return False
    return True
site = [r["$sourceId"] for r in rels if r["$relationshipName"] == "boundedBy"]
check("structure", "site twin bounded by boundary; containment acyclic", len(site) == 1 and walk(site[0], {site[0]}), "%d on-site assets under %s" % (len(onsite), site))
site_t = [t for t in twins if t["$dtId"] == site[0]][0]
check("structure", "no stocks or flows on the site container", "stock" not in site_t and not any(site[0] in (r["$sourceId"], r["$targetId"]) for r in rels if r["$relationshipName"] in ("flowsTo", "boundaryExchange")), "container carries containment only")
inside_stock = {sid for t in assets if t["$dtId"] in onsite for sid in t.get("stock", {})}
inside_flow = {fid for fid, r in flow_rel.items() if r["$sourceId"] in onsite or r["$targetId"] in onsite}
check("structure", "boundary stockIds / flowIds", set(B["stockIds"]) == inside_stock and set(B["flowIds"]) == inside_flow and all(v is True for v in list(B["stockIds"].values()) + list(B["flowIds"].values())),
      "%d stocks inside, %d flows touching the boundary" % (len(inside_stock), len(inside_flow)))
bsd = B["boundarySystemDefinition"]
check("structure", "one boundarySystemDefinition entry per requested system", set(bsd) == {ledger["requestedSystem"]} and bsd["water"] == {"flowUnit": "m3/year", "stockUnit": "m3", "flowToStockFactor": 1.0}, str(bsd))
check("structure", "exchanges target on-site assets", all(r["$targetId"] in onsite for r in rels if r["$relationshipName"] == "boundaryExchange"), "all boundaryExchange targets are on site")

# -------------------------------------------------- units and ledger -------
sys_units = {"water": bsd["water"]}
sys_units.update(ledger["systemUnits"])
bad = []
for fid, r in flow_rel.items():
    if r["flow"][fid]["unit"] != sys_units[r["system"]]["flowUnit"]:
        bad.append(fid)
for r in rels:
    if r["$relationshipName"] == "boundaryExchange" and r["unit"] != sys_units[r["system"]]["flowUnit"]:
        bad.append(r["$relationshipId"])
stock_sys = {}
for t in assets:
    for sid, s in t.get("stock", {}).items():
        stock_sys[sid] = ledger["stocks"][sid]["system"] if sid in ledger["stocks"] else None
        if stock_sys[sid] is None or s["unit"] != sys_units[stock_sys[sid]]["stockUnit"]:
            bad.append(sid)
check("units", "one flow unit and one stock unit per system", not bad, "%d systems; mismatches: %s" % (len(sys_units), bad))
bad = []
for fid, r in flow_rel.items():
    L = ledger["flows"].get(fid)
    if not L or L["value"] != r["flow"][fid]["value"] or L["from"] != r["$sourceId"] or L["to"] != r["$targetId"] or L["system"] != r["system"]:
        bad.append(fid)
for r in rels:
    if r["$relationshipName"] == "boundaryExchange":
        L = ledger["exchanges"].get(r["$relationshipId"])
        if not L or L["value"] != r["value"] or L["direction"] != r["direction"] or L["asset"] != r["$targetId"]:
            bad.append(r["$relationshipId"])
for t in assets:
    for sid, s in t.get("stock", {}).items():
        L = ledger["stocks"].get(sid)
        if not L or L["opening"] != s["opening"] or L["closing"] != s["closing"] or L["asset"] != t["$dtId"]:
            bad.append(sid)
n_led = len(ledger["flows"]) + len(ledger["exchanges"]) + len(ledger["stocks"])
n_gr = len(flow_ids) + sum(r["$relationshipName"] == "boundaryExchange" for r in rels) + len(stock_ids)
check("ledger", "ledger agrees with graph (ids, endpoints, values)", not bad and n_led == n_gr, "%d ledger records vs %d graph records" % (n_led, n_gr))
bad = [s for s, L in ledger["stocks"].items() if L["capacity"] is not None and max(L["opening"], L["closing"]) > L["capacity"] * (1 + 1e-9)]
check("ledger", "stocks within recorded capacities", not bad, "stocks with a capacity: %d; exceeded: %s" % (sum(L["capacity"] is not None for L in ledger["stocks"].values()), bad))

# ------------------------------------------------------------ balances -----
bal = defaultdict(lambda: {"in": 0.0, "out": 0.0, "dstock": 0.0})
for fid, r in flow_rel.items():
    v = r["flow"][fid]["value"]
    bal[(r["$sourceId"], r["system"])]["out"] += v
    bal[(r["$targetId"], r["system"])]["in"] += v
for r in rels:
    if r["$relationshipName"] == "boundaryExchange":
        bal[(r["$targetId"], r["system"])]["in" if r["direction"] == "inflow" else "out"] += r["value"]
for t in assets:
    for sid, s in t.get("stock", {}).items():
        bal[(t["$dtId"], stock_sys[sid])]["dstock"] += (s["closing"] - s["opening"]) / sys_units[stock_sys[sid]]["flowToStockFactor"]
worst_res, n = 0.0, 0
rows = []
for (tid, system), b in sorted(bal.items()):
    if tid not in onsite:
        continue
    resid = b["in"] - b["out"] - b["dstock"]
    rel = abs(resid) / max(b["in"], b["out"], 1e-12)
    rows.append({"twin": tid, "system": system, "in": b["in"], "out": b["out"], "stockChange": b["dstock"], "residual": resid})
    worst_res = max(worst_res, rel)
    n += 1
check("balance", "every on-site asset balances in every system (in - out - stock change = 0)", worst_res < 1e-9, "%d asset-system balances, worst relative residual %.2e" % (n, worst_res))
bnd = defaultdict(lambda: {"in": 0.0, "out": 0.0, "dstock": 0.0})
for fid, r in flow_rel.items():
    s_in, t_in = r["$sourceId"] in onsite, r["$targetId"] in onsite
    if s_in != t_in:
        bnd[r["system"]]["in" if t_in else "out"] += r["flow"][fid]["value"]
for r in rels:
    if r["$relationshipName"] == "boundaryExchange":
        bnd[r["system"]]["in" if r["direction"] == "inflow" else "out"] += r["value"]
for (tid, system), b in bal.items():
    if tid in onsite:
        bnd[system]["dstock"] += b["dstock"]
worst_b = max(abs(b["in"] - b["out"] - b["dstock"]) / max(b["in"], b["out"]) for b in bnd.values())
check("balance", "boundary balances in every system", worst_b < 1e-9, "; ".join("%s in %.6g out %.6g dStock %.6g" % (k, b["in"], b["out"], b["dstock"]) for k, b in sorted(bnd.items())))
wb = bnd["water"]
fget = lambda fid: flow_rel[fid]["flow"][fid]["value"]
check("balance", "river abstraction equals 2,400 m3/day x 365", abs(fget("f_river_up_pump_water") - 2400 * 365) < 1e-6, "%.0f m3/year" % fget("f_river_up_pump_water"))

# --------------------------------------------------------- performance -----
lim = res["grade_II_limits"]
W = res["worst_month_effluent"]
UNITS_ = {"fc": "CFU/L"}
for x in ["codcr", "bod5", "nh3n", "tp", "fc", "codmn"]:
    check("goal", "Grade II %s in the worst month" % x, W[x] <= lim[x], "%.3f vs limit %g %s (margin %.0f %%)" % (W[x], lim[x], UNITS_.get(x, "mg/L"), 100 * (1 - W[x] / lim[x])))
check("goal", "Grade II dissolved oxygen in the worst month", W["do"] >= lim["do"], "%.2f vs minimum %g mg/L" % (W["do"], lim["do"]))
# exported flows reproduce the calculated outlet quality
key = {"codcr": 1e3, "bod5": 1e3, "nh3n": 1e3, "tp": 1e3, "tn": 1e3, "tss": 1e3, "fc": 1e6}
wout = fget("f_filter_cascade_water") + fget("f_filter_irrig_water")
check("balance", "outfall cascade passes the filter-house stream unchanged to the river", all(fget("f_cascade_river_dn_" + x) == fget("f_filter_cascade_" + x) for x in list(key) + ["water"]), "8 quantities")
fprod = lambda x: fget("f_filter_cascade_" + x) + fget("f_filter_irrig_" + x)
dev = max(abs(fprod(x) * key[x] / wout - res["annual_flow_weighted_effluent"][x]) / res["annual_flow_weighted_effluent"][x] for x in key)
check("goal", "outlet concentrations recomputed from exported flows match the calculation", dev < 1e-9, "max relative deviation %.1e; e.g. NH3-N %.3f mg/L, TP %.3f mg/L flow-weighted" % (dev, fprod("nh3n") * 1e3 / wout, fprod("tp") * 1e3 / wout))
kp = ledger["kpis"]["worstMonthEffluent"]
check("goal", "ledger KPIs match the calculation", all(abs(kp[x]["value"] - W[x]) < 1e-12 for x in kp), "%d KPIs" % len(kp))
tn = res["tn_informational"]
check("informational", "total nitrogen vs Grade II lake/reservoir limit (not a river grading item)", tn["meets_lake_limit"], "%.2f vs %.1f mg/L" % (tn["worst_month_mg_per_L"], tn["lake_grade_II_limit"]))

# ----------------------------------------------- engineering and spatial ---
h = res["hydraulics"]
check("engineering", "total hydraulic residence time >= 10 days", h["hrt_total_days"] >= 10, "%.1f days" % h["hrt_total_days"])
check("engineering", "hydraulic loading within assumed design ranges", h["hlr_m_per_day"]["aerated"] <= 0.20 and h["hlr_m_per_day"]["brick"] <= 0.20 + 1e-9 and h["hlr_m_per_day"]["fws"] <= 0.10,
      "aerated %.3f (<=0.20), brick %.3f (<=0.20), surface %.3f (<=0.10) m/day" % (h["hlr_m_per_day"]["aerated"], h["hlr_m_per_day"]["brick"], h["hlr_m_per_day"]["fws"]))
check("engineering", "brick-bed Darcy capacity >= 1.15 x design flow", h["brick_darcy_capacity_m3_per_day"] >= 1.15 * 2400, "%.0f vs %.0f m3/day" % (h["brick_darcy_capacity_m3_per_day"], 1.15 * 2400))
a = res["aeration"]
check("engineering", "blower oxygen supply >= 3 x peak demand", a["o2_supply_kg_per_day"] >= 3 * a["o2_demand_peak_kg_per_day"] * (1 - 1e-9), "%.1f vs %.1f kg O2/day demand" % (a["o2_supply_kg_per_day"], a["o2_demand_peak_kg_per_day"]))
pm = res["phosphorus_media"]
check("engineering", "brick media phosphorus sorption life >= 15 years", pm["life_years"] >= 15, "%.1f years (%.0f kg capacity, %.0f kg/year)" % (pm["life_years"], pm["capacity_kg"], pm["retention_kg_per_year"]))
check("engineering", "aerated-bed solids accumulation <= 2 kg/m2/year (clogging)", res["clogging"]["aerated_bed_solids_kg_per_m2_year"] <= 2.0, "%.2f kg/m2/year" % res["clogging"]["aerated_bed_solids_kg_per_m2_year"])
ld = res["land"]
check("spatial", "treatment footprint incl. berms <= 60 % of the 14 ha site", ld["share_of_site"] <= 0.60, "%.0f m2 = %.1f %%" % (ld["gross_area_m2"], 100 * ld["share_of_site"]))
en = res["energy"]
check("see", "energy intensity <= 0.30 kWh per m3 treated", en["kWh_per_m3_treated"] <= 0.30, "%.3f kWh/m3; %.0f MWh/year; %.0f tCO2/year at the assumed grid factor" % (en["kWh_per_m3_treated"], en["total_MWh"], en["tCO2_per_year"]))
e_graph = sum(r["flow"][f]["value"] for f, r in flow_rel.items() if r["system"] == "energy")
check("see", "exported electricity equals calculated electricity", abs(e_graph - en["total_MWh"]) < 1e-9, "%.2f MWh/year" % e_graph)

# ------------------------------------------------------------ robustness ---
sp = res["sensitivity_pessimistic"]
fails = [k for k, v in sp["pass"].items() if not v]
check("robustness", "Grade II still met with all rate constants x0.6, background concentrations x1.5 and fixed removals x0.7", not fails,
      "fails: " + ", ".join("%s %.3g (limit %g)" % (k, sp["worst_month_effluent"][k], lim[k]) for k in fails) if fails else "all pass")
for nm, o in res["sensitivity_one_at_a_time"].items():
    fails = [k for k, v in o["pass"].items() if not v]
    check("robustness", "Grade II still met with " + nm.replace("_", " "), not fails,
          "fails: " + ", ".join("%s %.3g (limit %g)" % (k, o["worst_month_effluent"][k], lim[k]) for k in fails) if fails else "all pass")

untested = [
    "Official DTDL parser validation of model.json and graph.json",
    "Import into Azure Digital Twins / Azure Digital Twins Explorer",
    "Calibration against measured river quality, pilot data or a process simulator (all rate constants are literature-type assumptions)",
    "GB 3838 Table 1 items not modelled: pH, temperature, metals, fluoride, cyanide, phenols, oils, surfactants, sulphide, selenium, arsenic",
    "Flood level, storm overtopping and river stage at the intake",
    "Soil and groundwater contamination of the former industrial site and liner integrity",
    "Capital and operating cost; wetland CH4/N2O emissions",
    "Sub-monthly variation: storm shock loads, diurnal oxygen swings, cold snaps below the monthly mean",
]
report = {"summary": {"pass": sum(c["status"] == "pass" for c in checks), "fail": sum(c["status"] == "FAIL" for c in checks),
                      "untested": len(untested)}, "checks": checks, "untested": untested, "assetBalances": rows,
          "boundaryBalances": {k: dict(b) for k, b in bnd.items()}}
json.dump(report, open(os.path.join(OUT, "results/check_report.json"), "w"), indent=1)
for c in checks:
    print("[%s] %-12s %s -- %s" % (c["status"], c["group"], c["check"], c["detail"]))
print(report["summary"])
sys.exit(1 if report["summary"]["fail"] else 0)
