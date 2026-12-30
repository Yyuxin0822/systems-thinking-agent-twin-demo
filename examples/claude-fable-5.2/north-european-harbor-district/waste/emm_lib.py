"""Small helper library for environmental metabolism models.

It keeps one in-memory record of twins, stocks, flows and boundary exchanges,
checks balances, and writes the Azure Digital Twins Explorer graph, the ledger,
flow diagrams and the PDF report from that single record, so exported values
cannot drift away from the calculated ones.
"""
import json
import math
import os
import re
import subprocess

NS = "dtmi:com:example:"
ROLE_MODEL = {
    "site": NS + "Twin;2",
    "input": NS + "InputTwin;2",
    "process": NS + "ProcessTwin;2",
    "output": NS + "OutputTwin;2",
}
BOUNDARY_MODEL = NS + "SpatiotemporalBoundary;2"
KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def fmt(v, nd=None):
    """Readable number: thousands separators, decimals scaled to magnitude."""
    if v is None:
        return "-"
    a = abs(v)
    if nd is None:
        nd = 0 if a >= 1000 else 1 if a >= 100 else 2 if a >= 1 else 3
    s = f"{v:,.{nd}f}"
    return s


class Design:
    def __init__(self, prefix, title, space_extent, period, period_start, period_end,
                 requested, other_units=None, tol=1e-6):
        """requested / other_units: {system: (flowUnit, stockUnit, flowToStockFactor)}"""
        self.p = prefix
        self.title = title
        self.space_extent = space_extent
        self.period = period
        self.period_start = period_start
        self.period_end = period_end
        self.requested = dict(requested)
        self.other = dict(other_units or {})
        self.tol = tol
        self.twins = {}
        self.stocks = []
        self.flows = []
        self.exch = []        # boundary exchanges on on-site assets (graph)
        self.off_exch = []    # exchanges of off-site assets (ledger only)
        self.unres = []
        self.checks = []
        self.assumptions = []
        self.limitations = []
        self.capacities = []
        self.ids = set()
        self.twin("site", "site", title + " site", "District site", "site", onsite=True, parent=None,
                  note="Container for on-site assets; carries no stocks or flows.")

    # ---------- registration ----------
    def units(self, system):
        if system in self.requested:
            return self.requested[system]
        return self.other[system]

    def _id(self, local):
        i = f"{self.p}_{local}".replace("-", "_")
        assert KEY_RE.match(i), i
        assert i not in self.ids, f"duplicate id {i}"
        self.ids.add(i)
        return i

    def twin(self, key, role, name, display, system, onsite=True, parent="site", note=""):
        if key in self.twins:
            return key
        assert len(display) <= 30, display
        self.twins[key] = dict(key=key, id=f"{self.p}-{key}".replace("_", "-"), role=role, name=name,
                               display=display, system=system, onsite=onsite,
                               parent=(parent if onsite else None), note=note)
        return key

    def stock(self, twin, sid, qname, display, opening, closing, system, basis, capacity=None):
        assert len(display) <= 30, display
        unit = self.units(system)[1]
        for v in (opening, closing):
            assert math.isfinite(v) and v >= 0
        self.stocks.append(dict(id=self._id("s_" + sid), twin=twin, quantityName=qname, displayName=display,
                                opening=float(opening), closing=float(closing), unit=unit, system=system,
                                basis=basis, capacity=capacity))

    def flow(self, src, dst, fid, qname, display, value, system, basis, ref=False):
        assert len(display) <= 30, display
        assert src in self.twins and dst in self.twins, (src, dst)
        assert math.isfinite(value) and value >= 0, (fid, value)
        unit = self.units(system)[0]
        self.flows.append(dict(id=self._id("f_" + fid), src=src, dst=dst, quantityName=qname, displayName=display,
                               value=float(value), unit=unit, system=system, basis=basis, ref=ref))

    def exchange(self, twin, xid, direction, qname, display, value, system, basis):
        """Transfer with no asset at the other end. On-site: boundaryExchange relationship.
        Off-site: linked structured record in the ledger (schema limitation)."""
        assert len(display) <= 30, display
        assert direction in ("inflow", "outflow")
        assert math.isfinite(value) and value >= 0, (xid, value)
        unit = self.units(system)[0]
        rec = dict(id=self._id("x_" + xid), twin=twin, direction=direction, quantityName=qname,
                   displayName=display, value=float(value), unit=unit, system=system, basis=basis)
        (self.exch if self.twins[twin]["onsite"] else self.off_exch).append(rec)

    def unresolved(self, uid, twin, direction, system, quantity, unit, reason, affects):
        self.unres.append(dict(id=self._id("u_" + uid), asset=self.twins[twin]["id"], direction=direction,
                               system=system, quantity=quantity, unit=unit, reason=reason,
                               affectedCheck=affects))

    def check(self, cid, perspective, desc, value, op, limit, unit, note=""):
        ok = {"<=": value <= limit + 1e-9, ">=": value >= limit - 1e-9,
              "==": abs(value - limit) <= 1e-6 * max(1.0, abs(limit))}[op]
        self.checks.append(dict(id=cid, perspective=perspective, description=desc, value=value, operator=op,
                                limit=limit, unit=unit, status="pass" if ok else "fail", note=note))
        return ok

    def note_check(self, cid, perspective, desc, status, note):
        self.checks.append(dict(id=cid, perspective=perspective, description=desc, value=None, operator=None,
                                limit=None, unit=None, status=status, note=note))

    def assume(self, text):
        self.assumptions.append(text)

    def limitation(self, text):
        self.limitations.append(text)

    def capacity(self, twin, name, value, unit, basis):
        self.capacities.append(dict(asset=self.twins[twin]["id"], name=name, value=value, unit=unit, basis=basis))

    # ---------- balances ----------
    def systems_of(self, key):
        s = set()
        for f in self.flows:
            if key in (f["src"], f["dst"]):
                s.add(f["system"])
        for x in self.exch + self.off_exch:
            if x["twin"] == key:
                s.add(x["system"])
        for st in self.stocks:
            if st["twin"] == key:
                s.add(st["system"])
        return sorted(s)

    def node_balance(self, key, system):
        fin = sum(f["value"] for f in self.flows if f["dst"] == key and f["system"] == system)
        fout = sum(f["value"] for f in self.flows if f["src"] == key and f["system"] == system)
        xin = sum(x["value"] for x in self.exch + self.off_exch
                  if x["twin"] == key and x["system"] == system and x["direction"] == "inflow")
        xout = sum(x["value"] for x in self.exch + self.off_exch
                   if x["twin"] == key and x["system"] == system and x["direction"] == "outflow")
        factor = self.units(system)[2]
        dstock = sum(s["closing"] - s["opening"] for s in self.stocks if s["twin"] == key and s["system"] == system)
        resid = (fin + xin - fout - xout) * factor - dstock
        scale = max(1.0, fin + xin, fout + xout)
        return dict(inFlows=fin, inExchanges=xin, outFlows=fout, outExchanges=xout, stockChange=dstock,
                    residual=resid, relResidual=resid / scale)

    def balances(self):
        """Balance every (twin, system) pair except: the site container, off-site input/output
        twins (sources and sinks whose far side is outside the model), and pairs that only
        carry reference flows."""
        out = []
        for key, t in self.twins.items():
            if t["role"] == "site":
                continue
            for system in self.systems_of(key):
                touching = [f for f in self.flows if key in (f["src"], f["dst"]) and f["system"] == system]
                only_ref = touching and all(f["ref"] for f in touching)
                skip = None
                if not t["onsite"] and t["role"] in ("input", "output"):
                    skip = "off-site source/sink: far side outside the model"
                elif only_ref:
                    skip = "reference-only supporting flows"
                b = self.node_balance(key, system)
                b.update(twin=t["id"], system=system, unit=self.units(system)[1])
                if skip:
                    b.update(status="not evaluated", reason=skip)
                else:
                    b["status"] = "pass" if abs(b["relResidual"]) <= self.tol else "fail"
                out.append(b)
        return out

    def boundary_balance(self):
        out = []
        systems = sorted({f["system"] for f in self.flows} | {x["system"] for x in self.exch})
        for system in systems:
            on = lambda k: self.twins[k]["onsite"]
            fl = [f for f in self.flows if f["system"] == system]
            if any(f["ref"] for f in fl if on(f["src"]) or on(f["dst"])):
                continue
            imp = sum(f["value"] for f in fl if on(f["dst"]) and not on(f["src"]))
            exp = sum(f["value"] for f in fl if on(f["src"]) and not on(f["dst"]))
            xin = sum(x["value"] for x in self.exch if x["system"] == system and x["direction"] == "inflow")
            xout = sum(x["value"] for x in self.exch if x["system"] == system and x["direction"] == "outflow")
            factor = self.units(system)[2]
            dstock = sum(s["closing"] - s["opening"] for s in self.stocks
                         if on(s["twin"]) and s["system"] == system)
            resid = (imp + xin - exp - xout) * factor - dstock
            scale = max(1.0, imp + xin, exp + xout)
            out.append(dict(system=system, flowUnit=self.units(system)[0], importsFromOffsiteAssets=imp,
                            exportsToOffsiteAssets=exp, exchangeInflows=xin, exchangeOutflows=xout,
                            onsiteStockChange=dstock, residual=resid,
                            status="pass" if abs(resid / scale) <= self.tol else "fail"))
        return out

    # ---------- export ----------
    def rel_groups(self):
        groups = {}
        for f in self.flows:
            groups.setdefault((f["src"], f["dst"], f["system"]), []).append(f)
        return groups

    def rel_id(self, src, dst, system):
        return f"{self.p}-rel-{src}-to-{dst}-{system}".replace("_", "-")

    def graph(self, models):
        tw, rel = [], []
        on = lambda k: self.twins[k]["onsite"]
        bid = f"{self.p}-boundary"
        tw.append({
            "$dtId": bid, "$metadata": {"$model": BOUNDARY_MODEL},
            "spaceExtent": self.space_extent, "period": self.period, "isEnvironment": True,
            "stockIds": {s["id"]: True for s in self.stocks if on(s["twin"])},
            "flowIds": {f["id"]: True for f in self.flows if on(f["src"]) or on(f["dst"])},
            "boundarySystemDefinition": {k: {"flowUnit": v[0], "stockUnit": v[1], "flowToStockFactor": float(v[2])}
                                         for k, v in self.requested.items()},
        })
        for key, t in self.twins.items():
            d = {"$dtId": t["id"], "$metadata": {"$model": ROLE_MODEL[t["role"]]},
                 "name": t["name"], "displayName": t["display"], "system": t["system"]}
            st = {s["id"]: {"quantityName": s["quantityName"], "displayName": s["displayName"],
                            "opening": s["opening"], "closing": s["closing"], "unit": s["unit"]}
                  for s in self.stocks if s["twin"] == key}
            if st:
                d["stock"] = st
            tw.append(d)
        site = self.twins["site"]["id"]
        rel.append({"$relationshipId": f"{self.p}-rel-site-boundedby", "$sourceId": site, "$targetId": bid,
                    "$relationshipName": "boundedBy"})
        for key, t in self.twins.items():
            if t["parent"]:
                rel.append({"$relationshipId": f"{self.p}-rel-contains-{key}".replace("_", "-"),
                            "$sourceId": self.twins[t["parent"]]["id"], "$targetId": t["id"],
                            "$relationshipName": "spatiallyContains"})
        for (src, dst, system), fl in self.rel_groups().items():
            rel.append({"$relationshipId": self.rel_id(src, dst, system),
                        "$sourceId": self.twins[src]["id"], "$targetId": self.twins[dst]["id"],
                        "$relationshipName": "flowsTo",
                        "name": f"{system} flows from {self.twins[src]['name']} to {self.twins[dst]['name']}",
                        "system": system,
                        "flow": {f["id"]: {"quantityName": f["quantityName"], "displayName": f["displayName"],
                                           "value": f["value"], "unit": f["unit"]} for f in fl}})
        for x in self.exch:
            rel.append({"$relationshipId": x["id"].replace("_", "-"), "$sourceId": bid,
                        "$targetId": self.twins[x["twin"]]["id"], "$relationshipName": "boundaryExchange",
                        "direction": x["direction"], "system": x["system"], "quantityName": x["quantityName"],
                        "displayName": x["displayName"], "value": x["value"], "unit": x["unit"]})
        return {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"},
                "digitalTwinsGraph": {"digitalTwins": tw, "relationships": rel},
                "digitalTwinsModels": models}

    def ledger(self, extra=None):
        on = lambda k: self.twins[k]["onsite"]
        tid = lambda k: self.twins[k]["id"]
        L = {
            "design": self.title,
            "boundary": {"id": f"{self.p}-boundary", "spaceExtent": self.space_extent, "period": self.period,
                         "periodStart": self.period_start, "periodEnd": self.period_end},
            "requestedSystems": {k: {"flowUnit": v[0], "stockUnit": v[1], "flowToStockFactor": v[2]}
                                 for k, v in self.requested.items()},
            "systemUnits": {k: {"flowUnit": v[0], "stockUnit": v[1], "flowToStockFactor": v[2]}
                            for k, v in self.other.items()},
            "twins": [dict(id=t["id"], role=t["role"], name=t["name"], primarySystem=t["system"],
                           location="on-site" if t["onsite"] else "off-site",
                           systems=self.systems_of(k), note=t["note"]) for k, t in self.twins.items()],
            "stocks": [dict(stockId=s["id"], twin=tid(s["twin"]), system=s["system"], quantityName=s["quantityName"],
                            opening=s["opening"], closing=s["closing"], unit=s["unit"],
                            openingAt=self.period_start, closingAt=self.period_end, capacity=s["capacity"],
                            insideBoundary=on(s["twin"]), basis=s["basis"]) for s in self.stocks],
            "flows": [dict(flowId=f["id"], relationshipId=self.rel_id(f["src"], f["dst"], f["system"]),
                           source=tid(f["src"]), target=tid(f["dst"]), system=f["system"],
                           quantityName=f["quantityName"], value=f["value"], unit=f["unit"], timeBasis=self.period,
                           boundaryStatus=("internal" if on(f["src"]) and on(f["dst"]) else
                                           "import" if on(f["dst"]) else "export" if on(f["src"]) else "off-site"),
                           referenceOnly=f["ref"], basis=f["basis"]) for f in self.flows],
            "boundaryExchanges": [dict(exchangeId=x["id"].replace("_", "-"), asset=tid(x["twin"]),
                                       direction=x["direction"], system=x["system"],
                                       quantityName=x["quantityName"], value=x["value"], unit=x["unit"],
                                       timeBasis=self.period, basis=x["basis"]) for x in self.exch],
            "offsiteExchanges": [dict(exchangeId=x["id"], asset=tid(x["twin"]), direction=x["direction"],
                                      system=x["system"], quantityName=x["quantityName"], value=x["value"],
                                      unit=x["unit"], timeBasis=self.period, basis=x["basis"])
                                 for x in self.off_exch],
            "unresolved": self.unres,
            "capacities": self.capacities,
            "assetBalances": self.balances(),
            "boundaryBalances": self.boundary_balance(),
            "checks": self.checks,
            "assumptions": self.assumptions,
            "schemaLimitations": self.limitations,
        }
        if extra:
            L.update(extra)
        return L

    # ---------- diagram ----------
    def diagram(self, system, path_png, scratch):
        """Flow diagram of one system, drawn with Graphviz from the same flow records."""
        used = []
        for f in self.flows:
            if f["system"] == system:
                for k in (f["src"], f["dst"]):
                    if k not in used:
                        used.append(k)
        style = {"input": 'shape=box, style="rounded,filled", fillcolor="#d9ecf2"',
                 "process": 'shape=box, style=filled, fillcolor="#ffffff"',
                 "output": 'shape=box, style="filled,diagonals", fillcolor="#e6f2dc"'}
        wrap = lambda t: t if len(t) <= 16 else t[:t.rfind(" ", 0, 17)] + "\\n" + t[t.rfind(" ", 0, 17) + 1:]
        node = lambda k: f'  {k} [label="{wrap(self.twins[k]["display"])}", {style[self.twins[k]["role"]]}];'
        L = ["digraph G {", '  graph [rankdir=LR, nodesep=0.25, ranksep=0.55, fontname="Helvetica", fontsize=11];',
             '  node [fontname="Helvetica", fontsize=11, color="#12355b", margin="0.08,0.05"];',
             '  edge [fontname="Helvetica", fontsize=9, color="#5c6b7a", arrowsize=0.7];',
             '  subgraph cluster_site { label="Inside the district boundary"; style=filled; color="#c9b458"; '
             'fillcolor="#fdf8e1";']
        L += ["  " + node(k) for k in used if self.twins[k]["onsite"]]
        L.append("  }")
        L += [node(k) for k in used if not self.twins[k]["onsite"]]
        for (src, dst, s), fl in self.rel_groups().items():
            if s == system:
                L.append(f'  {src} -> {dst} [label="{fmt(sum(f["value"] for f in fl))}"];')
        L.append("}")
        os.makedirs(scratch, exist_ok=True)
        dot = os.path.join(scratch, os.path.basename(path_png) + ".dot")
        with open(dot, "w") as fh:
            fh.write("\n".join(L))
        subprocess.run(["dot", "-Tpng", "-Gdpi=170", dot, "-o", path_png], check=True, capture_output=True)


