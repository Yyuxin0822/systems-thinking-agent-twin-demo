"""Environmental metabolism modelling helper.

Builds a stock-and-flow twin graph, checks balances per asset and per boundary,
exports Azure Digital Twins Explorer files (model.json, graph.json), a ledger,
a calculation log, figures, a README and design-report.pdf.
"""
import json, math, os, subprocess, collections

MODEL_IDS = {
    "Input": "dtmi:com:example:InputTwin;2",
    "Process": "dtmi:com:example:ProcessTwin;2",
    "Output": "dtmi:com:example:OutputTwin;2",
    "Boundary": "dtmi:com:example:SpatiotemporalBoundary;2",
}
SYS_COLOR = {"energy": "#c2410c", "water": "#1d4ed8", "waste": "#4d7c0f",
             "nitrogen": "#7e22ce", "phosphorus": "#be185d"}


def fmt(v):
    if abs(v) >= 100:
        return f"{v:,.0f}"
    if abs(v) >= 1:
        return f"{v:,.1f}"
    return f"{v:.3g}"


class Model:
    def __init__(self, prefix, title, space, period, requested, support=None,
                 assets=None, single_system=None, roles=None):
        self.prefix, self.title, self.space, self.period = prefix, title, space, period
        self.requested = requested            # {system: (flowUnit, stockUnit, factor)}
        self.support = support or {}
        self.assets = assets or {}
        self.single = single_system
        self.roles = roles or {}
        self.twins = collections.OrderedDict()
        self.stocks, self.flows, self.exch, self.offsite = [], [], [], []
        self.unres, self.kpis, self.checks, self.calcs = [], [], [], []
        self.terminals, self.assumptions, self.limits = {}, [], []
        self.ids = set()
        self.ns = ""   # per-system ID namespace used when several system modules share one graph

    # ---------- construction ----------
    def units(self, system):
        return (self.requested.get(system) or self.support[system])

    def _id(self, kind, x):
        i = f"{self.prefix}-{kind}-{self.ns + '-' if self.ns else ''}{x}"
        assert i not in self.ids, f"duplicate id {i}"
        self.ids.add(i)
        return i

    def t(self, key):
        if key not in self.twins:
            role, name, dname, primary, onsite, parent = self.assets[key]
            role = self.roles.get(key, role)
            assert len(dname) <= 30, dname
            if parent:
                self.t(parent)
            self.twins[key] = dict(key=key, id=f"{self.prefix}-{key}", role=role, name=name,
                                   displayName=dname, system=self.single or primary,
                                   onsite=onsite, parent=parent)
        return self.twins[key]

    def c(self, name, value, unit, how):
        assert math.isfinite(value), name
        self.calcs.append((name, value, unit, how))
        return value

    def flow(self, src, dst, fid, qname, dname, value, system, basis):
        assert math.isfinite(value) and value >= 0, (fid, value)
        if value == 0:
            self.calcs.append((f"Flow {fid} omitted", 0.0, self.units(system)[0], "computed as zero; not exported"))
            return
        assert len(dname) <= 30, dname
        self.t(src); self.t(dst)
        self.flows.append(dict(id=self._id("f", fid), src=src, dst=dst, quantityName=qname,
                               displayName=dname, value=float(value), unit=self.units(system)[0],
                               system=system, basis=basis))

    def route(self, chain, fid, qname, dname, value, system, basis):
        """Same quantity passed along a chain of assets."""
        for i, (a, b) in enumerate(zip(chain, chain[1:])):
            self.flow(a, b, fid if len(chain) == 2 else f"{fid}-{i+1}", qname, dname, value, system, basis)

    def ex(self, twin, xid, direction, qname, dname, value, system, basis):
        assert direction in ("inflow", "outflow") and math.isfinite(value) and value >= 0
        if value == 0:
            return
        assert len(dname) <= 30, dname
        tw = self.t(twin)
        assert tw["onsite"], f"boundaryExchange only for on-site assets: {twin}"
        self.exch.append(dict(id=self._id("x", xid), twin=twin, direction=direction, quantityName=qname,
                              displayName=dname, value=float(value), unit=self.units(system)[0],
                              system=system, basis=basis))

    def off(self, twin, oid, direction, qname, value, system, basis):
        """Ledger-only record for an off-site asset's transfer with no asset at the other end
        (schema limitation: boundaryExchange only reaches on-site assets)."""
        if value == 0:
            return
        tw = self.t(twin)
        assert not tw["onsite"]
        self.offsite.append(dict(id=self._id("o", oid), twin=twin, direction=direction, quantityName=qname,
                                 value=float(value), unit=self.units(system)[0], system=system, basis=basis))

    def stock(self, twin, sid, qname, dname, opening, closing, system, capacity, basis):
        assert len(dname) <= 30, dname
        self.t(twin)
        self.stocks.append(dict(id=self._id("s", sid), twin=twin, quantityName=qname, displayName=dname,
                                opening=float(opening), closing=float(closing), unit=self.units(system)[1],
                                system=system, capacity=capacity, basis=basis))

    def terminal(self, twin, system, reason):
        self.terminals[(twin, system)] = reason

    def unresolved(self, uid, asset, direction, system, quantity, unit, reason):
        self.unres.append(dict(id=self._id("u", uid), asset=self.t(asset)["id"], direction=direction,
                               system=system, quantity=quantity, unit=unit, reason=reason))

    def kpi(self, name, value, op, target, unit, note=""):
        ok = {"<=": value <= target + 1e-9, ">=": value >= target - 1e-9, "==": abs(value - target) < 1e-6}[op]
        self.kpis.append(dict(name=name, value=value, op=op, target=target, unit=unit, passed=ok, note=note))
        return ok

    def check(self, name, passed, detail, kind="calculated"):
        self.checks.append(dict(name=name, status=("pass" if passed else "FAIL") if passed is not None else "untested",
                                detail=detail, kind=kind))

    def assume(self, text):
        self.assumptions.append(text)

    def limit(self, text):
        self.limits.append(text)

    # ---------- balances ----------
    def balances(self, flows=None, exch=None, offsite=None, stocks=None):
        flows = self.flows if flows is None else flows
        exch = self.exch if exch is None else exch
        offsite = self.offsite if offsite is None else offsite
        stocks = self.stocks if stocks is None else stocks
        acc = collections.OrderedDict()

        def a(twin, system):
            return acc.setdefault((twin, system), dict(inn=0.0, out=0.0, dstock=0.0))
        for f in flows:
            a(f["src"], f["system"])["out"] += f["value"]
            a(f["dst"], f["system"])["inn"] += f["value"]
        for x in list(exch) + list(offsite):
            a(x["twin"], x["system"])["inn" if x["direction"] == "inflow" else "out"] += x["value"]
        for s in stocks:
            a(s["twin"], s["system"])["dstock"] += (s["closing"] - s["opening"]) / self.units(s["system"])[2]
        rows = []
        for (twin, system), v in acc.items():
            res = v["inn"] - v["out"] - v["dstock"]
            if (twin, system) in self.terminals:
                status = "terminal"
            else:
                status = "balanced" if abs(res) <= 1e-6 * max(1.0, v["inn"], v["out"]) else "UNBALANCED"
            rows.append(dict(twin=twin, system=system, inflow=v["inn"], outflow=v["out"], stockChange=v["dstock"],
                             residual=res, status=status, unit=self.units(system)[0],
                             note=self.terminals.get((twin, system), "")))
        return rows

    def boundary_balance(self):
        rows = []
        for system in list(self.requested) + list(self.support):
            inn = out = ds = 0.0
            for f in self.flows:
                if f["system"] != system:
                    continue
                so, do = self.twins[f["src"]]["onsite"], self.twins[f["dst"]]["onsite"]
                if do and not so:
                    inn += f["value"]
                if so and not do:
                    out += f["value"]
            for x in self.exch:
                if x["system"] == system:
                    if x["direction"] == "inflow":
                        inn += x["value"]
                    else:
                        out += x["value"]
            for s in self.stocks:
                if s["system"] == system and self.twins[s["twin"]]["onsite"]:
                    ds += (s["closing"] - s["opening"]) / self.units(system)[2]
            res = inn - out - ds
            rows.append(dict(system=system, inflow=inn, outflow=out, stockChange=ds, residual=res,
                             unit=self.units(system)[0],
                             status="balanced" if abs(res) <= 1e-6 * max(1.0, inn, out) else "UNBALANCED"))
        return rows

    # ---------- export ----------
    def graph(self, model_defs):
        tw, rel = [], []
        bid = f"{self.prefix}-boundary"
        onsite_stock = {s["id"]: True for s in self.stocks if self.twins[s["twin"]]["onsite"]}
        inflow = {f["id"]: True for f in self.flows
                  if self.twins[f["src"]]["onsite"] or self.twins[f["dst"]]["onsite"]}
        tw.append({"$dtId": bid, "$metadata": {"$model": MODEL_IDS["Boundary"]},
                   "spaceExtent": self.space, "period": self.period, "isEnvironment": True,
                   "stockIds": onsite_stock, "flowIds": inflow,
                   "boundarySystemDefinition": {k: {"flowUnit": v[0], "stockUnit": v[1], "flowToStockFactor": float(v[2])}
                                                for k, v in self.requested.items()}})
        for t in self.twins.values():
            d = {"$dtId": t["id"], "$metadata": {"$model": MODEL_IDS[t["role"]]},
                 "name": t["name"], "displayName": t["displayName"], "system": t["system"]}
            st = {s["id"]: {k: s[k] for k in ("quantityName", "displayName", "opening", "closing", "unit")}
                  for s in self.stocks if s["twin"] == t["key"]}
            if st:
                d["stock"] = st
            tw.append(d)
            if t["parent"]:
                rel.append({"$relationshipId": f"{self.prefix}-contains-{t['key']}",
                            "$sourceId": self.twins[t["parent"]]["id"], "$targetId": t["id"],
                            "$relationshipName": "spatiallyContains"})
        rel.append({"$relationshipId": f"{self.prefix}-boundedBy-site", "$sourceId": self.twins["site"]["id"],
                    "$targetId": bid, "$relationshipName": "boundedBy"})
        groups = collections.OrderedDict()
        for f in self.flows:
            groups.setdefault((f["src"], f["dst"], f["system"]), []).append(f)
        for (s, d, system), fl in groups.items():
            rel.append({"$relationshipId": f"{self.prefix}-flow-{s}-{d}-{system}",
                        "$sourceId": self.twins[s]["id"], "$targetId": self.twins[d]["id"],
                        "$relationshipName": "flowsTo",
                        "name": f"{system} flow from {self.twins[s]['displayName']} to {self.twins[d]['displayName']}",
                        "system": system,
                        "flow": {f["id"]: {k: f[k] for k in ("quantityName", "displayName", "value", "unit")} for f in fl}})
        for x in self.exch:
            rel.append({"$relationshipId": x["id"], "$sourceId": bid, "$targetId": self.twins[x["twin"]]["id"],
                        "$relationshipName": "boundaryExchange",
                        **{k: x[k] for k in ("direction", "system", "quantityName", "displayName", "value", "unit")}})
        return {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": model_defs,
                "digitalTwinsGraph": {"digitalTwins": tw, "relationships": rel}}

    def ledger(self):
        tid = lambda k: self.twins[k]["id"]
        ons = lambda k: self.twins[k]["onsite"]
        return {
            "design": self.title, "boundaryId": f"{self.prefix}-boundary", "spaceExtent": self.space,
            "period": self.period,
            "timing": "All flows and exchanges are annual totals over the period; stock opening is at period start, closing at period end.",
            "requestedSystems": {k: {"flowUnit": v[0], "stockUnit": v[1], "flowToStockFactor": v[2]} for k, v in self.requested.items()},
            "systemUnits": {k: {"flowUnit": v[0], "stockUnit": v[1], "flowToStockFactor": v[2]} for k, v in self.support.items()},
            "twins": [{"id": t["id"], "role": t["role"], "name": t["name"], "system": t["system"],
                       "location": "on-site" if t["onsite"] else "off-site",
                       "containedBy": self.twins[t["parent"]]["id"] if t["parent"] else None} for t in self.twins.values()],
            "stocks": [{"id": s["id"], "twin": tid(s["twin"]), "system": s["system"], "quantityName": s["quantityName"],
                        "opening": s["opening"], "closing": s["closing"], "unit": s["unit"], "capacity": s["capacity"],
                        "inBoundary": ons(s["twin"]), "basis": s["basis"]} for s in self.stocks],
            "flows": [{"id": f["id"], "source": tid(f["src"]), "target": tid(f["dst"]), "system": f["system"],
                       "quantityName": f["quantityName"], "value": f["value"], "unit": f["unit"],
                       "inBoundary": ons(f["src"]) or ons(f["dst"]), "basis": f["basis"]} for f in self.flows],
            "boundaryExchanges": [{"id": x["id"], "twin": tid(x["twin"]), "direction": x["direction"], "system": x["system"],
                                   "quantityName": x["quantityName"], "value": x["value"], "unit": x["unit"],
                                   "basis": x["basis"]} for x in self.exch],
            "offsiteAssetRecords": {
                "schemaLimitation": "boundaryExchange only links the boundary to on-site assets, so losses and "
                                    "external inputs of off-site process assets cannot be held in graph.json. They are "
                                    "kept here as linked structured records and used in the off-site asset balances. "
                                    "Required extension: an 'environmentExchange' relationship usable by off-site twins.",
                "records": [{"id": o["id"], "twin": tid(o["twin"]), "direction": o["direction"], "system": o["system"],
                             "quantityName": o["quantityName"], "value": o["value"], "unit": o["unit"],
                             "basis": o["basis"]} for o in self.offsite]},
            "terminals": [{"twin": tid(k[0]), "system": k[1], "reason": v} for k, v in self.terminals.items()],
            "unresolved": self.unres,
            "assumptions": self.assumptions,
            "schemaLimitations": self.limits,
            "kpis": self.kpis,
            "assetBalances": [{**r, "twin": tid(r["twin"])} for r in self.balances()],
            "boundaryBalances": self.boundary_balance(),
            "checks": self.checks,
        }

    def validate_export(self, outdir):
        """Independent re-read of exported files: structure, references, ledger agreement, balances."""
        g = json.load(open(os.path.join(outdir, "graph.json")))
        L = json.load(open(os.path.join(outdir, "ledger.json")))
        models = {m["@id"] for m in g["digitalTwinsModels"]}
        tw = g["digitalTwinsGraph"]["digitalTwins"]; rel = g["digitalTwinsGraph"]["relationships"]
        ids = [t["$dtId"] for t in tw]
        ok_ids = len(ids) == len(set(ids)) and len({r["$relationshipId"] for r in rel}) == len(rel)
        self.check("Export: unique twin and relationship IDs", ok_ids, f"{len(ids)} twins, {len(rel)} relationships", "export")
        self.check("Export: every twin references a bundled model ID", all(t["$metadata"]["$model"] in models for t in tw),
                   "exact dtmi IDs from model.json", "export")
        self.check("Export: relationship endpoints exist", all(r["$sourceId"] in ids and r["$targetId"] in ids for r in rel),
                   "all $sourceId/$targetId resolve", "export")
        names_ok = all(r["$relationshipName"] in ("spatiallyContains", "boundedBy", "flowsTo", "boundaryExchange") for r in rel)
        self.check("Export: relationship names declared in model", names_ok, "4 declared names only", "export")
        sids, fids, nums, dn = [], [], [], []
        for t in tw:
            dn.append(t.get("displayName", ""))
            for k, s in t.get("stock", {}).items():
                sids.append(k); nums += [s["opening"], s["closing"]]; dn.append(s["displayName"])
                assert set(s) == {"quantityName", "displayName", "opening", "closing", "unit"}
        gflows = {}
        for r in rel:
            if r["$relationshipName"] == "flowsTo":
                for k, f in r["flow"].items():
                    fids.append(k); nums.append(f["value"]); dn.append(f["displayName"]); gflows[k] = (r, f)
                    assert set(f) == {"quantityName", "displayName", "value", "unit"}
            if r["$relationshipName"] == "boundaryExchange":
                nums.append(r["value"]); dn.append(r["displayName"])
        self.check("Export: stock and flow IDs unique across graph", len(set(sids + fids)) == len(sids + fids),
                   f"{len(sids)} stocks, {len(fids)} flows", "export")
        self.check("Export: all numeric values finite and non-negative", all(math.isfinite(n) and n >= 0 for n in nums),
                   f"{len(nums)} values", "export")
        self.check("Export: display names at most 30 characters", all(len(d) <= 30 for d in dn), f"{len(dn)} labels", "export")
        b = [t for t in tw if t["$metadata"]["$model"] == MODEL_IDS["Boundary"]]
        bok = len(b) == 1 and set(b[0]["stockIds"]) <= set(sids) and set(b[0]["flowIds"]) <= set(fids) \
            and set(b[0]["boundarySystemDefinition"]) == set(self.requested)
        self.check("Export: one boundary, valid stock/flow references, one definition per requested system", bok,
                   f"{len(b[0]['stockIds'])} stocks and {len(b[0]['flowIds'])} flows in boundary", "export")
        parent = {r["$targetId"]: r["$sourceId"] for r in rel if r["$relationshipName"] == "spatiallyContains"}
        acyc = True
        for n in parent:
            seen, x = set(), n
            while x in parent:
                if x in seen:
                    acyc = False; break
                seen.add(x); x = parent[x]
        self.check("Export: containment has no cycles", acyc, f"{len(parent)} containment links", "export")
        lf = {f["id"]: f for f in L["flows"]}
        agree = set(lf) == set(gflows) and all(abs(lf[k]["value"] - gflows[k][1]["value"]) < 1e-9 for k in lf)
        ls = {s["id"]: s for s in L["stocks"]}
        gs = {k: s for t in tw for k, s in t.get("stock", {}).items()}
        agree = agree and set(ls) == set(gs) and all(ls[k]["opening"] == gs[k]["opening"] and ls[k]["closing"] == gs[k]["closing"] for k in ls)
        gx = {r["$relationshipId"]: r for r in rel if r["$relationshipName"] == "boundaryExchange"}
        lx = {x["id"]: x for x in L["boundaryExchanges"]}
        agree = agree and set(gx) == set(lx) and all(gx[k]["value"] == lx[k]["value"] for k in gx)
        self.check("Export: ledger values agree with graph values", agree,
                   f"{len(lf)} flows, {len(ls)} stocks, {len(lx)} exchanges compared", "export")
        # balances recomputed from the exported files only
        key = {t["id"]: k for k, t in self.twins.items()}
        fl = [dict(src=key[r["$sourceId"]], dst=key[r["$targetId"]], system=r["system"], value=f["value"]) for r, f in gflows.values()]
        ex = [dict(twin=key[r["$targetId"]], direction=r["direction"], system=r["system"], value=r["value"]) for r in gx.values()]
        of = [dict(twin=key[o["twin"]], direction=o["direction"], system=o["system"], value=o["value"]) for o in L["offsiteAssetRecords"]["records"]]
        st = [dict(twin=key[s["twin"]], system=s["system"], opening=s["opening"], closing=s["closing"]) for s in L["stocks"]]
        rows = self.balances(fl, ex, of, st)
        bad = [r for r in rows if r["status"] == "UNBALANCED"]
        nb = sum(r["status"] == "balanced" for r in rows)
        self.check("Balance: every non-terminal asset closes in every system (recomputed from exported files)", not bad,
                   f"{nb} asset-system balances close; {len(rows)-nb} declared terminals" + (f"; failing: {[(r['twin'], r['system']) for r in bad]}" if bad else ""), "balance")
        bb = self.boundary_balance()
        self.check("Balance: boundary inflow - outflow = on-site stock change, per system",
                   all(r["status"] == "balanced" for r in bb),
                   "; ".join(f"{r['system']}: in {fmt(r['inflow'])}, out {fmt(r['outflow'])}, stock change {fmt(r['stockChange'])} {r['unit']}" for r in bb), "balance")
        self.check("Azure Digital Twins import and official DTDL parser validation", None,
                   "Not performed: no Azure instance or DTDL parser was available in this run. Only the local structural checks above were run.", "export")
        json.dump(self.ledger(), open(os.path.join(outdir, "ledger.json"), "w"), indent=1, ensure_ascii=False)

    def diagram(self, path, systems=None, title=""):
        systems = systems or (list(self.requested) + list(self.support))
        L = ["digraph G {", 'rankdir=LR; splines=true; nodesep=0.25; ranksep=0.9; fontname="DejaVu Sans";',
             'node [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=11];',
             'edge [fontname="DejaVu Sans", fontsize=9];', f'label="{title}"; labelloc=t; fontsize=16;']
        groups = collections.OrderedDict()
        for f in self.flows:
            if f["system"] in systems:
                groups.setdefault((f["src"], f["dst"], f["system"]), []).append(f)
        used = {k for g in groups for k in g[:2]}
        fill = {"Input": "#dbeafe", "Process": "#fef3c7", "Output": "#dcfce7"}
        L.append('subgraph cluster_site { label="On-site (district boundary, 200 ha)"; style=dashed; color="#64748b"; fontsize=12;')
        for k, t in self.twins.items():
            if k in used and t["onsite"]:
                L.append(f'"{k}" [label="{t["displayName"]}", fillcolor="{fill[t["role"]]}"];')
        L.append("}")
        for k, t in self.twins.items():
            if k in used and not t["onsite"]:
                L.append(f'"{k}" [label="{t["displayName"]}\\n(off-site)", fillcolor="{fill[t["role"]]}", style="rounded,filled,dashed"];')
        for (s, d, system), fl in groups.items():
            v = sum(f["value"] for f in fl)
            col = SYS_COLOR.get(system, "#334155")
            pw = 0.8 + 3.2 * min(1.0, v / max(f2["value"] for f2 in self.flows if f2["system"] == system))
            L.append(f'"{s}" -> "{d}" [label="{fmt(v)}", color="{col}", fontcolor="{col}", penwidth={pw:.2f}];')
        L.append("}")
        dot = path[:-4] + ".dot"
        open(dot, "w").write("\n".join(L))
        subprocess.run(["dot", "-Tpng", "-Gdpi=130", dot, "-o", path], check=True)
        os.remove(dot)

    def export(self, outdir, model_json_src):
        os.makedirs(outdir, exist_ok=True)
        defs = json.load(open(model_json_src))
        json.dump(defs, open(os.path.join(outdir, "model.json"), "w"), indent=2)
        json.dump(self.graph(defs), open(os.path.join(outdir, "graph.json"), "w"), indent=1, ensure_ascii=False)
        json.dump(self.ledger(), open(os.path.join(outdir, "ledger.json"), "w"), indent=1, ensure_ascii=False)
        self.validate_export(outdir)

    # ---------- documents ----------
    def calculations_md(self, path, extra=""):
        o = [f"# Calculations: {self.title}", "",
             f"Period: {self.period}. All flows are totals over the period. Generated by `run.py`; values are the same objects written to `graph.json` and `ledger.json`.", "",
             "## Calculation log", "", "| Quantity | Value | Unit | Method / basis |", "|---|---:|---|---|"]
        o += [f"| {n} | {fmt(v)} | {u} | {h} |" for n, v, u, h in self.calcs]
        if extra:
            o += ["", extra]
        o += ["", "## Asset balances (inflow - outflow - stock change)", "",
              "| Asset | System | Inflow | Outflow | Stock change | Residual | Unit | Status |", "|---|---|---:|---:|---:|---:|---|---|"]
        o += [f"| {self.twins[r['twin']]['displayName']} | {r['system']} | {fmt(r['inflow'])} | {fmt(r['outflow'])} | {fmt(r['stockChange'])} | {r['residual']:.2e} | {r['unit']} | {r['status']} |" for r in self.balances()]
        o += ["", "## Boundary balances", "", "| System | Inflow | Outflow | On-site stock change | Residual | Unit | Status |", "|---|---:|---:|---:|---:|---|---|"]
        o += [f"| {r['system']} | {fmt(r['inflow'])} | {fmt(r['outflow'])} | {fmt(r['stockChange'])} | {r['residual']:.2e} | {r['unit']} | {r['status']} |" for r in self.boundary_balance()]
        o += ["", "## KPIs", "", "| KPI | Value | Target | Unit | Result | Note |", "|---|---:|---|---|---|---|"]
        o += [f"| {k['name']} | {fmt(k['value'])} | {k['op']} {fmt(k['target'])} | {k['unit']} | {'pass' if k['passed'] else 'FAIL'} | {k['note']} |" for k in self.kpis]
        o += ["", "## Checks", "", "| Check | Status | Detail |", "|---|---|---|"]
        o += [f"| {c['name']} | {c['status']} | {c['detail']} |" for c in self.checks]
        open(path, "w").write("\n".join(o) + "\n")

    def readme(self, path, summary, files):
        o = [f"# {self.title}", "", summary, "", "The full design explanation is in `design-report.pdf`; this README only supplements it.", "",
             "## KPI results", "", "| KPI | Value | Target | Unit | Result |", "|---|---:|---|---|---|"]
        o += [f"| {k['name']} | {fmt(k['value'])} | {k['op']} {fmt(k['target'])} | {k['unit']} | {'pass' if k['passed'] else 'FAIL'} |" for k in self.kpis]
        o += ["", "## Files", ""] + [f"- `{f}`: {d}" for f, d in files]
        o += ["", "## Import into Azure Digital Twins Explorer", "",
              "1. `graph.json` carries the model definitions in `digitalTwinsModels`, so no prior upload is needed; if the models are already loaded, Explorer reports them as existing.",
              "2. In Twin Graph choose Import Graph, open `graph.json`, review, then Save.",
              f"3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, '{self.prefix}-')`.",
              "", "The files were checked locally (JSON structure, references, IDs, ledger agreement, balances). They were not imported into an Azure Digital Twins instance and were not run through the official DTDL parser.", ""]
        open(path, "w").write("\n".join(o))

    def report_pdf(self, path, sections, figures):
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        import matplotlib
        fd = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data/fonts/ttf")
        pdfmetrics.registerFont(TTFont("DV", os.path.join(fd, "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DVB", os.path.join(fd, "DejaVuSans-Bold.ttf")))
        P = ParagraphStyle("p", fontName="DV", fontSize=9, leading=12.5, spaceAfter=5)
        H1 = ParagraphStyle("h1", fontName="DVB", fontSize=17, leading=21, spaceAfter=6)
        H2 = ParagraphStyle("h2", fontName="DVB", fontSize=12, leading=15, spaceBefore=9, spaceAfter=5, textColor=colors.HexColor("#0f3d5c"))
        Sm = ParagraphStyle("s", fontName="DV", fontSize=6.8, leading=8.4)
        SmB = ParagraphStyle("sb", fontName="DVB", fontSize=6.8, leading=8.4, textColor=colors.white)
        Cap = ParagraphStyle("c", fontName="DV", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#475569"), spaceAfter=8)
        esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        def table(header, rows, widths):
            data = [[Paragraph(esc(h), SmB) for h in header]] + [[Paragraph(esc(c), Sm) for c in r] for r in rows]
            t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f3d5c")),
                                   ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
                                   ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
            return t

        def img(p, cap, maxw=174, maxh=215):
            from PIL import Image as PI
            w, h = PI.open(p).size
            sc = min(maxw * mm / w, maxh * mm / h)
            return [Image(p, width=w * sc, height=h * sc), Paragraph(esc(cap), Cap)]

        S = [Paragraph(esc(self.title), H1),
             Paragraph(esc(f"Environmental metabolism model. Boundary: {self.space}. Accounting period: {self.period}."), Cap)]
        for head, items in sections:
            S.append(Paragraph(esc(head), H2))
            for it in items:
                if isinstance(it, str):
                    S.append(Paragraph(esc(it), P))
                elif it[0] == "table":
                    S += [table(it[1], it[2], it[3]), Spacer(1, 6)]
                elif it[0] == "img":
                    S += img(figures[it[1]], it[2], *(it[3:] or ()))
                elif it[0] == "kpi":
                    S += [table(["KPI", "Modelled", "Target", "Unit", "Result", "Note"],
                                [[k["name"], fmt(k["value"]), f"{k['op']} {fmt(k['target'])}", k["unit"],
                                  "pass" if k["passed"] else "FAIL", k["note"]] for k in self.kpis],
                                [52, 17, 17, 22, 12, 54]), Spacer(1, 6)]
        tn = lambda k: self.twins[k]["displayName"]
        S += [PageBreak(), Paragraph("Appendix A. Twins (assets)", H2),
              table(["Twin ID", "Role", "Asset", "Location", "System"],
                    [[t["id"], t["role"], t["name"], ("on-site" if t["onsite"] else "off-site") + (f", in {tn(t['parent'])}" if t["parent"] and t["parent"] != "site" else ""), t["system"]]
                     for t in self.twins.values()], [38, 14, 78, 28, 16]),
              Paragraph("Appendix B. Stocks", H2),
              table(["Stock ID", "Asset", "Quantity", "Opening", "Closing", "Unit", "Capacity / basis"],
                    [[s["id"], tn(s["twin"]), s["quantityName"], fmt(s["opening"]), fmt(s["closing"]), s["unit"],
                      f"{s['capacity']}. {s['basis']}"] for s in self.stocks], [32, 26, 34, 14, 14, 10, 44]),
              Paragraph("Appendix C. Flows between assets (totals over the period)", H2),
              table(["Flow ID", "From", "To", "Quantity", "Value", "Unit", "Basis"],
                    [[f["id"], tn(f["src"]), tn(f["dst"]), f["quantityName"], fmt(f["value"]), f["unit"], f["basis"]]
                     for f in self.flows], [28, 24, 24, 32, 15, 13, 38]),
              Paragraph("Appendix D. Boundary exchanges (no asset at the other end)", H2),
              table(["Exchange ID", "Asset", "Direction", "Quantity", "Value", "Unit", "Basis"],
                    [[x["id"], tn(x["twin"]), x["direction"], x["quantityName"], fmt(x["value"]), x["unit"], x["basis"]]
                     for x in self.exch], [30, 26, 14, 38, 15, 13, 38])]
        if self.offsite:
            S += [Paragraph("Appendix E. Off-site asset records held in ledger.json (schema limitation)", H2),
                  Paragraph("The agreed model only allows boundaryExchange to on-site assets. Losses and external inputs of off-site process assets are therefore recorded as linked structured records in ledger.json and used in the balances below.", P),
                  table(["Record ID", "Asset", "Direction", "Quantity", "Value", "Unit", "Basis"],
                        [[x["id"], tn(x["twin"]), x["direction"], x["quantityName"], fmt(x["value"]), x["unit"], x["basis"]]
                         for x in self.offsite], [30, 26, 14, 38, 15, 13, 38])]
        S += [Paragraph("Appendix F. Asset balances", H2),
              Paragraph("Residual = inflow - outflow - stock change, per asset and per system, recomputed from the exported graph.json and ledger.json. Terminals are off-site sources or sinks whose other side lies outside the analysis.", P),
              table(["Asset", "System", "Inflow", "Outflow", "Stock change", "Residual", "Unit", "Status"],
                    [[tn(r["twin"]), r["system"], fmt(r["inflow"]), fmt(r["outflow"]), fmt(r["stockChange"]), f"{r['residual']:.1e}", r["unit"],
                      r["status"] + (f": {r['note']}" if r["note"] else "")] for r in self.balances()], [34, 17, 19, 19, 17, 15, 15, 38]),
              Paragraph("Appendix G. Checks performed", H2),
              table(["Check", "Status", "Detail"], [[c["name"], c["status"], c["detail"]] for c in self.checks], [62, 14, 98])]
        if self.unres:
            S += [Paragraph("Appendix H. Unresolved quantities (not in the graph)", H2),
                  table(["ID", "Asset", "Direction", "System", "Quantity", "Unit", "Reason"],
                        [[u["id"], u["asset"], u["direction"], u["system"], u["quantity"], u["unit"], u["reason"]] for u in self.unres],
                        [26, 26, 14, 16, 34, 12, 46])]
        doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                                title=self.title, author="Environmental metabolism modelling run")
        doc.build(S)
