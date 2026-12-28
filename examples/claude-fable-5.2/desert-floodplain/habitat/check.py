#!/usr/bin/env python3
"""Independent checks on the exported graph.json and ledger.json.

Reads only the exported files (not design.py), then:
  1. export structure against model.json (local check, not the official DTDL parser, not an Azure import)
  2. ledger agreement with the graph
  3. mass and energy balances per asset and for the site boundary, recomputed from graph values
  4. the survival goal, recomputed from exported stocks and flows
Writes check_report.json. Exit code 1 if an export, ledger or balance check fails.
A failed design goal is reported but does not change the exit code.
"""
import json, math, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, "graph.json")))
L = json.load(open(os.path.join(HERE, "ledger.json")))
MODELS = json.load(open(os.path.join(HERE, "model.json")))
results = []


def rec(group, cid, ok, detail=""):
    results.append(dict(group=group, id=cid, status="pass" if ok else "fail", detail=detail))


# ---- 1. structure ----------------------------------------------------------
rec("export", "envelope", G.get("digitalTwinsFileInfo") == {"fileVersion": "1.0.0"} and set(G) == {"digitalTwinsFileInfo", "digitalTwinsModels", "digitalTwinsGraph"})
rec("export", "models-match-bundled", G["digitalTwinsModels"] == MODELS, "digitalTwinsModels equals the skill's model.json")
model_ids = {m["@id"] for m in MODELS}
twins = G["digitalTwinsGraph"]["digitalTwins"]
rels = G["digitalTwinsGraph"]["relationships"]
T = {t["$dtId"]: t for t in twins}
BND = "dtmi:com:example:SpatiotemporalBoundary;2"
rec("export", "unique-twin-ids", len(T) == len(twins))
rec("export", "unique-relationship-ids", len({r["$relationshipId"] for r in rels}) == len(rels))
rec("export", "model-refs", all(t["$metadata"]["$model"] in model_ids for t in twins))
bnds = [t for t in twins if t["$metadata"]["$model"] == BND]
rec("export", "one-boundary", len(bnds) == 1)
B = bnds[0]
assets = {k: t for k, t in T.items() if t is not B}
rec("export", "asset-roles", all(t["$metadata"]["$model"].split(":")[-1] in ("InputTwin;2", "ProcessTwin;2", "OutputTwin;2") for t in assets.values()))
rec("export", "twin-properties", all(set(t) <= {"$dtId", "$metadata", "name", "displayName", "system", "stock"} and
                                      all(isinstance(t.get(k), str) and t[k] for k in ("name", "displayName", "system")) for t in assets.values()))
rec("export", "boundary-properties", set(B) == {"$dtId", "$metadata", "spaceExtent", "period", "isEnvironment", "stockIds", "flowIds", "boundarySystemDefinition"}
    and B["isEnvironment"] is True)
rec("export", "id-prefix", all(k.startswith(L["idPrefix"]) for k in T) and all(r["$relationshipId"].startswith(L["idPrefix"]) for r in rels))


def finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


stocks, bad = {}, []
for tid, t in assets.items():
    for sid, s in t.get("stock", {}).items():
        if sid in stocks or set(s) != {"quantityName", "displayName", "opening", "closing", "unit"} or not (finite(s["opening"]) and finite(s["closing"])) \
                or s["opening"] < 0 or s["closing"] < 0 or not all(isinstance(s[k], str) and s[k] for k in ("quantityName", "displayName", "unit")):
            bad.append(sid)
        stocks[sid] = dict(s, twin=tid)
rec("export", "stock-entries", not bad and len(stocks) > 0, f"{len(stocks)} stocks; bad: {bad}")

