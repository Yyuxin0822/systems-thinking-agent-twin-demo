#!/usr/bin/env python3
"""Independent local checks of graph.json against model.json and ledger.json.

Does not import design.py. Structure checks follow the skill's export guide;
balances are recomputed from the graph values. These are local checks only:
no official DTDL parser was run and nothing was imported into Azure Digital Twins.
Run:  python3 calc/check_export.py   (exit code 1 if any check fails)
"""
import json, math, os, sys
from collections import defaultdict
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = json.load(open(os.path.join(D, "graph.json"))); M = json.load(open(os.path.join(D, "model.json"))); L = json.load(open(os.path.join(D, "ledger.json")))
res = []
def ok(name, cond, detail=""):
    res.append((name, bool(cond), detail))

# --- envelope and models
ok("envelope keys", set(G) == {"digitalTwinsFileInfo", "digitalTwinsModels", "digitalTwinsGraph"} and G["digitalTwinsFileInfo"] == {"fileVersion": "1.0.0"})
ok("models embedded equal bundled model.json", G["digitalTwinsModels"] == M)
ids = {m["@id"]: m for m in M}
def contents(mid):
    m = ids[mid]; c = list(m.get("contents", []))
    if "extends" in m: c += contents(m["extends"])
    return c
def is_twin(mid): return mid == "dtmi:com:example:Twin;2" or ids[mid].get("extends") == "dtmi:com:example:Twin;2"
def finite(x):
    if isinstance(x, float): return math.isfinite(x)
    if isinstance(x, dict): return all(finite(v) for v in x.values())
    if isinstance(x, list): return all(finite(v) for v in x)
    return True
ok("all numbers finite", finite(G) and finite(L))
T = G["digitalTwinsGraph"]["digitalTwins"]; R = G["digitalTwinsGraph"]["relationships"]
tw = {t["$dtId"]: t for t in T}
ok("unique twin ids", len(tw) == len(T)); ok("unique relationship ids", len({r["$relationshipId"] for r in R}) == len(R))
pfx = L["meta"]["idPrefix"]
ok("design-specific id prefix on all ids", all(t.startswith(pfx) for t in tw) and all(r["$relationshipId"].startswith(pfx) for r in R))
ok("exact model references", all(t["$metadata"]["$model"] in ids for t in T))
STOCKF = {"quantityName": str, "displayName": str, "opening": (int, float), "closing": (int, float), "unit": str}
FLOWF = {"quantityName": str, "displayName": str, "value": (int, float), "unit": str}
def fields_ok(rec, spec): return set(rec) == set(spec) and all(isinstance(rec[k], v) and not isinstance(rec[k], bool) for k, v in spec.items())
bad = []; stocks = {}; dup = []
bnds = [t for t in T if t["$metadata"]["$model"].endswith("SpatiotemporalBoundary;2")]
ok("exactly one boundary", len(bnds) == 1); B = bnds[0]
for t in T:
    props = {c["name"] for c in contents(t["$metadata"]["$model"]) if c["@type"] == "Property"}
    extra = set(t) - props - {"$dtId", "$metadata"}
    if extra: bad.append((t["$dtId"], extra))
    if t is B: continue
    if not all(isinstance(t.get(k), str) and t[k] for k in ("name", "displayName", "system")): bad.append((t["$dtId"], "name/displayName/system"))
    if len(t.get("displayName", "")) > 30: bad.append((t["$dtId"], "displayName > 30"))
    for sid, rec in t.get("stock", {}).items():
        if sid in stocks: dup.append(sid)
        stocks[sid] = (t["$dtId"], rec)
        if not fields_ok(rec, STOCKF) or len(rec["displayName"]) > 30: bad.append((sid, "stock record"))
ok("twin properties declared, typed, labelled <= 30 chars", not bad, str(bad[:3]))
ok("stock ids unique across graph", not dup)
REL = {"spatiallyContains": set(), "boundedBy": set(), "flowsTo": {"name", "system", "flow"},
       "boundaryExchange": {"direction", "system", "quantityName", "displayName", "value", "unit"}}
