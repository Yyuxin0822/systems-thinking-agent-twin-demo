"""Independent checks on the exported files (graph.json, ledger.json, results.json, model.json).
Run: python3 check.py   -> prints the report and writes checks.txt.
These are local checks only: no official DTDL parser was run and nothing was imported into Azure."""
import json, math, os, sys
from collections import defaultdict

H = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(H, "graph.json")))
L = json.load(open(os.path.join(H, "ledger.json")))
R = json.load(open(os.path.join(H, "results.json")))
M = json.load(open(os.path.join(H, "model.json")))
out, fails, incomplete = [], 0, 0


def rep(ok, text, kind="CHECK"):
    global fails, incomplete
    tag = "PASS" if ok is True else ("FAIL" if ok is False else "INCOMPLETE")
    fails += ok is False
    incomplete += ok is None
    out.append(f"[{tag}] {text}")


def finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


out.append("== A. Export structure (local checks, not an Azure import) ==")
rep(set(G) == {"digitalTwinsFileInfo", "digitalTwinsModels", "digitalTwinsGraph"}
    and G["digitalTwinsFileInfo"] == {"fileVersion": "1.0.0"}, "Explorer envelope and fileVersion 1.0.0")
rep(G["digitalTwinsModels"] == M, "digitalTwinsModels equals the bundled model.json (5 interfaces, unchanged)")
ids = {m["@id"] for m in M}
tw = {t["$dtId"]: t for t in G["digitalTwinsGraph"]["digitalTwins"]}
rels = G["digitalTwinsGraph"]["relationships"]
rep(len(tw) == len(G["digitalTwinsGraph"]["digitalTwins"]), f"twin IDs unique ({len(tw)} twins incl. boundary)")
rep(len({r["$relationshipId"] for r in rels}) == len(rels), f"relationship IDs unique ({len(rels)})")
rep(all(t["$metadata"]["$model"] in ids for t in tw.values()), "every twin references an exact model ID in model.json")
B = [t for t in tw.values() if t["$metadata"]["$model"].endswith("SpatiotemporalBoundary;2")]
rep(len(B) == 1 and B[0]["isEnvironment"] is True and isinstance(B[0]["spaceExtent"], str)
    and isinstance(B[0]["period"], str), "exactly one SpatiotemporalBoundary with spaceExtent, period, isEnvironment=true")
B = B[0]
assets = {k: v for k, v in tw.items() if v is not B}
TW_PROPS = {"$dtId", "$metadata", "name", "displayName", "system", "stock"}
ok = all(set(t) <= TW_PROPS and all(isinstance(t.get(p), str) for p in ("name", "displayName", "system"))
         for t in assets.values())
rep(ok, "asset twins carry only declared properties (name, displayName, system, stock) with string types")
rep(all(len(t["displayName"]) <= 30 for t in assets.values()), "twin displayName <= 30 characters")
SF = {"quantityName": str, "displayName": str, "opening": float, "closing": float, "unit": str}
FF = {"quantityName": str, "displayName": str, "value": float, "unit": str}


def rec_ok(rec, spec):
    return set(rec) == set(spec) and all(
        (finite(rec[k]) if tp is float else isinstance(rec[k], str) and rec[k] != "") for k, tp in spec.items())


stocks, flows = {}, {}
ok = True
for tid, t in assets.items():
    for sid, s in t.get("stock", {}).items():
        ok &= rec_ok(s, SF) and sid not in stocks and len(s["displayName"]) <= 30 and s["opening"] >= 0 and s["closing"] >= 0
        stocks[sid] = dict(s, twin=tid)
rep(ok, f"stock map entries complete, finite, non-negative, unique IDs ({len(stocks)} stocks)")
names = {"spatiallyContains", "flowsTo", "boundedBy", "boundaryExchange"}
rep(all(r["$relationshipName"] in names for r in rels), "relationship names are those declared in the model")
ok, okx, exch, contain = True, True, [], []
for r in rels:
    n, s, d = r["$relationshipName"], r["$sourceId"], r["$targetId"]
    if n == "flowsTo":
        ok &= s in assets and d in assets and s != d and set(r) == {"$relationshipId", "$sourceId", "$targetId",
                                                                 "$relationshipName", "name", "system", "flow"}
        ok &= isinstance(r["name"], str) and isinstance(r["system"], str) and len(r["flow"]) > 0
        for fid, f in r["flow"].items():
            ok &= rec_ok(f, FF) and fid not in flows and fid not in stocks and f["value"] >= 0 and len(f["displayName"]) <= 30
            flows[fid] = dict(f, src=s, dst=d, system=r["system"], rel=r["$relationshipId"])
    elif n == "boundaryExchange":
        okx &= s == B["$dtId"] and d in assets and r["direction"] in ("inflow", "outflow") and finite(r["value"]) \
            and r["value"] >= 0 and all(isinstance(r[k], str) and r[k] for k in ("system", "quantityName", "displayName", "unit")) \
            and len(r["displayName"]) <= 30 and set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName",
                                                         "direction", "system", "quantityName", "displayName", "value", "unit"}
        exch.append(r)
    elif n == "spatiallyContains":
        okx &= s in assets and d in assets and set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"}
        contain.append((s, d))