flows, exch, contains, bounded, bad = {}, {}, [], [], []
for r in rels:
    n, s, t = r["$relationshipName"], r["$sourceId"], r["$targetId"]
    if s not in T or t not in T:
        bad.append(r["$relationshipId"]); continue
    if n == "flowsTo":
        ok = set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "name", "system", "flow"} and s in assets and t in assets and s != t and len(r["flow"]) > 0
        for fid, f in r["flow"].items():
            ok = ok and fid not in flows and fid not in stocks and set(f) == {"quantityName", "displayName", "value", "unit"} and finite(f["value"]) and f["value"] >= 0
            flows[fid] = dict(f, src=s, tgt=t, system=r["system"], rel=r["$relationshipId"])
        if not ok:
            bad.append(r["$relationshipId"])
    elif n == "boundaryExchange":
        ok = set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "direction", "system", "quantityName", "displayName", "value", "unit"} \
            and s == B["$dtId"] and t in assets and r["direction"] in ("inflow", "outflow") and finite(r["value"]) and r["value"] >= 0
        exch[r["$relationshipId"]] = r
        if not ok:
            bad.append(r["$relationshipId"])
    elif n == "spatiallyContains":
        contains.append((s, t))
        if set(r) != {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"} or s not in assets or t not in assets:
            bad.append(r["$relationshipId"])
    elif n == "boundedBy":
        bounded.append((s, t))
        if set(r) != {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"} or t != B["$dtId"]:
            bad.append(r["$relationshipId"])
    else:
        bad.append(r["$relationshipId"])
rec("export", "relationships", not bad, f"{len(flows)} flows, {len(exch)} boundary exchanges; bad: {bad}")
labels = [t["displayName"] for t in assets.values()] + [s["displayName"] for s in stocks.values()] + [f["displayName"] for f in flows.values()] + [e["displayName"] for e in exch.values()]
rec("export", "display-names-30", all(0 < len(x) <= 30 for x in labels), f"longest {max(len(x) for x in labels)}")

# containment: single site, no cycles, on-site set
rec("export", "site-bounded", len(bounded) == 1)
site = bounded[0][0]
children = defaultdict(list)
for s, t in contains:
    children[s].append(t)
onsite, stack, cyc = set(), [site], False
while stack:
    for c in children[stack.pop()]:
        if c in onsite or c == site:
            cyc = True
        else:
            onsite.add(c); stack.append(c)
rec("export", "containment-acyclic", not cyc and all(s == site or s in onsite for s, _ in contains), f"{len(onsite)} on-site assets")
rec("export", "site-twin-has-no-stock", "stock" not in T[site])
inside_stocks = {sid for sid, s in stocks.items() if s["twin"] in onsite}
inside_flows = {fid for fid, f in flows.items() if f["src"] in onsite or f["tgt"] in onsite}
rec("export", "boundary-stockIds", set(B["stockIds"]) == inside_stocks and all(v is True for v in B["stockIds"].values()))
rec("export", "boundary-flowIds", set(B["flowIds"]) == inside_flows and all(v is True for v in B["flowIds"].values()))
rec("export", "exchanges-on-site-only", all(e["$targetId"] in onsite for e in exch.values()))
bsd = B["boundarySystemDefinition"]
rec("export", "one-system-definition", set(bsd) == {"habitat"} and set(bsd["habitat"]) == {"flowUnit", "stockUnit", "flowToStockFactor"} and finite(bsd["habitat"]["flowToStockFactor"]))

# ---- 2. ledger agreement ---------------------------------------------------
units = dict(L["systemUnits"]); units.update(L["requestedSystem"])
rec("ledger", "requested-system-matches-boundary", L["requestedSystem"] == bsd)
rec("ledger", "stock-ids", set(L["stocks"]) == set(stocks))
rec("ledger", "flow-ids", set(L["flows"]) == set(flows))
rec("ledger", "exchange-ids", set(L["boundaryExchanges"]) == set(exch))
tol = lambda a, b: abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))
rec("ledger", "flow-year-sums", all(tol(sum(L["flows"][f]["byYear"].values()), flows[f]["value"]) and L["flows"][f]["system"] == flows[f]["system"] for f in flows))
rec("ledger", "exchange-year-sums", all(tol(sum(L["boundaryExchanges"][e]["byYear"].values()), exch[e]["value"]) and L["boundaryExchanges"][e]["system"] == exch[e]["system"]
                                         and L["boundaryExchanges"][e]["direction"] == exch[e]["direction"] for e in exch))
rec("ledger", "stock-twins", all(L["stocks"][s]["twin"] == stocks[s]["twin"] for s in stocks))
sys_of_stock = {s: L["stocks"][s]["system"] for s in stocks}
all_sys = {f["system"] for f in flows.values()} | {e["system"] for e in exch.values()} | set(sys_of_stock.values())
rec("ledger", "units-declared", all_sys <= set(units), f"systems: {sorted(all_sys)}")
rec("ledger", "one-unit-per-system", all(f["unit"] == units[f["system"]]["flowUnit"] for f in flows.values()) and
    all(e["unit"] == units[e["system"]]["flowUnit"] for e in exch.values()) and all(stocks[s]["unit"] == units[sys_of_stock[s]]["stockUnit"] for s in stocks))
rec("ledger", "unresolved-recorded", len(L["unresolved"]) > 0 and all({"id", "asset", "direction", "system", "quantity", "unit", "reason"} <= set(u) for u in L["unresolved"]))

# ---- 3. balances -----------------------------------------------------------
balances = []


