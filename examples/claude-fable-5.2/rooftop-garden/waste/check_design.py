#!/usr/bin/env python3
"""Independent checks of the exported design. Reads only model.json, graph.json and ledger.json
(not the simulation), recomputes balances and KPIs from the exported values, and writes check_report.json.
Exit code 1 if any check FAILS. PROVISIONAL / UNTESTED items are reported, not failed.
Run: python3 check_design.py
"""
import json, math, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, "graph.json")))
L = json.load(open(os.path.join(HERE, "ledger.json")))
MODEL = json.load(open(os.path.join(HERE, "model.json")))
tw = G["digitalTwinsGraph"]["digitalTwins"]; rel = G["digitalTwinsGraph"]["relationships"]
T = {t["$dtId"]: t for t in tw}
R = []
def add(group, name, status, detail): R.append(dict(group=group, check=name, status=status, detail=detail))
def ok(group, name, cond, detail): add(group, name, "PASS" if cond else "FAIL", detail)
P = L["meta"]["idPrefix"]; B = P + "boundary"
A = {k: v["value"] for k, v in L["assumptions"].items()}; C = L["capacities"]

# ---------------------------------------------------------------- A. structure / schema
ids = {m["@id"] for m in MODEL}
ok("structure", "Explorer envelope keys", set(G) == {"digitalTwinsFileInfo", "digitalTwinsModels", "digitalTwinsGraph"} and G["digitalTwinsFileInfo"] == {"fileVersion": "1.0.0"}, "fileVersion 1.0.0")
ok("structure", "models included equal bundled model.json", G["digitalTwinsModels"] == MODEL, f"{len(MODEL)} interfaces")
ok("structure", "exact model references", all(t["$metadata"]["$model"] in ids for t in tw), "all $model IDs exist in model.json")
ok("structure", "unique twin IDs with design prefix", len(T) == len(tw) and all(i.startswith(P) for i in T), f"{len(tw)} twins")
rids = [r["$relationshipId"] for r in rel]
ok("structure", "unique relationship IDs", len(set(rids)) == len(rids), f"{len(rids)} relationships")
bnds = [t for t in tw if t["$metadata"]["$model"].endswith("SpatiotemporalBoundary;2")]
ok("structure", "one boundary, isEnvironment true", len(bnds) == 1 and bnds[0]["isEnvironment"] is True and bnds[0]["$dtId"] == B, B)
bnd = bnds[0]
allowed_twin = {"$dtId", "$metadata", "name", "displayName", "system", "stock"}
allowed_b = {"$dtId", "$metadata", "spaceExtent", "period", "isEnvironment", "stockIds", "flowIds", "boundarySystemDefinition"}
ok("structure", "no undeclared twin properties", all(set(t) <= (allowed_b if t is bnd else allowed_twin) for t in tw), "")
ok("structure", "twin property types", all(isinstance(t.get(k), str) for t in tw if t is not bnd for k in ("name", "displayName", "system")), "name/displayName/system strings")
ok("structure", "displayName <= 30 chars (twins)", all(len(t["displayName"]) <= 30 for t in tw if t is not bnd), "")
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
stocks, s_owner = {}, {}
bad = []
for t in tw:
    for sid, s in t.get("stock", {}).items():
        if sid in stocks: bad.append(sid)
        if set(s) != {"quantityName", "displayName", "opening", "closing", "unit"} or not (num(s["opening"]) and num(s["closing"])) or len(s["displayName"]) > 30: bad.append(sid)
        stocks[sid] = s; s_owner[sid] = t["$dtId"]