rep(ok, f"flowsTo relationships: endpoints are asset twins, flow map entries complete, finite, >=0, unique IDs ({len(flows)} flows)")
rep(okx, f"boundaryExchange ({len(exch)}) run from the boundary to an asset with direction, value >= 0; containment endpoints valid")
bb = [r for r in rels if r["$relationshipName"] == "boundedBy"]
site = bb[0]["$sourceId"] if bb else None
rep(len(bb) == 1 and bb[0]["$targetId"] == B["$dtId"] and site in assets, "one boundedBy link from the site twin to the boundary")
# containment: tree, no cycles; on-site = descendants of the site twin
par = {}
ok = True
for p, c in contain:
    ok &= c not in par
    par[c] = p
def root(x, seen=()):
    return None if x in seen else (x if x not in par else root(par[x], seen + (x,)))
ok &= all(root(x) is not None for x in assets)
rep(ok, "containment is a forest: one parent at most, no cycles")
onsite = {x for x in assets if root(x) == site}
rep(all(L["twins"][x]["insideBoundary"] == (x in onsite) for x in assets),
    f"on-site assets are exactly those contained by the site twin ({len(onsite) - 1} on-site assets, {len(assets) - len(onsite)} off-site)")
rep(not assets[site].get("stock") and not any(site in (f["src"], f["dst"]) for f in flows.values())
    and not any(x["$targetId"] == site for x in exch), "no stocks, flows or exchanges are attached to the site container twin")
rep(all(x["$targetId"] in onsite for x in exch), "boundary exchanges attach to on-site assets only")
exp_s = {s for s, v in stocks.items() if v["twin"] in onsite}
exp_f = {f for f, v in flows.items() if v["src"] in onsite or v["dst"] in onsite}
rep(set(B["stockIds"]) == exp_s and all(v is True for v in B["stockIds"].values()),
    f"boundary stockIds = every stock inside the boundary ({len(exp_s)})")
rep(set(B["flowIds"]) == exp_f and all(v is True for v in B["flowIds"].values()),
    f"boundary flowIds = every flow with at least one end inside ({len(exp_f)})")
req = L["requestedSystems"]
rep(B["boundarySystemDefinition"] == req and set(req) == set(R["requestedSystems"]) and all(
    set(v) == {"flowUnit", "stockUnit", "flowToStockFactor"} and finite(v["flowToStockFactor"]) for v in req.values()),
    f"boundarySystemDefinition has one entry per requested system: {sorted(req)}")
units = dict(req, **L["systemUnits"])
ok = all(f["system"] in units and f["unit"] == units[f["system"]]["flowUnit"] for f in flows.values()) and \
    all(x["system"] in units and x["unit"] == units[x["system"]]["flowUnit"] for x in exch) and \
    all(L["stocks"][s]["system"] in units and v["unit"] == units[L["stocks"][s]["system"]]["stockUnit"] for s, v in stocks.items())
rep(ok, "one flow unit and one stock unit per system; every quantity uses its system's unit")
rep(all(t["system"] in units or t["system"] == "integrated" for t in assets.values()), "every twin's system has a unit definition")

out.append("== B. Ledger agreement ==")
ok = set(L["stocks"]) == set(stocks) and all(
    L["stocks"][s]["opening"] == v["opening"] and L["stocks"][s]["closing"] == v["closing"] and L["stocks"][s]["twin"] == v["twin"]
    for s, v in stocks.items())
rep(ok, "every graph stock has a ledger record with the same twin, opening and closing")
ok = set(L["flows"]) == set(flows) and all(
    L["flows"][f]["value"] == v["value"] and L["flows"][f]["source"] == v["src"] and L["flows"][f]["target"] == v["dst"]
    for f, v in flows.items())
rep(ok, "every graph flow has a ledger record with the same endpoints and value")
ex = {x["$relationshipId"]: x for x in exch}
rep(set(L["boundaryExchanges"]) == set(ex) and all(L["boundaryExchanges"][k]["value"] == v["value"] for k, v in ex.items()),
    "every boundary exchange has a ledger record with the same value")
allrec = list(L["stocks"].values()) + list(L["flows"].values()) + list(L["boundaryExchanges"].values())
rep(all(r.get("basis") in ("calculated", "assumption", "evidence", "closure") and r.get("method") and r.get("timeBasis")
        for r in allrec), "every ledger record states basis, method and time basis")
