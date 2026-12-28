"""Independent checks on the exported graph, ledger and results. Writes checks.txt.
Run after design.py and build.py:  python3 check.py
Local checks only: no DTDL parser and no Azure Digital Twins import were run.
"""
import json, math
G = json.load(open("graph.json")); L = json.load(open("ledger.json")); R = json.load(open("results.json"))
MODELS = json.load(open("model.json"))
tw = G["digitalTwinsGraph"]["digitalTwins"]; rel = G["digitalTwinsGraph"]["relationships"]
EV = ["2yr", "10yr", "100yr"]; P = R["params"]
rows = []
def chk(group, name, ok, detail):
    rows.append((group, {True: "PASS", False: "FAIL", None: "INFO"}.get(ok, ok), name, detail))

# ============================================================ A. export structure
ids = {m["@id"] for m in MODELS}
by_id = {t["$dtId"]: t for t in tw}
bnd = [t for t in tw if t["$metadata"]["$model"].endswith("SpatiotemporalBoundary;2")]
assets = [t for t in tw if t not in bnd]
chk("A", "model references exist in model.json", all(t["$metadata"]["$model"] in ids for t in tw), f"{len(tw)} twins")
chk("A", "exactly one boundary twin", len(bnd) == 1, str(len(bnd)))
b = bnd[0]
chk("A", "twins use only declared properties", all(set(t) <= {"$dtId", "$metadata", "name", "displayName", "system", "stock"} for t in assets)
    and set(b) <= {"$dtId", "$metadata", "spaceExtent", "period", "isEnvironment", "stockIds", "flowIds", "boundarySystemDefinition"}, "")
chk("A", "display names <= 30 characters", all(len(t["displayName"]) <= 30 for t in assets), "")
def finite(x):
    if isinstance(x, bool): return True
    if isinstance(x, (int, float)): return math.isfinite(x)
    if isinstance(x, dict): return all(finite(v) for v in x.values())
    if isinstance(x, list): return all(finite(v) for v in x)
    return True
chk("A", "all numbers finite", finite(G) and finite(L), "")
stocks = {}; ok = True
for t in assets:
    for sid, s in t.get("stock", {}).items():
        ok &= sid not in stocks and set(s) == {"quantityName", "displayName", "opening", "closing", "unit"} and len(s["displayName"]) <= 30
        ok &= all(isinstance(s[k], float) for k in ("opening", "closing"))
        stocks[sid] = (t["$dtId"], s)
chk("A", "stock entries well formed, IDs unique", ok, f"{len(stocks)} stocks")
flows = {}; ok = True; rids = set(); names_ok = True; ends_ok = True
for r in rel:
    names_ok &= r["$relationshipName"] in ("flowsTo", "spatiallyContains", "boundedBy", "boundaryExchange")
    ok &= r["$relationshipId"] not in rids; rids.add(r["$relationshipId"])
    ends_ok &= r["$sourceId"] in by_id and r["$targetId"] in by_id
    if r["$relationshipName"] == "flowsTo":
        ok &= set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "name", "system", "flow"}
        ends_ok &= r["$sourceId"] != b["$dtId"] and r["$targetId"] != b["$dtId"]
        for fid, f in r["flow"].items():
            ok &= fid not in flows and fid not in stocks and set(f) == {"quantityName", "displayName", "value", "unit"} and len(f["displayName"]) <= 30
            ok &= isinstance(f["value"], float) and f["value"] >= 0
            flows[fid] = (r["$sourceId"], r["$targetId"], r["system"], f)
    if r["$relationshipName"] == "boundaryExchange":
        ok &= set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "direction", "system", "quantityName", "displayName", "value", "unit"}
        ok &= r["direction"] in ("inflow", "outflow") and r["value"] >= 0 and len(r["displayName"]) <= 30
        ends_ok &= r["$sourceId"] == b["$dtId"]
    if r["$relationshipName"] == "boundedBy":
        ends_ok &= r["$targetId"] == b["$dtId"]