flows = {}; exch = {}; rbad = []; children = defaultdict(list)
for r in R:
    n = r["$relationshipName"]; s, t = r["$sourceId"], r["$targetId"]
    if n not in REL or s not in tw or t not in tw: rbad.append(r["$relationshipId"]); continue
    if set(r) - {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"} != REL[n]: rbad.append(r["$relationshipId"])
    sm, tm = tw[s]["$metadata"]["$model"], tw[t]["$metadata"]["$model"]
    if n in ("spatiallyContains", "flowsTo") and not (is_twin(sm) and is_twin(tm)): rbad.append(r["$relationshipId"])
    if n == "boundedBy" and not (is_twin(sm) and t == B["$dtId"]): rbad.append(r["$relationshipId"])
    if n == "boundaryExchange":
        if not (s == B["$dtId"] and is_twin(tm) and r["direction"] in ("inflow", "outflow") and r["value"] >= 0 and len(r["displayName"]) <= 30): rbad.append(r["$relationshipId"])
        exch[r["$relationshipId"]] = r
    if n == "spatiallyContains": children[s].append(t)
    if n == "flowsTo":
        if s == t or not r["flow"]: rbad.append(r["$relationshipId"])
        for fid, rec in r["flow"].items():
            if fid in flows or not fields_ok(rec, FLOWF) or rec["value"] < 0 or len(rec["displayName"]) > 30: rbad.append(fid)
            flows[fid] = (s, t, r["system"], rec)
ok("relationship names, endpoints, properties, unique flow ids", not rbad, str(rbad[:3]))
ok("stock and flow ids do not collide", not set(stocks) & set(flows))
# containment: acyclic, single parent
parents = defaultdict(list)
for p, cs in children.items():
    for c in cs: parents[c].append(p)
def desc(n, seen=()):
    out = set()
    for c in children.get(n, []):
        if c in seen: raise ValueError("cycle")
        out |= {c} | desc(c, seen + (n,))
    return out
try: cyc = False; [desc(n) for n in tw]
except ValueError: cyc = True
ok("containment acyclic and single-parent", not cyc and all(len(p) == 1 for p in parents.values()))
site = [r["$sourceId"] for r in R if r["$relationshipName"] == "boundedBy"]
ok("one site twin boundedBy the boundary", len(site) == 1)
onsite = desc(site[0]) | {site[0]}
containers = set(children)
ok("no stocks, flows or exchanges on container twins", not any(stocks[s][0] in containers for s in stocks) and not any(f[0] in containers or f[1] in containers for f in flows.values()) and not any(e["$targetId"] in containers for e in exch.values()))
ok("boundary exchanges target on-site assets", all(e["$targetId"] in onsite for e in exch.values()))
ok("boundary stockIds = all on-site stocks", set(B["stockIds"]) == {s for s, (t, _) in stocks.items() if t in onsite} and all(v is True for v in B["stockIds"].values()))
ok("boundary flowIds = all flows with an end on site", set(B["flowIds"]) == {f for f, (s, t, _, _) in flows.items() if s in onsite or t in onsite} and all(v is True for v in B["flowIds"].values()))
bsd = B["boundarySystemDefinition"]
ok("one boundarySystemDefinition entry, for the requested system 'habitat'", list(bsd) == ["habitat"] and set(bsd["habitat"]) == {"flowUnit", "stockUnit", "flowToStockFactor"})
ok("boundary properties", isinstance(B["spaceExtent"], str) and B["period"] == L["meta"]["period"] and B["isEnvironment"] is True)
# --- units per system
units = dict(L["systemUnits"]); units.update({k: v for k, v in L["requestedSystem"].items()}); units["habitat"] = {**bsd["habitat"]}
ub = [f for f, (s, t, sysn, rec) in flows.items() if rec["unit"] != units[sysn]["flowUnit"]] + [e for e, r in exch.items() if r["unit"] != units[r["system"]]["flowUnit"]] \
     + [s for s, (t, rec) in stocks.items() if rec["unit"] != units[L["stocks"][s]["system"]]["stockUnit"]]
ok("one flow unit and one stock unit per system", not ub, str(ub[:3]))
# --- ledger agreement
la = (set(L["stocks"]) == set(stocks) and set(L["flows"]) == set(flows) and set(L["exchanges"]) == set(exch)
      and all(L["stocks"][s]["opening"] == r["opening"] and L["stocks"][s]["closing"] == r["closing"] and L["stocks"][s]["twin"] == t for s, (t, r) in stocks.items())
      and all(L["flows"][f]["value"] == r["value"] and L["flows"][f]["source"] == s and L["flows"][f]["target"] == t and L["flows"][f]["system"] == sy for f, (s, t, sy, r) in flows.items())
      and all(L["exchanges"][e]["value"] == r["value"] and L["exchanges"][e]["direction"] == r["direction"] for e, r in exch.items()))
ok("ledger values agree with graph values", la)
ok("every on-site asset twin (non-container) has at least one stock, flow or exchange",
   all(any(stocks[s][0] == t for s in stocks) or any(t in f[:2] for f in flows.values()) or any(e["$targetId"] == t for e in exch.values()) for t in onsite - containers))
# --- balances recomputed from the graph
declared_incomplete = {(b["twin"], b["system"]) for b in L["balances"]["perAsset"] if b["status"] == "incomplete"}
fails = []; n = 0; tot = defaultdict(lambda: [0.0, 0.0, 0.0])
for t in sorted(onsite - containers):
    i, o, d = defaultdict(float), defaultdict(float), defaultdict(float)
    for s, (tt, rec) in stocks.items():
        if tt == t: d[L["stocks"][s]["system"]] += rec["closing"] - rec["opening"]
    for f, (s, tt, sy, rec) in flows.items():
        if tt == t: i[sy] += rec["value"]
        if s == t: o[sy] += rec["value"]
    for e in exch.values():
        if e["$targetId"] == t: (i if e["direction"] == "inflow" else o)[e["system"]] += e["value"]
    for sy in set(i) | set(o) | set(d):
        n += 1; resid = units[sy]["flowToStockFactor"]*(i[sy] - o[sy]) - d[sy]; tot[sy][2] += d[sy]
        if abs(resid) > max(0.05, 1e-6*max(i[sy], o[sy], abs(d[sy]))) and (t, sy) not in declared_incomplete: fails.append((t, sy, round(resid, 3)))
ok(f"per-asset balances from graph values ({n} asset-system pairs, {len(declared_incomplete)} declared incomplete)", not fails, str(fails[:4]))
for f, (s, t, sy, rec) in flows.items():
    if (s in onsite) != (t in onsite): tot[sy][0 if t in onsite else 1] += rec["value"]
for e in exch.values(): tot[e["system"]][0 if e["direction"] == "inflow" else 1] += e["value"]
inc_sys = {sy for _, sy in declared_incomplete}
bf = [(sy, round(i - o - d, 3)) for sy, (i, o, d) in tot.items() if abs(i - o - d) > max(0.05, 1e-6*max(i, o, abs(d))) and sy not in inc_sys]
ok(f"boundary balances from graph values ({len(tot)} systems, incomplete: {sorted(inc_sys)})", not bf, str(bf))
area = sum(rec["closing"] for s, (t, rec) in stocks.items() if L["stocks"][s]["system"] == "habitat")
area0 = sum(rec["opening"] for s, (t, rec) in stocks.items() if L["stocks"][s]["system"] == "habitat")
ok("site area conserved: 23,000 m2 opening and closing", abs(area - 23000) < 0.05 and abs(area0 - 23000) < 0.05, f"{area0} -> {area}")
fish = sum(rec["closing"] for s, (t, rec) in stocks.items() if rec["quantityName"].startswith("fish habitat area"))
ok("GOAL: fish habitat area at close >= 1,780 m2", fish >= 1780, f"{fish} m2")
g1 = [c for c in L["checks"] if c["id"] == "G1"][0]
ok("ledger goal value equals graph value", abs(g1["value"] - fish) < 0.05)
sp = L["subPeriodRecords"]["iceSeasonOxygenBudget"]
ok("ice-season oxygen budget closes (ledger sub-period record)", abs(sp["balanceResidual_kg"]) < 1e-3 and abs(sp["withAeration"]["opening"] + sp["withAeration"]["lake_import"] + sp["withAeration"]["aeration"] - sp["withAeration"]["export"] - sp["withAeration"]["demand"] - sp["withAeration"]["closing"]) < 0.02)
ok("unresolved quantities and schema limitations recorded", len(L["unresolved"]) > 0 and len(L["schemaLimitations"]) > 0)
ok("design checks in ledger: final-design failures", not [c for c in L["checks"] if c["status"] == "fail" and c["id"] not in ("P3a", "P3c")], "P3a and P3c are superseded iterations")
w = max(len(r[0]) for r in res)
for name, good, detail in res: print(("PASS" if good else "FAIL"), name.ljust(w), detail)
print(f"{sum(r[1] for r in res)}/{len(res)} local checks passed; twins {len(T)}, relationships {len(R)}, stocks {len(stocks)}, flows {len(flows)}, exchanges {len(exch)}")
sys.exit(0 if all(r[1] for r in res) else 1)