ok("structure", "stock map entries: fields, finite numbers, unique IDs", not bad, f"{len(stocks)} stocks; bad={bad}")
flows, bad = {}, []
names = {"spatiallyContains", "flowsTo", "boundedBy", "boundaryExchange"}
ok("structure", "relationship names valid", all(r["$relationshipName"] in names for r in rel), "")
for r in rel:
    n = r["$relationshipName"]; s, d = r["$sourceId"], r["$targetId"]
    base = {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"}
    if s not in T or d not in T: bad.append(r["$relationshipId"])
    if n == "flowsTo":
        if set(r) != base | {"name", "system", "flow"} or s == B or d == B: bad.append(r["$relationshipId"])
        for fid, f in r["flow"].items():
            if fid in flows or fid in stocks or set(f) != {"quantityName", "displayName", "value", "unit"} or not num(f["value"]) or f["value"] < 0 or len(f["displayName"]) > 30: bad.append(fid)
            flows[fid] = dict(f, src=s, dst=d, system=r["system"])
    elif n == "boundaryExchange":
        if set(r) != base | {"direction", "system", "quantityName", "displayName", "value", "unit"} or s != B or r["direction"] not in ("inflow", "outflow") or not num(r["value"]) or r["value"] < 0 or len(r["displayName"]) > 30: bad.append(r["$relationshipId"])
    elif n == "boundedBy":
        if set(r) != base or d != B: bad.append(r["$relationshipId"])
    else:
        if set(r) != base or s == B or d == B: bad.append(r["$relationshipId"])
ok("structure", "relationship endpoints, properties, finite non-negative values, unique flow IDs", not bad, f"{len(flows)} flows; bad={bad}")
cont = {r["$targetId"]: r["$sourceId"] for r in rel if r["$relationshipName"] == "spatiallyContains"}
site = [r["$sourceId"] for r in rel if r["$relationshipName"] == "boundedBy"]
def cyc(x):
    seen = set()
    while x in cont:
        if x in seen: return True
        seen.add(x); x = cont[x]
    return False
ok("structure", "containment acyclic; single site twin bounded by boundary", not any(cyc(x) for x in cont) and len(site) == 1 and set(cont.values()) == set(site), f"site={site}")
inside = set(cont) | set(site)
ok("structure", "stocks only on on-site assets, none on site twin", all(o in cont for o in s_owner.values()) and "stock" not in T[site[0]], "")
ok("structure", "boundary stockIds = all stocks inside", set(bnd["stockIds"]) == set(stocks) and all(v is True for v in bnd["stockIds"].values()), f"{len(bnd['stockIds'])}")
exp_f = {fid for fid, f in flows.items() if f["src"] in inside or f["dst"] in inside}
ok("structure", "boundary flowIds = all flows with an end inside", set(bnd["flowIds"]) == exp_f and all(v is True for v in bnd["flowIds"].values()), f"{len(bnd['flowIds'])}")
bsd = bnd["boundarySystemDefinition"]
ok("structure", "one boundarySystemDefinition entry for requested system 'waste'", list(bsd) == ["waste"] and set(bsd["waste"]) == {"flowUnit", "stockUnit", "flowToStockFactor"}, str(bsd))
SU = L["systemUnits"]
ok("structure", "one flow unit and one stock unit per system", all(f["unit"] == SU[f["system"]]["flowUnit"] for f in flows.values())
   and all(r["unit"] == SU[r["system"]]["flowUnit"] for r in rel if r["$relationshipName"] == "boundaryExchange")
   and all(stocks[s]["unit"] == SU[L["stocks"][s]["system"]]["stockUnit"] for s in stocks) and SU["waste"]["flowUnit"] == bsd["waste"]["flowUnit"], "units match ledger.systemUnits")
ok("structure", "exchanges attach to on-site assets only", all(r["$targetId"] in cont for r in rel if r["$relationshipName"] == "boundaryExchange"), "")

# ---------------------------------------------------------------- B. ledger agreement
gv = L["graphValues"]
ok("ledger", "every stock/flow/exchange has a ledger record and vice versa", set(L["stocks"]) == set(stocks) and set(L["flows"]) >= set(flows) and
   set(L["exchanges"]) == {r["$relationshipId"] for r in rel if r["$relationshipName"] == "boundaryExchange"}, "")
ok("ledger", "ledger values equal graph values", all(gv["stocks"][s]["opening"] == stocks[s]["opening"] and gv["stocks"][s]["closing"] == stocks[s]["closing"] for s in stocks)
   and all(gv["flows"][f]["value"] == flows[f]["value"] for f in flows) and set(gv["flows"]) == set(flows)
   and all(gv["exchanges"][r["$relationshipId"]]["value"] == r["value"] for r in rel if r["$relationshipName"] == "boundaryExchange"), "")

# ---------------------------------------------------------------- C. balances
TOL = {"waste": 5e-5, "nitrogen": 2e-3, "electricity": 1e-3}
bal = defaultdict(lambda: defaultdict(float))  # twin -> system -> in-out
for f in flows.values():
    bal[f["dst"]][f["system"]] += f["value"]; bal[f["src"]][f["system"]] -= f["value"]
exin = defaultdict(float)
for r in rel:
    if r["$relationshipName"] == "boundaryExchange":
        sgn = 1 if r["direction"] == "inflow" else -1
        bal[r["$targetId"]][r["system"]] += sgn * r["value"]; exin[r["system"]] += sgn * r["value"]
dst = defaultdict(lambda: defaultdict(float))
for s, rec in stocks.items(): dst[s_owner[s]][L["stocks"][s]["system"]] += rec["closing"] - rec["opening"]
table = []
for t in sorted(cont):
    for sysn in sorted(set(bal[t]) | set(dst[t])):
        resid = bal[t][sysn] * SU[sysn]["flowToStockFactor"] - dst[t][sysn]
        table.append(dict(asset=t, system=sysn, net_in=round(bal[t][sysn], 6), d_stock=round(dst[t][sysn], 6), residual=round(resid, 6)))
        ok("balance", f"asset balance {t} [{sysn}]", abs(resid) <= TOL[sysn], f"in-out={bal[t][sysn]:.6f}, d_stock={dst[t][sysn]:.6f}, residual={resid:.2e} {SU[sysn]['stockUnit']}")
bt = {}
for sysn in SU:
    cross = sum(f["value"] * ((f["dst"] in inside) - (f["src"] in inside)) for f in flows.values() if f["system"] == sysn) + exin[sysn]
    ds = sum(dst[t][sysn] for t in cont)
    bt[sysn] = dict(net_cross_in=round(cross, 6), d_stock=round(ds, 6), residual=round(cross - ds, 6))
    ok("balance", f"boundary balance [{sysn}]", abs(cross - ds) <= TOL[sysn] * 3, f"net crossing in={cross:.6f}, sum d_stock={ds:.6f} {SU[sysn]['stockUnit']}")

# ---------------------------------------------------------------- D. goal and KPIs
def fl(suffix): return flows[P + "flw-" + suffix]["value"]
food_in = sum(fl(f"w-cafe-{c}-receiving-food") for c in "abc")
contam_in = sum(fl(f"w-cafe-{c}-receiving-contam") for c in "abc")
food_lost = fl("w-receiving-landfill-food"); contam_out = fl("w-receiving-landfill-contam")
diverted = food_in - food_lost
goal = A["goal_food_waste_diverted_t_per_year"]
ok("goal", "KPI-1 food waste diverted from landfill >= 4.7 t/year", diverted >= goal, f"{diverted:.4f} t/year = delivered {food_in:.4f} - lost with rejects {food_lost:.4f}; margin {diverted-goal:+.4f}")
ok("goal", "KPI-2 no compost, overs or process residue to landfill (only sorting rejects)", {f["src"] for f in flows.values() if f["dst"] == P + "landfill"} == {P + "receiving"}, f"landfill receives {contam_out+food_lost:.4f} t/year sorting rejects only")
applied = fl("w-compost-store-beds-compost"); fines = fl("w-screen-compost-store-fines")
ok("goal", "KPI-3 all finished compost used on site (applied + held in store)", abs(fines - applied - (stocks[P+'stk-compost-store-mass']['closing'] - stocks[P+'stk-compost-store-mass']['opening'])) < 1e-4, f"screened {fines:.4f}, applied {applied:.4f} t/year")

# ---------------------------------------------------------------- E. process performance (from exported flows + ledger compositions)
f_fw = fl("w-receiving-composter-food"); f_gr = fl("w-beds-composter-residue"); f_ch = fl("w-bulking-store-composter-chips"); f_ov = fl("w-bulking-store-composter-overs")
water = f_fw*A["fw_moisture"] + f_gr*A["gr_moisture"] + f_ch*A["chip_moisture"] + f_ov*A["moisture_finished"]
feed = f_fw + f_gr + f_ch + f_ov; mo = water / feed
ok("process", "feed mix moisture 50-65 %", 0.50 <= mo <= 0.65, f"annual mix {mo*100:.1f} % (weekly {L['recipe']['moisture_min']*100:.1f}-{L['recipe']['moisture_max']*100:.1f} %)")
carbon = f_fw*(1-A["fw_moisture"])*A["fw_C_dm"] + f_gr*(1-A["gr_moisture"])*A["gr_C_dm"] + (f_ch*(1-A["chip_moisture"]) + f_ov*(1-A["moisture_finished"]))*A["chip_C_dm"]
n_in = (fl("n-receiving-composter-food") + fl("n-beds-composter-residue") + fl("n-bulking-store-composter-chips") + fl("n-bulking-store-composter-overs")) / 1000
cn = carbon / n_in
ok("process", "feed C:N 25-35", 25 <= cn <= 35 and 25 <= L["recipe"]["CN_min"] and L["recipe"]["CN_max"] <= 35, f"annual {cn:.1f}:1 (weekly {L['recipe']['CN_min']}-{L['recipe']['CN_max']})")
ok("process", "bulking-agent ratio plausible (0.2-0.6 t per t food+green)", 0.2 <= (f_ch+f_ov)/(f_fw+f_gr) <= 0.6, f"{(f_ch+f_ov)/(f_fw+f_gr):.2f} t/t")
HEAT, LAT = 17.0, 2.4  # MJ/kg DM degraded (cellulose-like), MJ/kg water evaporated at ~50 C
for nm, co2, vap in (("vessel", fl("w-composter-biofilter-co2"), fl("w-composter-biofilter-vapour")),
                     ("curing", next(r["value"] for r in rel if r["$relationshipId"] == P+"exc-curing-bays-co2"), next(r["value"] for r in rel if r["$relationshipId"] == P+"exc-curing-bays-vapour"))):
    deg = co2 / A["stoich_CO2_per_dm"]; ratio = vap*LAT / (deg*HEAT)
    ok("physics", f"evaporation in {nm} can be driven by biological heat (latent/heat <= 0.85)", ratio <= 0.85, f"degraded {deg:.3f} t DM -> {deg*HEAT:.1f} GJ; evaporation {vap:.3f} t needs {vap*LAT:.2f} GJ; ratio {ratio:.2f}")
o2 = sum(r["value"] for r in rel if r["$relationshipName"] == "boundaryExchange" and r["$relationshipId"].endswith("-o2"))
co2t = fl("w-composter-biofilter-co2") + next(r["value"] for r in rel if r["$relationshipId"] == P+"exc-curing-bays-co2")
ok("physics", "O2:CO2 mass ratio matches stoichiometry", abs(o2/co2t - A["stoich_O2_per_dm"]/A["stoich_CO2_per_dm"]) < 1e-4, f"{o2/co2t:.4f}")
dm_in = f_fw*(1-A["fw_moisture"]) + f_gr*(1-A["gr_moisture"]) + f_ch*(1-A["chip_moisture"]) + f_ov*(1-A["moisture_finished"])
ok("process", "overall dry-matter loss within 25-50 % of feed DM", 0.25 <= (co2t/A["stoich_CO2_per_dm"])/dm_in <= 0.50, f"{(co2t/A['stoich_CO2_per_dm'])/dm_in*100:.1f} % (year 1; batches in progress at year end)")
ngas = fl("n-composter-biofilter-ngas") + next(r["value"] for r in rel if r["$relationshipId"] == P+"exc-curing-bays-ngas")
ok("process", "gaseous N loss 15-40 % of N fed", 0.15 <= ngas/(n_in*1000) <= 0.40, f"{ngas:.2f} kg of {n_in*1000:.2f} kg = {ngas/(n_in*1000)*100:.1f} %")

# ---------------------------------------------------------------- F. capacity, spatial, application (steady-state peaks from ledger.projections)
pk = L["projections"]["peak_stock_t_year2"]; pf = C["peaking_factor"]
for key, asset in (("composter", "composter"), ("curing", "curing-bays"), ("bulking", "bulking-store"), ("store", "compost-store"), ("receiving", "receiving")):
    c = C[asset]; need = pk[key]*pf/c["bulk_density_t_m3"]; have = c["gross_m3"]*c["working_fill"]
    ok("capacity", f"{asset} working volume >= steady-state peak x {pf}", need <= have, f"need {need:.2f} m3, have {have:.2f} m3 ({need/have*100:.0f} % used)")
    ok("capacity", f"{asset} exported closing stock <= steady-state peak used for sizing", stocks[P+f"stk-{asset}-mass"]["closing"] <= pk[key] + 1e-6, f"closing {stocks[P+f'stk-{asset}-mass']['closing']:.4f} t <= peak {pk[key]:.4f} t")
yard = sum(C[k]["footprint_m2"] for k in ("composter", "curing-bays", "bulking-store", "compost-store", "receiving", "biofilter", "screen")) + C["yard_circulation_m2"]
lim = C["yard_area_limit_fraction_of_site"]*A["site_area_m2"]
ok("spatial", "compost yard footprint <= 5 % of roof", yard <= lim, f"{yard:.1f} m2 of {lim:.1f} m2 allowed ({yard/A['site_area_m2']*100:.1f} % of 560 m2)")
ok("spatial", "beds + yard fit on roof", A["bed_area_m2"] + yard <= A["site_area_m2"], f"{A['bed_area_m2']+yard:.1f} m2 of 560 m2; remainder paths, seating, access")
app2 = L["projections"]["year2_flows_t_per_year"]["store_to_beds"]; n2 = L["projections"]["year2_flows_kgN_per_year"]["store_to_beds"]
rate1, rate2 = applied*1000/A["bed_area_m2"], app2*1000/A["bed_area_m2"]
ok("application", "compost application <= 10 kg/m2/year (year 1 exported and steady state)", max(rate1, rate2) <= C["bed_application_cap_kg_m2_yr"], f"year 1 {rate1:.1f}, steady state {rate2:.1f} kg/m2/year")
navail = n2*1000*C["first_year_N_mineralisation_fraction"]/A["bed_area_m2"]
ok("application", "estimated plant-available N <= 20 g/m2/year (steady state)", navail <= C["available_N_cap_g_m2_yr"], f"{navail:.1f} g N/m2/year at 15 % first-year mineralisation; total N applied {n2*1000/A['bed_area_m2']:.0f} g/m2/year")
add("application", "total N loading and long-term accumulation / leaching to roof drainage", "UNTESTED", f"total N {n2*1000/A['bed_area_m2']:.0f} g/m2/year (~{n2*10/A['bed_area_m2']*1000:.0f} kg/ha/year) builds soil N; crop offtake and leaching unresolved (UNR-2)")
g = 9.81
for asset, key in (("composter", "composter"), ("curing-bays", "curing"), ("bulking-store", "bulking")):
    c = C[asset]; kpa = (c["tare_t"] + pk[key]*pf)*g/c["footprint_m2"]
    add("structural", f"{asset} distributed load <= assumed 4.8 kPa roof allowance", "PROVISIONAL PASS" if kpa <= C["assumed_roof_allowable_load_kPa"] else "FAIL", f"{kpa:.2f} kPa on {c['footprint_m2']} m2; roof capacity is an assumption (UNR-5), engineer to confirm")
kwh = fl("e-building-panel-composter-power")
ok("energy", "electricity demand small (< 1000 kWh/year) and balanced", kwh < 1000, f"{kwh:.0f} kWh/year = {kwh/diverted:.0f} kWh per t diverted")
ghg_lo, ghg_hi = diverted*(0.4-0.2), diverted*(0.7-0.05)
add("environment", "net greenhouse-gas benefit vs landfill", "UNTESTED", f"indicative only: {ghg_lo:.1f}-{ghg_hi:.1f} t CO2e/year avoided using generic factors (landfill 0.4-0.7, composting 0.05-0.2 t CO2e/t wet food waste); CH4/N2O not modelled (UNR-4)")
for name, why in (("pathogen kill (>= 55 C for 3 days in vessel)", "needs temperature logging in operation; no thermal model run"),
                  ("odour, flies and rodents in hot humid summer", "design measures only (sealed caddies, enclosed drum, biofilter, mesh-lined bays); not measured"),
                  ("cafe supply of 4.75 t/year and 2 % contamination", "assumed; needs a 4-week weigh audit (UNR-3)"),
                  ("labour, cost and operator availability", "estimated ~25 min/day; no cost model run"),
                  ("heavy-rain and typhoon/storm tie-down of covers", "design measure; wind loads not calculated"),
                  ("Azure Digital Twins import and official DTDL parser", "not run; only local structural checks above")):
    add("untested", name, "UNTESTED", why)

fails = [r for r in R if r["status"] == "FAIL"]
summary = dict(total=len(R), passed=sum(r["status"] == "PASS" for r in R), failed=len(fails),
               provisional=sum(r["status"].startswith("PROVISIONAL") for r in R), untested=sum(r["status"] == "UNTESTED" for r in R),
               key_numbers=dict(food_waste_delivered_t=round(food_in, 4), food_lost_with_rejects_t=round(food_lost, 4), food_waste_diverted_t=round(diverted, 4),
                                goal_t=goal, contaminants_to_landfill_t=round(contam_out, 4), compost_screened_t=round(fines, 4), compost_applied_t=round(applied, 4),
                                compost_applied_steady_state_t=app2, fresh_chips_delivered_t=fl("w-chip-depot-bulking-store-chips"), electricity_kWh=kwh,
                                feed_moisture=round(mo, 4), feed_CN=round(cn, 2)))
json.dump(dict(summary=summary, asset_balances=table, boundary_balances=bt, checks=R), open(os.path.join(HERE, "check_report.json"), "w"), indent=2)
for r in R: print(f"[{r['status']:16s}] {r['group']:11s} {r['check']} :: {r['detail']}")
print(json.dumps(summary, indent=1))
sys.exit(1 if fails else 0)