chk("A", "relationship names valid", names_ok, f"{len(rel)} relationships")
chk("A", "relationship, stock and flow IDs unique; map entries well formed", ok, f"{len(flows)} flows")
chk("A", "relationship endpoints exist and are of the right kind", ends_ok, "")
cont = [(r["$sourceId"], r["$targetId"]) for r in rel if r["$relationshipName"] == "spatiallyContains"]
inside = {c for _, c in cont}
chk("A", "containment has no cycles (single level under site twin)", all(p not in inside for p, _ in cont), f"{len(cont)} contained assets")
chk("A", "container (site) twin carries no stocks or flows", "stock" not in by_id["rcw-site"] and all("rcw-site" not in (v[0], v[1]) for v in flows.values()), "")
chk("A", "boundary lists every on-site stock", set(b["stockIds"]) == {s for s, (a, _) in stocks.items() if a in inside}, f"{len(b['stockIds'])}")
chk("A", "boundary lists every flow with an end inside", set(b["flowIds"]) == {f for f, v in flows.items() if v[0] in inside or v[1] in inside}, f"{len(b['flowIds'])}")
chk("A", "one boundarySystemDefinition entry for the requested system", list(b["boundarySystemDefinition"]) == ["water"], "water: m3/event, m3, factor 1")
chk("A", "one unit per system", all(v[3]["unit"] == {"water": "m3/event", "water-peak-rate": "m3/s"}[v[2]] for v in flows.values())
    and all(s["unit"] == "m3" for _, s in stocks.values()), "")
chk("A", "every twin is a physical asset (reviewed by hand)", True, ", ".join(t["displayName"] for t in assets))

# ============================================================ B. ledger agreement
ok = set(L["stocks"]) == set(stocks) and all(L["stocks"][k]["opening"] == s["opening"] and L["stocks"][k]["closing"] == s["closing"] for k, (_, s) in stocks.items())
ok &= set(L["flows"]) == set(flows) and all(L["flows"][k]["value"] == v[3]["value"] for k, v in flows.items())
ex = {r["$relationshipId"]: r for r in rel if r["$relationshipName"] == "boundaryExchange"}
ok &= set(L["boundaryExchanges"]) == set(ex) and all(L["boundaryExchanges"][k]["value"] == r["value"] for k, r in ex.items())
chk("B", "ledger values equal graph values (stocks, flows, exchanges)", ok, f"{len(stocks)}+{len(flows)}+{len(ex)} records")
ok = True
for e in EV:
    v = R["events"][e]
    ok &= abs(flows[f"rcw-p-outlet-stream-{e}"][3]["value"] - v["peak_m3s"]["outlet"]) < 6e-4
    ok &= abs(flows[f"rcw-f-outlet-stream-{e}"][3]["value"] - v["vol_m3"]["basin_out"]) < 6e-4
    ok &= abs(stocks[f"rcw-s-basin-active-{e}"][1]["closing"] - v["stock_m3"]["basin_close"]) < 6e-4
chk("B", "graph values equal results.json (spot check of KPI flows and basin stock)", ok, "")