# ---------- structural checks on the exported graph ----------
def validate_export(graph, models, requested_systems):
    res = []

    def add(name, ok, detail=""):
        res.append(dict(check=name, status="pass" if ok else "fail", detail=detail))

    model_ids = {m["@id"] for m in models}
    tw = graph["digitalTwinsGraph"]["digitalTwins"]
    rel = graph["digitalTwinsGraph"]["relationships"]
    ids = [t["$dtId"] for t in tw]
    add("JSON round-trip", json.loads(json.dumps(graph)) == graph)
    add("unique twin IDs", len(ids) == len(set(ids)), f"{len(ids)} twins")
    add("exact model references", all(t["$metadata"]["$model"] in model_ids for t in tw))
    rids = [r["$relationshipId"] for r in rel]
    add("unique relationship IDs", len(rids) == len(set(rids)), f"{len(rids)} relationships")
    add("relationship endpoints exist", all(r["$sourceId"] in ids and r["$targetId"] in ids for r in rel))
    add("relationship names declared",
        all(r["$relationshipName"] in ("flowsTo", "spatiallyContains", "boundedBy", "boundaryExchange") for r in rel))
    bnd = [t for t in tw if t["$metadata"]["$model"] == BOUNDARY_MODEL]
    add("exactly one boundary", len(bnd) == 1)
    b = bnd[0]
    add("one boundarySystemDefinition entry per requested system",
        sorted(b["boundarySystemDefinition"]) == sorted(requested_systems), ",".join(b["boundarySystemDefinition"]))
    stock_ids, flow_ids, nums, shape_ok, label_ok = [], [], [], True, True
    for t in tw:
        if t is b:
            continue
        allowed = {"$dtId", "$metadata", "name", "displayName", "system", "stock"}
        shape_ok &= set(t) <= allowed
        label_ok &= len(t["displayName"]) <= 30
        for sid, s in t.get("stock", {}).items():
            stock_ids.append(sid)
            shape_ok &= set(s) == {"quantityName", "displayName", "opening", "closing", "unit"}
            label_ok &= len(s["displayName"]) <= 30
            nums += [s["opening"], s["closing"]]
    for r in rel:
        n = r["$relationshipName"]
        if n == "flowsTo":
            shape_ok &= set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "name",
                                   "system", "flow"}
            shape_ok &= r["$sourceId"] != b["$dtId"] and r["$targetId"] != b["$dtId"]
            for fid, f in r["flow"].items():
                flow_ids.append(fid)
                shape_ok &= set(f) == {"quantityName", "displayName", "value", "unit"}
                label_ok &= len(f["displayName"]) <= 30
                nums.append(f["value"])
        elif n == "boundaryExchange":
            shape_ok &= set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "direction",
                                   "system", "quantityName", "displayName", "value", "unit"}
            shape_ok &= r["$sourceId"] == b["$dtId"] and r["direction"] in ("inflow", "outflow")
            nums.append(r["value"])
        else:
            shape_ok &= set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"}
    add("only declared properties; map entry structure", bool(shape_ok))
    add("display labels <= 30 characters", bool(label_ok))
    add("finite, non-negative numeric values",
        all(isinstance(v, float) and math.isfinite(v) and v >= 0 for v in nums), f"{len(nums)} values")
    allk = stock_ids + flow_ids
    add("stock and flow IDs unique across graph", len(allk) == len(set(allk)),
        f"{len(stock_ids)} stocks, {len(flow_ids)} flows")
    add("map keys are simple identifiers", all(KEY_RE.match(k) for k in allk))
    add("boundary stockIds/flowIds reference existing entries",
        set(b["stockIds"]) <= set(stock_ids) and set(b["flowIds"]) <= set(flow_ids))
    # boundary membership
    contained = {r["$targetId"] for r in rel if r["$relationshipName"] == "spatiallyContains"}
    site = [r["$sourceId"] for r in rel if r["$relationshipName"] == "boundedBy"]
    onsite = contained | set(site)
    exp_f = {fid for r in rel if r["$relationshipName"] == "flowsTo"
             and (r["$sourceId"] in onsite or r["$targetId"] in onsite) for fid in r["flow"]}
    exp_s = {sid for t in tw if t["$dtId"] in onsite for sid in t.get("stock", {})}
    add("boundary flowIds = flows with an end inside; stockIds = on-site stocks",
        set(b["flowIds"]) == exp_f and set(b["stockIds"]) == exp_s)
    add("boundary exchanges target on-site assets only",
        all(r["$targetId"] in onsite for r in rel if r["$relationshipName"] == "boundaryExchange"))
    add("site twin carries no stocks or flows",
        all("stock" not in t for t in tw if t["$dtId"] in site)
        and all(r["$sourceId"] not in site and r["$targetId"] not in site
                for r in rel if r["$relationshipName"] == "flowsTo"))
    # containment cycles
    par = {r["$targetId"]: r["$sourceId"] for r in rel if r["$relationshipName"] == "spatiallyContains"}
    cyc = False
    for n in par:
        seen, c = set(), n
        while c in par:
            if c in seen:
                cyc = True
                break
            seen.add(c)
            c = par[c]
    add("no containment cycles", not cyc)
    return res