rep(all(set(u) >= {"id", "asset", "direction", "system", "quantity", "unit", "reason"} for u in L["unresolved"]),
    f"unresolved quantities are recorded with id, asset, direction, system, quantity, unit, reason ({len(L['unresolved'])})")

out.append("== C. Balances: inflows - outflows = change in stock, per asset and per system ==")
bal = defaultdict(lambda: [0.0, 0.0, 0.0])
for f in flows.values():
    bal[(f["dst"], f["system"])][0] += f["value"]
    bal[(f["src"], f["system"])][1] += f["value"]
for x in exch:
    bal[(x["$targetId"], x["system"])][0 if x["direction"] == "inflow" else 1] += x["value"]
for s, v in stocks.items():
    sy = L["stocks"][s]["system"]
    bal[(v["twin"], sy)][2] += (v["closing"] - v["opening"]) / units[sy]["flowToStockFactor"]
open_bal = set(tuple(x) for x in L["notes"].get("openBalances", []))
for (t, sy) in sorted(bal):
    i, o, ds = bal[(t, sy)]
    u = units[sy]["flowUnit"]
    resid = i - o - ds
    tol = 1e-4 + 1e-6 * max(i, o)
    line = f"{t} [{sy}] in {i:.3f} - out {o:.3f} - dStock {ds:.3f} = {resid:.4f} {u}"
    if t not in onsite:
        out.append(f"[INFO] off-site, outside the boundary, not balanced: {line}")
    elif (t, sy) in open_bal:
        rep(None, "declared incomplete (unresolved terms): " + line)
    else:
        rep(abs(resid) <= tol, line)
for sy in sorted(units):
    i = sum(f["value"] for f in flows.values() if f["system"] == sy and f["dst"] in onsite and f["src"] not in onsite) + \
        sum(x["value"] for x in exch if x["system"] == sy and x["direction"] == "inflow")
    o = sum(f["value"] for f in flows.values() if f["system"] == sy and f["src"] in onsite and f["dst"] not in onsite) + \
        sum(x["value"] for x in exch if x["system"] == sy and x["direction"] == "outflow")
    ds = sum((v["closing"] - v["opening"]) / units[sy]["flowToStockFactor"] for s, v in stocks.items()
             if L["stocks"][s]["system"] == sy and v["twin"] in onsite)
    line = f"BOUNDARY [{sy}] in {i:.3f} - out {o:.3f} - dStock {ds:.3f} = {i - o - ds:.4f} {units[sy]['flowUnit']}"
    if any(b[1] == sy for b in open_bal):
        rep(None, "declared incomplete (unresolved terms): " + line)
    else:
        rep(abs(i - o - ds) <= 1e-3 + 1e-6 * max(i, o), line)

out.append("== D. Goals and KPIs recomputed from graph.json values ==")
val = {k: v["value"] for k, v in flows.items()}
val.update({k: v["value"] for k, v in ex.items()})
val.update({k + ":closing": v["closing"] for k, v in stocks.items()})
val.update({k + ":opening": v["opening"] for k, v in stocks.items()})
OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, "==": lambda a, b: abs(a - b) <= 1e-6}
for k in L["kpis"]:
    if "num" in k:
        num = sum(val[i] for i in k["num"]) - sum(val[i] for i in k.get("numMinus", []))
        den = (sum(val[i] for i in k.get("den", [])) + k.get("denConst", 0.0)) if (k.get("den") or k.get("denConst")) else 1.0
        v = num / den
        agree = abs(v - k["reported"]) <= 1e-4 * max(1, abs(v))
        rep(agree, f"{k['id']} exported values reproduce the reported figure ({v:.4f} vs {k['reported']:.4f})")
    else:
        v = k["reported"]
    src = "from graph" if "num" in k else "from build.py calculation (results.json)"
    if k.get("op"):
        ok = OPS[k["op"]](v, k["target"])
        rep(ok, f"{k['id']} {k['name']}: {v:.4g} {k.get('unit', '')} {k['op']} {k['target']} [{k['kind']}; {src}]")
    else:
        out.append(f"[INFO] {k['id']} {k['name']}: {v:.4g} {k.get('unit', '')} [{k['kind']}; {src}]")
for c in R.get("modelChecks", []):
    rep(c["pass"], f"{c['id']} {c['text']} [{c.get('kind', 'model check')}; from build.py calculation]")
for c in R.get("untested", []):
    out.append(f"[UNTESTED] {c}")

out.append(f"== Summary: {sum(l.startswith('[PASS]') for l in out)} pass, {fails} fail, {incomplete} incomplete, "
           f"{sum(l.startswith('[UNTESTED]') for l in out)} untested ==")
txt = "\n".join(out) + "\n"
open(os.path.join(H, "checks.txt"), "w").write(txt)
print(txt)
sys.exit(1 if fails else 0)