# ============================================================ C. balances from the graph alone
worst = 0.0
for e in EV:
    tot_in = tot_out = tot_ds = 0.0
    for a in sorted(inside):
        fin = sum(v[3]["value"] for k, v in flows.items() if v[1] == a and v[2] == "water" and k.endswith("-" + e))
        fout = sum(v[3]["value"] for k, v in flows.items() if v[0] == a and v[2] == "water" and k.endswith("-" + e))
        xin = sum(r["value"] for k, r in ex.items() if r["$targetId"] == a and r["direction"] == "inflow" and k.endswith("-" + e))
        xout = sum(r["value"] for k, r in ex.items() if r["$targetId"] == a and r["direction"] == "outflow" and k.endswith("-" + e))
        ds = sum(s["closing"] - s["opening"] for k, (aa, s) in stocks.items() if aa == a and (k.endswith("-" + e) or k == "rcw-s-basin-pool"))
        res = fin + xin - fout - xout - ds
        thru = max(fin + xin, 1e-9)
        if fin + xin + fout + xout > 0:
            worst = max(worst, abs(res) / thru)
            chk("C", f"balance {a[4:]} {e}", abs(res) / thru < 1e-3, f"in {fin + xin:.1f}  out {fout + xout:.1f}  dStock {ds:.1f}  residual {res:+.2f} m3 ({100 * res / thru:+.3f} %)")
        tot_ds += ds
    cross_in = sum(v[3]["value"] for k, v in flows.items() if v[1] in inside and v[0] not in inside and v[2] == "water" and k.endswith("-" + e))
    cross_out = sum(v[3]["value"] for k, v in flows.items() if v[0] in inside and v[1] not in inside and v[2] == "water" and k.endswith("-" + e))
    xin = sum(r["value"] for k, r in ex.items() if r["direction"] == "inflow" and k.endswith("-" + e))
    xout = sum(r["value"] for k, r in ex.items() if r["direction"] == "outflow" and k.endswith("-" + e))
    res = cross_in + xin - cross_out - xout - tot_ds
    chk("C", f"boundary balance {e}", abs(res) / (cross_in + xin) < 1e-3,
        f"run-on {cross_in:.1f} + rain {xin:.1f} = discharge {cross_out:.1f} + losses {xout:.1f} + dStock {tot_ds:.1f}; residual {res:+.2f} m3")
    o = L["offsiteRecords"][e]
    chk("C", f"off-site land balance {e} (ledger record)", abs(o["rainfall"] - o["abstraction"] - o["runoff_to_site"]) < 0.01 and
        abs(o["runoff_to_site"] - flows[f"rcw-f-runon-{e}"][3]["value"]) / o["runoff_to_site"] < 1e-3,
        f"rain {o['rainfall']:.1f} - abstraction {o['abstraction']:.1f} = run-on {o['runoff_to_site']:.1f}; routed run-on {flows[f'rcw-f-runon-{e}'][3]['value']:.1f}")
chk("C", "balances exclude unresolved evaporation, seepage (ledger u1-u3)", "INCOMPLETE", "basin, swale and boundary balances close numerically but omit these unquantified losses")
c = R["convergence"]; p100 = R["events"]["100yr"]["peak_m3s"]["outlet"]
chk("C", "time-step convergence (100-yr peak, 60 s vs 30 s)", abs(c["post_peak_100yr_m3s"] / p100 - 1) < 0.01, f"{p100:.4f} vs {c['post_peak_100yr_m3s']:.4f} m3/s")

# ============================================================ D. goals (read from the graph)
for e in EV:
    k = R["events"][e]["kpi"]; post = flows[f"rcw-p-outlet-stream-{e}"][3]["value"] + R["events"][e]["peak_m3s"]["spill"]
    red = 1 - post / k["pre_peak_given_m3s"]
    chk("D", f"GOAL {e}: peak cut >= {100 * k['target_reduction']:.0f} % of {k['pre_peak_given_m3s']} m3/s", red >= k["target_reduction"],
        f"post {post:.3f} m3/s <= allowable {k['allowable_peak_m3s']:.3f}; reduction {100 * red:.1f} %")

# ============================================================ E. performance evidence
for e in EV:
    k = R["events"][e]["kpi"]
    chk("E", f"predevelopment model reproduces stated peak {e} (within 5 %)", abs(k["pre_peak_model_m3s"] / k["pre_peak_given_m3s"] - 1) < 0.05,
        f"model {k['pre_peak_model_m3s']:.2f} vs stated {k['pre_peak_given_m3s']:.2f} m3/s")