def ledger_agreement(graph, ledger):
    """Every graph stock/flow/exchange value equals its ledger value and vice versa."""
    g_f, g_s, g_x = {}, {}, {}
    for t in graph["digitalTwinsGraph"]["digitalTwins"]:
        for sid, s in t.get("stock", {}).items():
            g_s[sid] = (s["opening"], s["closing"], s["unit"])
    for r in graph["digitalTwinsGraph"]["relationships"]:
        if r["$relationshipName"] == "flowsTo":
            for fid, f in r["flow"].items():
                g_f[fid] = (f["value"], f["unit"])
        elif r["$relationshipName"] == "boundaryExchange":
            g_x[r["$relationshipId"]] = (r["value"], r["unit"])
    l_f = {f["flowId"]: (f["value"], f["unit"]) for f in ledger["flows"]}
    l_s = {s["stockId"]: (s["opening"], s["closing"], s["unit"]) for s in ledger["stocks"]}
    l_x = {x["exchangeId"]: (x["value"], x["unit"]) for x in ledger["boundaryExchanges"]}
    return g_f == l_f and g_s == l_s and g_x == l_x


# ---------- PDF report ----------
def build_pdf(d, path, subtitle, sections, figures, ledger, export_checks, query_prefix):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)
    from reportlab.lib.utils import ImageReader

    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.2, leading=12.5, spaceAfter=5)
    small = ParagraphStyle("s", parent=body, fontSize=7.2, leading=8.8, spaceAfter=0)
    smallb = ParagraphStyle("sb", parent=small, fontName="Helvetica-Bold", textColor=colors.white)
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceBefore=10, spaceAfter=6,
                        textColor=colors.HexColor("#12355b"))
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11.5, spaceBefore=8, spaceAfter=4,
                        textColor=colors.HexColor("#12355b"))
    title = ParagraphStyle("t", parent=ss["Title"], fontSize=20, leading=24, textColor=colors.HexColor("#12355b"))
    W = A4[0] - 36 * mm

    def table(rows, widths, header=True):
        data = [[Paragraph(str(c), smallb if (header and i == 0) else small) for c in r] for i, r in enumerate(rows)]
        t = Table(data, colWidths=[w * W for w in widths], repeatRows=1 if header else 0)
        st = [("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b8c4d0")),
              ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
              ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
        if header:
            st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12355b")))
            st.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5f8")]))
        t.setStyle(TableStyle(st))
        return t

    def image(p, maxh=215 * mm):
        iw, ih = ImageReader(p).getSize()
        w = W
        h = w * ih / iw
        if h > maxh:
            h = maxh
            w = h * iw / ih
        return Image(p, width=w, height=h)

    S = [Paragraph(d.title, title), Paragraph(subtitle, body), Spacer(1, 4)]
    for head, items in sections:
        S.append(Paragraph(head, h1))
        for it in items:
            if it == "pagebreak":
                S.append(PageBreak())
            elif isinstance(it, str):
                S.append(Paragraph(it, body))
            elif isinstance(it, tuple) and it[0] == "h2":
                S.append(Paragraph(it[1], h2))
            elif isinstance(it, tuple) and it[0] == "table":
                S.append(table(it[1], it[2]))
                S.append(Spacer(1, 6))
            elif isinstance(it, tuple) and it[0] == "fig":
                S.append(image(figures[it[1]], it[3] * mm if len(it) > 3 else 215 * mm))
                S.append(Paragraph("<i>" + it[2] + "</i>", small))
                S.append(Spacer(1, 6))

    tname = {t["id"]: t for t in ledger["twins"]}
    S.append(PageBreak())
    S.append(Paragraph("Appendix A. Twins, stocks and flows as exported", h1))
    S.append(Paragraph("These tables are printed from the same records that produce graph.json and ledger.json. "
                       "The basis of every value (calculation, assumption or evidence) is in ledger.json.", body))
    S.append(Paragraph("A1. Asset twins", h2))
    rows = [["Twin ID", "Role", "Location", "Asset", "Systems"]]
    for t in ledger["twins"]:
        rows.append([t["id"], t["role"], t["location"], t["name"], ", ".join(t["systems"])])
    S.append(table(rows, [0.2, 0.08, 0.09, 0.47, 0.16]))
    S.append(Paragraph("A2. Stocks (opening at %s, closing at %s)" % (d.period_start, d.period_end), h2))
    rows = [["Stock ID", "Asset", "Quantity", "Opening", "Closing", "Unit"]]
    for s in ledger["stocks"]:
        rows.append([s["stockId"], tname[s["twin"]]["name"], s["quantityName"], fmt(s["opening"]),
                     fmt(s["closing"]), s["unit"]])
    S.append(table(rows, [0.2, 0.25, 0.3, 0.09, 0.09, 0.07]))
    S.append(Paragraph("A3. Flows between assets (totals over the period)", h2))
    rows = [["Flow ID", "From", "To", "Quantity", "Value", "Unit"]]
    for f in ledger["flows"]:
        rows.append([f["flowId"], tname[f["source"]]["name"], tname[f["target"]]["name"],
                     f["quantityName"] + (" (reference only)" if f["referenceOnly"] else ""),
                     fmt(f["value"]), f["unit"]])
    S.append(table(rows, [0.19, 0.2, 0.2, 0.25, 0.08, 0.08]))
    S.append(Paragraph("A4. Boundary exchanges (no asset at the other end)", h2))
    rows = [["Exchange ID", "Asset", "Dir.", "Quantity", "Value", "Unit"]]
    for x in ledger["boundaryExchanges"]:
        rows.append([x["exchangeId"], tname[x["asset"]]["name"], x["direction"], x["quantityName"],
                     fmt(x["value"]), x["unit"]])
    S.append(table(rows, [0.2, 0.22, 0.07, 0.35, 0.08, 0.08]))
    if ledger["offsiteExchanges"]:
        S.append(Paragraph("A5. Exchanges of off-site assets (ledger-only linked records)", h2))
        rows = [["Record ID", "Asset", "Dir.", "Quantity", "Value", "Unit"]]
        for x in ledger["offsiteExchanges"]:
            rows.append([x["exchangeId"], tname[x["asset"]]["name"], x["direction"], x["quantityName"],
                         fmt(x["value"]), x["unit"]])
        S.append(table(rows, [0.2, 0.22, 0.07, 0.35, 0.08, 0.08]))
    S.append(Paragraph("Appendix B. Balance results", h1))
    rows = [["Asset", "System", "In", "Out", "Stock change", "Residual", "Status"]]
    for b in ledger["assetBalances"]:
        rows.append([tname[b["twin"]]["name"], b["system"], fmt(b["inFlows"] + b["inExchanges"]),
                     fmt(b["outFlows"] + b["outExchanges"]), fmt(b["stockChange"]),
                     f'{b["residual"]:.2e}', b["status"] + (" (" + b["reason"] + ")" if "reason" in b else "")])
    S.append(table(rows, [0.3, 0.1, 0.11, 0.11, 0.1, 0.09, 0.19]))
    rows = [["Boundary balance: system", "Imports", "Exch. in", "Exports", "Exch. out", "On-site stock change",
             "Residual", "Status"]]
    for b in ledger["boundaryBalances"]:
        rows.append([b["system"] + " (" + b["flowUnit"] + ")", fmt(b["importsFromOffsiteAssets"]),
                     fmt(b["exchangeInflows"]), fmt(b["exportsToOffsiteAssets"]), fmt(b["exchangeOutflows"]),
                     fmt(b["onsiteStockChange"]), f'{b["residual"]:.2e}', b["status"]])
    S.append(table(rows, [0.2, 0.12, 0.12, 0.12, 0.12, 0.12, 0.1, 0.1]))
    S.append(Paragraph("Appendix C. Export checks and import", h1))
    rows = [["Structural check on graph.json (run locally)", "Status", "Detail"]]
    for c in export_checks:
        rows.append([c["check"], c["status"], c["detail"]])
    S.append(table(rows, [0.6, 0.1, 0.3]))
    S.append(Paragraph(
        "These are local script checks only. The models were not run through the official DTDL parser and the graph "
        "was <b>not imported into an Azure Digital Twins instance</b> in this run. To import: upload model.json if the "
        "five interfaces are not already loaded (graph.json also embeds them), choose Import Graph in the Twin Graph "
        "panel of Azure Digital Twins Explorer, open graph.json, review and Save. Importing does not clear existing "
        "twins; query this design alone with "
        "<font face='Courier'>SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, '%s')</font>." % query_prefix, body))
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title=d.title, author="Claude (claude-fable-5-2)")

    def foot(c, _):
        c.setFont("Helvetica", 7)
        c.setFillColor(colors.grey)
        c.drawString(18 * mm, 9 * mm, d.title)
        c.drawRightString(A4[0] - 18 * mm, 9 * mm, "Page %d" % c.getPageNumber())

    doc.build(S, onFirstPage=foot, onLaterPages=foot)