def balance(label, members, kind):
    for sysn in sorted(all_sys):
        k = units[sysn]["flowToStockFactor"]
        inn = sum(f["value"] for f in flows.values() if f["system"] == sysn and f["tgt"] in members and f["src"] not in members)
        out = sum(f["value"] for f in flows.values() if f["system"] == sysn and f["src"] in members and f["tgt"] not in members)
        inn += sum(e["value"] for e in exch.values() if e["system"] == sysn and e["$targetId"] in members and e["direction"] == "inflow")
        out += sum(e["value"] for e in exch.values() if e["system"] == sysn and e["$targetId"] in members and e["direction"] == "outflow")
        ds = sum(s["closing"] - s["opening"] for sid, s in stocks.items() if s["twin"] in members and sys_of_stock[sid] == sysn)
        if inn == 0 and out == 0 and ds == 0:
            continue
        resid = k * (inn - out) - ds
        ok = abs(resid) <= 1e-6 * max(1.0, inn, out, abs(ds))
        balances.append(dict(scope=label, system=sysn, inflow=inn, outflow=out, stockChange=ds, residual=resid, unit=units[sysn]["stockUnit"], status="pass" if ok else "fail"))
        rec("balance", f"{kind}:{label}:{sysn}", ok, f"in {inn:.6g} - out {out:.6g} = {inn - out:.6g}; stock change {ds:.6g}; residual {resid:.3g}")


for a in sorted(onsite):
    balance(a, {a}, "asset")
balance("site boundary", onsite, "boundary")
offsite = sorted(set(assets) - onsite - {site})

# ---- 4. goal recomputed from the export -------------------------------------
planted = sum(f["value"] for fid, f in flows.items() if "-f-plant-initial-" in fid)
replaced = sum(f["value"] for fid, f in flows.items() if "-f-plant-replace-" in fid)
cohort = sum(s["closing"] for sid, s in stocks.items() if "-s-cohort-" in sid)
repl = sum(s["closing"] for sid, s in stocks.items() if "-s-repl-" in sid)
kpi = dict(planted=planted, replacements_installed=replaced, cohort_alive=cohort, replacements_alive=repl,
           cohort_survival=cohort / planted, stocking=(cohort + repl) / planted, survival_all_installed=(cohort + repl) / (planted + replaced))
rec("ledger", "kpi-agrees-with-graph", tol(kpi["cohort_survival"], L["results"]["kpi"]["cohort_survival"]) and tol(kpi["stocking"], L["results"]["kpi"]["stocking"])
    and tol(kpi["survival_all_installed"], L["results"]["kpi"]["survival_all_installed"]))
by_block = {}
for z in "abcd":
    p = flows[f"{L['idPrefix']}f-plant-initial-{z}"]["value"]
    c = stocks[f"{L['idPrefix']}s-cohort-{z}"]["closing"]; r = stocks[f"{L['idPrefix']}s-repl-{z}"]["closing"]
    by_block[z] = dict(planted=p, cohort_survival=c / p, stocking=(c + r) / p)
    rec("ledger", f"block-{z}-kpi-agrees", tol(c / p, L["results"]["blocks"][z]["cohort_survival"]))
goal = [dict(id="KPI-1", description="cohort survival >= 0.90 (primary)", value=kpi["cohort_survival"], status="pass" if kpi["cohort_survival"] >= 0.90 else "fail"),
        dict(id="KPI-2", description="live stocking incl. replacements >= 0.90 (secondary)", value=kpi["stocking"], status="pass" if kpi["stocking"] >= 0.90 else "fail")]
design_fail = [c for c in L["checks"] if c["status"] == "fail"]
design_untested = [c for c in L["checks"] if c["status"] == "untested"]

failed = [r for r in results if r["status"] == "fail"]
report = dict(
    scope="Local checks on exported files. Not validated with the official DTDL parser and not imported into Azure Digital Twins.",
    counts=dict(twins=len(twins), assets=len(assets), onSite=len(onsite), offSite=len(offsite), relationships=len(rels), stocks=len(stocks), flows=len(flows), boundaryExchanges=len(exch)),
    exportAndBalanceChecks=dict(total=len(results), passed=len(results) - len(failed), failed=[f["id"] for f in failed]),
    offSiteAssetsNotBalanced=offsite, balances=balances, goalFromExport=dict(kpi=kpi, byBlock=by_block, verdict=goal),
    designChecksFromLedger=dict(passed=sum(1 for c in L["checks"] if c["status"] == "pass"), failed=[dict(id=c["id"], value=c["value"], limit=c["limit"]) for c in design_fail],
                                untested=[c["id"] for c in design_untested]),
    results=results)
json.dump(report, open(os.path.join(HERE, "check_report.json"), "w"), indent=1)

print(f"export/ledger/balance checks: {len(results) - len(failed)}/{len(results)} pass")
for f in failed:
    print("  FAIL", f["group"], f["id"], f["detail"])
print(f"balances checked: {len(balances)} ({sum(1 for b in balances if b['status'] == 'pass')} pass); off-site sources/sinks not balanced: {', '.join(offsite)}")
for g in goal:
    print(f"goal {g['id']}: {g['value']:.4f} -> {g['status']}  ({g['description']})")
print("design checks failed:", ", ".join(f"{c['id']}={c['value']}" for c in design_fail) or "none")
print("design checks untested:", ", ".join(c["id"] for c in design_untested) or "none")
sys.exit(1 if failed else 0)