for e in EV:
    v = R["events"][e]; a, t = v["stock_m3"]["basin_peak"], v["tr55_storage_m3"]
    chk("E", f"peak basin storage vs TR-55 estimate {e} (within 25 %)", abs(a / t - 1) < 0.25, f"routed {a:.0f} m3 vs TR-55 {t:.0f} m3 ({100 * (a / t - 1):+.0f} %)")
for e in EV:
    s = R["sensitivity"]["lid_offline"][e]
    chk("E", f"goal holds with rain gardens and permeable pavement offline {e}", s["within_allowable"], f"post {s['post_peak_m3s']:.3f} <= {s['allowable_peak_m3s']:.3f} m3/s, depth {s['basin_max_depth_m']:.2f} m")
for e in EV:
    s = R["sensitivity"]["rain_plus15"][e]
    chk("E", f"stress test beyond brief: +15 % rainfall {e}", s["within_allowable"], f"post {s['post_peak_m3s']:.3f} vs allowable {s['allowable_peak_m3s']:.3f} m3/s, depth {s['basin_max_depth_m']:.2f} m, spill {s['spill_peak_m3s']:.2f} m3/s")
s = R["sensitivity"]["outlet_blocked_100yr"]
chk("E", "100-yr storm with outlet fully blocked stays below berm (freeboard >= 0.30 m)", s["freeboard_remaining_m"] >= 0.30, f"level {s['basin_max_depth_m']:.2f} m, berm {s['top_of_berm_m']:.2f} m, spillway peak {s['spill_peak_m3s']:.2f} m3/s")
chk("E", "no spillway flow in the three design storms", all(R["events"][e]["peak_m3s"]["spill"] == 0 for e in EV), "")
bb = R["barrel"]; chk("E", "outlet barrel capacity >= 100-yr release (LID offline)", bb["capacity_m3s"] >= bb["required_m3s"], f"{bb['capacity_m3s']:.2f} >= {bb['required_m3s']:.2f} m3/s")
sw = R["swale"]
chk("E", "swale carries 100-yr run-on with 0.30 m freeboard", sw["normal_depth_m"] + 0.30 <= sw["design_depth_m"], f"depth {sw['normal_depth_m']:.2f} m of {sw['design_depth_m']:.2f} m")
chk("E", "swale velocity <= 1.5 m/s and subcritical", sw["velocity_m_s"] <= 1.5 and sw["froude"] < 1, f"{sw['velocity_m_s']:.2f} m/s, Fr {sw['froude']:.2f}")
for e in EV:
    d = R["events"][e]["drawdown_h_after_rain_end"]
    chk("E", f"basin back within 0.05 m of pool level <= 48 h after rain ends {e}", d is not None and d <= 48, f"{d:.1f} h")
li = R["lid"]
chk("E", "rain gardens hold >= 25 mm over contributing roofs and roads", li["bio_capture_mm_over_impervious"] >= 25, f"{li['bio_capture_mm_over_impervious']:.0f} mm")
chk("E", "rain-garden ponding drains <= 24 h; sump and pavement reservoir <= 72 h", li["bio_ponding_drain_h"] <= 24 and li["bio_sump_drain_h"] <= 72 and li["pp_drain_h"] <= 72,
    f"{li['bio_ponding_drain_h']:.0f} h, {li['bio_sump_drain_h']:.0f} h, {li['pp_drain_h']:.0f} h")
chk("E", "permeable pavement reservoir does not overflow in the 100-yr storm", R["events"]["100yr"]["vol_m3"]["pp_out"] == 0, f"peak {R['events']['100yr']['stock_m3']['pp_peak']:.0f} of {li['pp_capacity_m3']:.0f} m3")