# ---------- shared helpers for calc scripts ----------
def chk_rows(d, persp):
    rows = [["ID", "Check", "Result", "Test", "Status", "Note"]]
    for c in d.checks:
        if c["perspective"] in persp:
            val = "-" if c["value"] is None else fmt(c["value"]) + " " + (c["unit"] or "")
            test = "-" if c["operator"] is None else f"{c['operator']} {c['limit']}"
            rows.append([c["id"], c["description"], val, test, c["status"], c["note"]])
    return rows


def range_check(d, cid, desc, val, lo, hi, unit):
    d.checks.append(dict(id=cid, perspective="performance evidence", description=desc, value=val,
                         operator="within", limit=[lo, hi], unit=unit,
                         status="plausible" if lo <= val <= hi else "outside range",
                         note="Range recalled from general engineering practice; no dataset or simulation was "
                              "consulted in this run."))


def write_calculations(d, path, title, logs, extra_md, ledger, export_checks):
    with open(path, "w") as fh:
        fh.write(f"# Calculations: {title}\n\nGenerated by `calc.py`. Values are totals for the accounting year "
                 "unless stated otherwise.\n")
        for head, log in logs:
            fh.write(f"\n## {head}\n\n| Quantity | Value | Unit | Method |\n|---|---:|---|---|\n")
            for n, v, u, h in log:
                fh.write(f"| {n} | {fmt(v)} | {u} | {h} |\n")
        fh.write(extra_md)
        fh.write("\n## Checks\n\n| ID | Perspective | Check | Value | Test | Status | Note |\n"
                 "|---|---|---|---:|---|---|---|\n")
        for c in d.checks:
            val = "-" if c["value"] is None else fmt(c["value"]) + " " + (c["unit"] or "")
            test = "-" if c["operator"] is None else f"{c['operator']} {c['limit']}"
            fh.write(f"| {c['id']} | {c['perspective']} | {c['description']} | {val} | {test} | {c['status']} | "
                     f"{c['note']} |\n")
        fh.write("\n## Asset balances\n\n| Asset | System | In | Out | Stock change | Residual | Status |\n"
                 "|---|---|---:|---:|---:|---:|---|\n")
        for b in ledger["assetBalances"]:
            fh.write(f"| {b['twin']} | {b['system']} | {fmt(b['inFlows'] + b['inExchanges'])} | "
                     f"{fmt(b['outFlows'] + b['outExchanges'])} | {fmt(b['stockChange'])} | {b['residual']:.2e} | "
                     f"{b['status']} |\n")
        fh.write("\n## Boundary balances\n\n| System | Imports | Exchange in | Exports | Exchange out | On-site stock "
                 "change | Residual | Status |\n|---|---:|---:|---:|---:|---:|---:|---|\n")
        for b in ledger["boundaryBalances"]:
            fh.write(f"| {b['system']} ({b['flowUnit']}) | {fmt(b['importsFromOffsiteAssets'])} | "
                     f"{fmt(b['exchangeInflows'])} | {fmt(b['exportsToOffsiteAssets'])} | "
                     f"{fmt(b['exchangeOutflows'])} | {fmt(b['onsiteStockChange'])} | {b['residual']:.2e} | "
                     f"{b['status']} |\n")
        fh.write("\n## Structural checks on graph.json\n\n")
        for c in export_checks:
            fh.write(f"- {c['status']}: {c['check']} {('(' + c['detail'] + ')') if c['detail'] else ''}\n")
        fh.write(f"- {'pass' if ledger['ledgerAgreesWithGraph'] else 'fail'}: every stock, flow and exchange value "
                 "in ledger.json equals the value in graph.json\n")


def balance_checks(d, systems_label):
    bal = d.balances()
    nfail = sum(1 for b in bal if b["status"] == "fail")
    d.check("PHY-1", "physical balance", f"Asset balances failing (in - out - stock change = 0; {systems_label})",
            nfail, "==", 0, "balances", f"{sum(1 for b in bal if b['status'] == 'pass')} asset-system balances evaluated")
    bb = d.boundary_balance()
    d.check("PHY-2", "physical balance", "District boundary balances failing",
            sum(1 for b in bb if b["status"] != "pass"), "==", 0, "systems",
            "imports + exchange inflows - exports - exchange outflows - on-site stock change, for: "
            + ", ".join(b["system"] for b in bb))
    return bal, bb