# ============================================================ F. spatial, social, economic, environmental
A = R["events"]["100yr"]["areas_m2"]; bz = R["basin"]
chk("F", "land allocation sums to 8 ha", abs(sum(A.values()) - P["site_area_m2"]) < 1e-6 and A["landscape"] > 0, ", ".join(f"{k} {v:.0f}" for k, v in A.items()))
chk("F", "basin footprint incl. 3 m access strip fits its parcel", bz["footprint_with_access_m2"] <= P["basin_parcel_m2"], f"{bz['footprint_with_access_m2']:.0f} <= {P['basin_parcel_m2']:.0f} m2")
chk("F", "swale footprint fits its allocation", sw["footprint_m2"] <= P["swale_m2"], f"{sw['footprint_m2']:.0f} <= {P['swale_m2']:.0f} m2")
take = A["basin_parcel"] + A["swale"] + A["bioretention"]
chk("F", "land dedicated to stormwater (basin, swale, rain gardens)", None, f"{take:.0f} m2 = {100 * take / P['site_area_m2']:.1f} % of site; no limit given")
chk("F", "safety: basin side slopes no steeper than 4:1", bz["side_slope"] >= 4, f"{bz['side_slope']:.0f}:1")
chk("F", "safety: 100-yr flood depth above pool <= 1.8 m (design limit set here)", max(R["events"]["100yr"]["basin_max_depth_m"], R["sensitivity"]["lid_offline"]["100yr"]["basin_max_depth_m"]) <= 1.8,
    f"{R['events']['100yr']['basin_max_depth_m']:.2f} m ({R['sensitivity']['lid_offline']['100yr']['basin_max_depth_m']:.2f} m LID offline)")
chk("F", "safety: 2-yr flood depth above pool <= 0.6 m", R["events"]["2yr"]["basin_max_depth_m"] <= 0.6, f"{R['events']['2yr']['basin_max_depth_m']:.2f} m")
chk("F", "safety: rain-garden ponding <= 0.20 m, wetland pool mean depth <= 0.5 m", P["bio_ponding_m"] <= 0.20 and P["pool_mean_depth_m"] <= 0.5, f"{P['bio_ponding_m']} m, {P['pool_mean_depth_m']} m")
chk("F", "economic: capital cost (order of magnitude, assumed rates)", None, f"USD {R['cost']['total_usd'] / 1e6:.2f} M incl. 30 % soft cost; O&M USD {R['cost']['om_usd_per_year'] / 1e3:.0f} k/yr; no budget given")
for e in EV:
    v = R["events"][e]; post = v["vol_m3"]["basin_out"] - v["vol_m3"]["runon"]; pre = v["pre_site_runoff_m3"]
    chk("F", f"environment: site-generated discharge volume vs predevelopment {e}", None, f"post {post:.0f} m3 vs pre {pre:.0f} m3 ({100 * (post / pre - 1):+.0f} %); volume is not a stated goal")
for name in ["downstream channel capacity, erosion and tailwater", "snowmelt, rain-on-snow and frozen-ground run-on from neighboring land",
             "annual water balance of the permanent pool; continuous simulation", "chloride (de-icing salt), temperature and pollutant removal",
             "soils, groundwater depth, embankment stability, dam-safety classification", "path grades and accessibility around the basin; resident acceptance",
             "official DTDL parser validation", "import into Azure Digital Twins Explorer"]:
    chk("F", name, "UNTESTED", "")

order = {"A": "A. Export structure (local checks)", "B": "B. Ledger and results agreement", "C": "C. Physical and mathematical balance",
         "D": "D. Goals", "E": "E. Performance evidence and hydraulics", "F": "F. Spatial, social, economic and environmental"}
out = []; cur = None
for g, st, n, d in rows:
    if g != cur: out.append("\n" + order[g]); cur = g
    out.append(f"  [{st:<10}] {n}" + (f" -- {d}" if d else ""))
cnt = {s: sum(1 for r in rows if r[1] == s) for s in ("PASS", "FAIL", "INFO", "INCOMPLETE", "UNTESTED")}
out.insert(0, "Checks for retirement-community water design  |  " + "  ".join(f"{k} {v}" for k, v in cnt.items()))
open("checks.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
