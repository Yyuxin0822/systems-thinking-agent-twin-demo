"""Shared helpers for environmental-metabolism designs.

Builds twins / stocks / flows / boundary exchanges, checks balances, exports the
Azure Digital Twins Explorer graph (model.json definitions, DTDL v2) plus ledger,
and renders the PDF design report. Pure Python + matplotlib + reportlab.
"""
import json, math, os, shutil
from collections import defaultdict

NS = "dtmi:com:example:"
ROLE_MODEL = {"input": NS + "InputTwin;2", "process": NS + "ProcessTwin;2", "output": NS + "OutputTwin;2"}
BOUNDARY_MODEL = NS + "SpatiotemporalBoundary;2"


class Design:
    def __init__(self, prefix, title, space_extent, period, system_defs, other_system_units=None):
        self.prefix = prefix
        self.title = title
        self.boundary_id = f"{prefix}-boundary"
        self.space_extent = space_extent
        self.period = period
        self.system_defs = system_defs            # requested systems -> {flowUnit, stockUnit, flowToStockFactor}
        self.other_units = other_system_units or {}  # supporting systems -> same shape
        self.twins = {}      # key -> dict
        self.order = []
        self.stocks = {}     # sid -> dict
        self.flows = {}      # fid -> dict
        self.exchs = {}      # xid -> dict
        self.unresolved = []
        self.limitations = []
        self.site_key = None

    # ---------- construction ----------
    def tid(self, key):
        return f"{self.prefix}-{key}"

    def twin(self, key, role, name, display, system, onsite=True, parent=None, note=""):
        assert key not in self.twins, key
        assert len(display) <= 30, display
        self.twins[key] = dict(key=key, role=role, name=name, display=display, system=system,
                               onsite=onsite, parent=parent, note=note)
        self.order.append(key)
        return key

    def site(self, key, name, display, system):
        self.twin(key, "process", name, display, system, onsite=True, parent=None,
                  note="Site container twin; linked to the boundary with boundedBy. Carries no stocks or flows.")
        self.site_key = key

    def stock(self, twin, sid, qname, display, opening, closing, unit, system, basis="", capacity=None, timing=None):
        sid = f"{self.prefix}-s-{sid}"
        assert sid not in self.stocks and twin in self.twins and len(display) <= 30, sid
        self.stocks[sid] = dict(id=sid, twin=twin, quantityName=qname, displayName=display, opening=float(opening),
                                closing=float(closing), unit=unit, system=system, basis=basis, capacity=capacity,
                                timing=timing or "opening = start of period, closing = end of period")
        return sid

    def flow(self, src, dst, fid, qname, display, value, unit, system, basis="", kind="calculated"):
        fid = f"{self.prefix}-f-{fid}"
        assert fid not in self.flows, fid
        assert src in self.twins and dst in self.twins, (src, dst)
        assert len(display) <= 30, display
        assert value >= 0 and math.isfinite(value), fid
        self.flows[fid] = dict(id=fid, src=src, dst=dst, quantityName=qname, displayName=display, value=float(value),
                               unit=unit, system=system, basis=basis, kind=kind)
        return fid

    def exch(self, twin, xid, direction, system, qname, display, value, unit, basis="", kind="calculated"):
        xid = f"{self.prefix}-x-{xid}"
        assert xid not in self.exchs and twin in self.twins and direction in ("inflow", "outflow"), xid
        assert len(display) <= 30, display
        assert value >= 0 and math.isfinite(value), xid
        assert self.twins[twin]["onsite"], f"boundaryExchange must target an on-site asset: {xid}"
        self.exchs[xid] = dict(id=xid, twin=twin, direction=direction, system=system, quantityName=qname,
                               displayName=display, value=float(value), unit=unit, basis=basis, kind=kind)
        return xid

    def unresolve(self, uid, asset, direction, system, quantity, unit, reason, affects=""):
        self.unresolved.append(dict(id=f"{self.prefix}-u-{uid}", asset=self.tid(asset), direction=direction,
                                    system=system, quantity=quantity, unit=unit, reason=reason,
                                    affectedCheck=affects))

    def limitation(self, text):
        self.limitations.append(text)

    # ---------- units / balances ----------
    def units(self, system):
        d = self.system_defs.get(system) or self.other_units.get(system)
        assert d, f"no unit definition for system {system}"
        return d

    def balances(self, skip_offsite=True):
        """Per (twin, system): inflows - outflows - stock change / factor = residual."""
        acc = defaultdict(lambda: dict(inflow=0.0, outflow=0.0, dstock=0.0))
        for f in self.flows.values():
            acc[(f["dst"], f["system"])]["inflow"] += f["value"]
            acc[(f["src"], f["system"])]["outflow"] += f["value"]
        for x in self.exchs.values():
            acc[(x["twin"], x["system"])][x["direction"]] += x["value"]
        for s in self.stocks.values():
            acc[(s["twin"], s["system"])]["dstock"] += s["closing"] - s["opening"]
        rows = []
        for (tw, sy), a in sorted(acc.items(), key=lambda kv: (self.order.index(kv[0][0]), kv[0][1])):
            t = self.twins[tw]
            if skip_offsite and not t["onsite"]:
                continue
            u = self.units(sy)
            res = a["inflow"] - a["outflow"] - a["dstock"] / u["flowToStockFactor"]
            scale = max(a["inflow"], a["outflow"], 1e-9)
            rows.append(dict(twin=self.tid(tw), name=t["display"], system=sy, inflow=round(a["inflow"], 4),
                             outflow=round(a["outflow"], 4), stockChange=round(a["dstock"], 4),
                             residual=round(res, 4), unit=u["flowUnit"],
                             closes=abs(res) <= max(1e-6, 1e-4 * scale)))
        return rows

    def boundary_balance(self):
        """Per system: flows crossing the boundary + exchanges vs change of on-site stocks."""
        out = []
        systems = sorted({f["system"] for f in self.flows.values()} | {x["system"] for x in self.exchs.values()})
        for sy in systems:
            i = o = 0.0
            for f in self.flows.values():
                if f["system"] != sy:
                    continue
                so, do = self.twins[f["src"]]["onsite"], self.twins[f["dst"]]["onsite"]
                if do and not so:
                    i += f["value"]
                if so and not do:
                    o += f["value"]
            for x in self.exchs.values():
                if x["system"] == sy:
                    if x["direction"] == "inflow":
                        i += x["value"]
                    else:
                        o += x["value"]
            ds = sum(s["closing"] - s["opening"] for s in self.stocks.values()
                     if s["system"] == sy and self.twins[s["twin"]]["onsite"])
            u = self.units(sy)
            res = i - o - ds / u["flowToStockFactor"]
            out.append(dict(system=sy, inflowAcrossBoundary=round(i, 4), outflowAcrossBoundary=round(o, 4),
                            onSiteStockChange=round(ds, 4), residual=round(res, 4), unit=u["flowUnit"],
                            closes=abs(res) <= max(1e-6, 1e-4 * max(i, o, 1e-9))))
        return out

    # ---------- export ----------
    def graph(self, models):
        twins, rels = [], []
        b = {"$dtId": self.boundary_id, "$metadata": {"$model": BOUNDARY_MODEL},
             "spaceExtent": self.space_extent, "period": self.period, "isEnvironment": True,
             "stockIds": {sid: True for sid, s in self.stocks.items() if self.twins[s["twin"]]["onsite"]},
             "flowIds": {fid: True for fid, f in self.flows.items()
                         if self.twins[f["src"]]["onsite"] or self.twins[f["dst"]]["onsite"]},
             "boundarySystemDefinition": {k: dict(v) for k, v in self.system_defs.items()}}
        twins.append(b)
        for key in self.order:
            t = self.twins[key]
            d = {"$dtId": self.tid(key), "$metadata": {"$model": ROLE_MODEL[t["role"]]},
                 "name": t["name"], "displayName": t["display"], "system": t["system"]}
            st = {sid: {k: s[k] for k in ("quantityName", "displayName", "opening", "closing", "unit")}
                  for sid, s in self.stocks.items() if s["twin"] == key}
            if st:
                d["stock"] = st
            twins.append(d)
        rels.append({"$relationshipId": f"{self.prefix}-r-boundedby-site", "$sourceId": self.tid(self.site_key),
                     "$targetId": self.boundary_id, "$relationshipName": "boundedBy"})
        for key in self.order:
            t = self.twins[key]
            if key == self.site_key or not t["onsite"]:
                continue
            parent = t["parent"] or self.site_key
            rels.append({"$relationshipId": f"{self.prefix}-r-contains-{key}", "$sourceId": self.tid(parent),
                         "$targetId": self.tid(key), "$relationshipName": "spatiallyContains"})
        groups = defaultdict(list)
        for f in self.flows.values():
            groups[(f["src"], f["dst"], f["system"])].append(f)
        for (src, dst, sy), fl in groups.items():
            nm = f"{self.twins[src]['display']} to {self.twins[dst]['display']} ({sy})"
            rels.append({"$relationshipId": f"{self.prefix}-r-flow-{src}-{dst}-{sy}", "$sourceId": self.tid(src),
                         "$targetId": self.tid(dst), "$relationshipName": "flowsTo", "name": nm, "system": sy,
                         "flow": {f["id"]: {k: f[k] for k in ("quantityName", "displayName", "value", "unit")}
                                  for f in fl}})
        for x in self.exchs.values():
            rels.append({"$relationshipId": x["id"], "$sourceId": self.boundary_id, "$targetId": self.tid(x["twin"]),
                         "$relationshipName": "boundaryExchange", "direction": x["direction"], "system": x["system"],
                         "quantityName": x["quantityName"], "displayName": x["displayName"], "value": x["value"],
                         "unit": x["unit"]})
        return {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": models,
                "digitalTwinsGraph": {"digitalTwins": twins, "relationships": rels}}

    def ledger(self, extra=None):
        led = {
            "design": self.title, "idPrefix": self.prefix, "boundary": self.boundary_id,
            "spaceExtent": self.space_extent, "period": self.period,
            "requestedSystems": self.system_defs, "systemUnits": self.other_units,
            "twins": [dict(id=self.tid(k), role=t["role"], name=t["name"], system=t["system"],
                           boundaryStatus="on-site (inside boundary)" if t["onsite"] else "off-site (outside boundary)",
                           note=t["note"]) for k, t in self.twins.items()],
            "stocks": [dict(id=s["id"], asset=self.tid(s["twin"]), system=s["system"], quantityName=s["quantityName"],
                            opening=s["opening"], closing=s["closing"], unit=s["unit"], capacity=s["capacity"],
                            timing=s["timing"], basis=s["basis"]) for s in self.stocks.values()],
            "flows": [dict(id=f["id"], source=self.tid(f["src"]), target=self.tid(f["dst"]), system=f["system"],
                           quantityName=f["quantityName"], value=f["value"], unit=f["unit"],
                           timing=f"total over period: {self.period}", evidenceClass=f["kind"], basis=f["basis"],
                           crossesBoundary=self.twins[f["src"]]["onsite"] != self.twins[f["dst"]]["onsite"])
                      for f in self.flows.values()],
            "boundaryExchanges": [dict(id=x["id"], asset=self.tid(x["twin"]), direction=x["direction"],
                                       system=x["system"], quantityName=x["quantityName"], value=x["value"],
                                       unit=x["unit"], evidenceClass=x["kind"], basis=x["basis"])
                                  for x in self.exchs.values()],
            "unresolved": self.unresolved, "schemaLimitations": self.limitations,
            "assetBalances": self.balances(), "boundaryBalances": self.boundary_balance(),
        }
        if extra:
            led.update(extra)
        return led

    def validate(self, graph, ledger):
        """Local structural checks (not the official DTDL parser, not an Azure import)."""
        checks = []

        def ck(name, ok, detail=""):
            checks.append(dict(check=name, passed=bool(ok), detail=detail))
        tw = graph["digitalTwinsGraph"]["digitalTwins"]
        rl = graph["digitalTwinsGraph"]["relationships"]
        ids = [t["$dtId"] for t in tw]
        ck("twin IDs unique", len(ids) == len(set(ids)))
        rids = [r["$relationshipId"] for r in rl]
        ck("relationship IDs unique", len(rids) == len(set(rids)))
        model_ids = {m["@id"] for m in graph["digitalTwinsModels"]}
        ck("every twin references a bundled model ID", all(t["$metadata"]["$model"] in model_ids for t in tw))
        ck("relationship endpoints exist", all(r["$sourceId"] in ids and r["$targetId"] in ids for r in rl))
        allowed = {"spatiallyContains", "flowsTo", "boundedBy", "boundaryExchange"}
        ck("relationship names declared in model", all(r["$relationshipName"] in allowed for r in rl))
        sids, fids = [], []
        ok_struct, ok_fin, ok_lab = True, True, True
        for t in tw:
            for sid, s in t.get("stock", {}).items():
                sids.append(sid)
                ok_struct &= set(s) == {"quantityName", "displayName", "opening", "closing", "unit"}
                ok_fin &= all(isinstance(s[k], float) and math.isfinite(s[k]) for k in ("opening", "closing"))
                ok_lab &= len(s["displayName"]) <= 30
            if "displayName" in t:
                ok_lab &= len(t["displayName"]) <= 30
        for r in rl:
            if r["$relationshipName"] == "flowsTo":
                ok_struct &= set(r) == {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "name",
                                        "system", "flow"}
                for fid, f in r["flow"].items():
                    fids.append(fid)
                    ok_struct &= set(f) == {"quantityName", "displayName", "value", "unit"}
                    ok_fin &= isinstance(f["value"], float) and math.isfinite(f["value"]) and f["value"] >= 0
                    ok_lab &= len(f["displayName"]) <= 30
            if r["$relationshipName"] == "boundaryExchange":
                ok_struct &= r["$sourceId"] == self.boundary_id and r["direction"] in ("inflow", "outflow")
                ok_fin &= isinstance(r["value"], float) and math.isfinite(r["value"]) and r["value"] >= 0
                ok_lab &= len(r["displayName"]) <= 30
        ck("stock IDs and flow IDs unique across graph", len(sids + fids) == len(set(sids + fids)),
           f"{len(sids)} stocks, {len(fids)} flows")
        ck("map entries have exactly the declared fields", ok_struct)
        ck("all numeric values finite doubles, flows/exchanges nonnegative", ok_fin)
        ck("displayName labels <= 30 characters", ok_lab)
        b = tw[0]
        ck("boundary stockIds reference existing stocks", set(b["stockIds"]) <= set(sids))
        ck("boundary flowIds reference existing flows", set(b["flowIds"]) <= set(fids))
        ck("one boundarySystemDefinition entry per requested system",
           set(b["boundarySystemDefinition"]) == set(self.system_defs))
        ck("exactly one boundedBy link from the site twin",
           sum(r["$relationshipName"] == "boundedBy" for r in rl) == 1)
        # containment acyclic & single parent
        par = {}
        single = True
        for r in rl:
            if r["$relationshipName"] == "spatiallyContains":
                single &= r["$targetId"] not in par
                par[r["$targetId"]] = r["$sourceId"]
        acyc = True
        for n in par:
            seen, c = set(), n
            while c in par:
                if c in seen:
                    acyc = False
                    break
                seen.add(c)
                c = par[c]
        ck("containment is a tree (single parent, no cycles)", single and acyc)
        ck("stocks/flows attached to assets, none on the site container",
           all(s["twin"] != self.site_key for s in self.stocks.values()) and
           all(self.site_key not in (f["src"], f["dst"]) for f in self.flows.values()))
        ck("every unit matches its system's declared flow/stock unit",
           all(f["unit"] == self.units(f["system"])["flowUnit"] for f in self.flows.values()) and
           all(x["unit"] == self.units(x["system"])["flowUnit"] for x in self.exchs.values()) and
           all(s["unit"] == self.units(s["system"])["stockUnit"] for s in self.stocks.values()))
        # ledger agreement
        gl_f = {fid: f["value"] for r in rl if r["$relationshipName"] == "flowsTo" for fid, f in r["flow"].items()}
        ck("ledger flow values equal graph flow values",
           all(abs(gl_f[f["id"]] - f["value"]) < 1e-12 for f in ledger["flows"]) and len(gl_f) == len(ledger["flows"]))
        gl_s = {sid: s for t in tw for sid, s in t.get("stock", {}).items()}
        ck("ledger stock values equal graph stock values",
           all(gl_s[s["id"]]["opening"] == s["opening"] and gl_s[s["id"]]["closing"] == s["closing"]
               for s in ledger["stocks"]) and len(gl_s) == len(ledger["stocks"]))
        bal = ledger["assetBalances"]
        ck("every on-site asset balance closes (in - out - stock change = 0)", all(r["closes"] for r in bal),
           "; ".join(f"{r['name']}/{r['system']}: {r['residual']}" for r in bal if not r["closes"]))
        ck("boundary balance closes for every system", all(r["closes"] for r in ledger["boundaryBalances"]))
        return checks

    def export(self, outdir, model_path, extra_ledger=None):
        models = json.load(open(model_path))
        g = self.graph(models)
        led = self.ledger(extra_ledger)
        checks = self.validate(g, led)
        led["localStructuralChecks"] = checks
        led["validationScope"] = ("Checks were run locally in Python (JSON structure, IDs, units, ledger agreement, "
                                  "balances). Not run: the official DTDL parser and an actual import into an Azure "
                                  "Digital Twins instance.")
        if os.path.abspath(model_path) != os.path.abspath(os.path.join(outdir, "model.json")):
            shutil.copy(model_path, os.path.join(outdir, "model.json"))
        json.dump(g, open(os.path.join(outdir, "graph.json"), "w"), indent=2)
        json.dump(led, open(os.path.join(outdir, "ledger.json"), "w"), indent=2)
        # round-trip
        json.load(open(os.path.join(outdir, "graph.json")))
        return g, led, checks

    # ---------- figures ----------
    def diagram(self, path, system=None, title=None, figsize=(12, 7), layers=None):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
        fl = [f for f in self.flows.values() if system is None or f["system"] == system]
        keys = [k for k in self.order if any(k in (f["src"], f["dst"]) for f in fl)]
        indeg = defaultdict(int)
        outdeg = defaultdict(int)
        for f in fl:
            outdeg[f["src"]] += 1
            indeg[f["dst"]] += 1
        # longest-path layering (cycles broken by first-seen order)
        layer = {k: 0 for k in keys}
        edges = {(f["src"], f["dst"]) for f in fl}
        for _ in range(len(keys)):
            for (a, b) in edges:
                if keys.index(a) < keys.index(b) or indeg[a] == 0:
                    if layer[b] < layer[a] + 1 and layer[a] + 1 < 6:
                        layer[b] = layer[a] + 1
        if layers:
            layer.update({k: v for k, v in layers.items() if k in layer})
        cols = defaultdict(list)
        for k in keys:
            cols[layer[k]].append(k)
        ncol = max(cols) + 1
        pos = {}
        for c, ks in cols.items():
            n = len(ks)
            for i, k in enumerate(ks):
                pos[k] = ((c + 0.5) / ncol, 1 - (i + 0.5) / n)
        fig, ax = plt.subplots(figsize=figsize)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")
        bw, bh = 0.66 / ncol, 0.07
        rolec = {"input": "#d9ead3", "process": "#fff2cc", "output": "#d0e0f0"}
        agg = defaultdict(float)
        for f in fl:
            agg[(f["src"], f["dst"])] += f["value"]
        for i, ((a, b), v) in enumerate(agg.items()):
            (x1, y1), (x2, y2) = pos[a], pos[b]
            fwd = x2 > x1
            p1 = (x1 + bw / 2, y1) if fwd else ((x1 - bw / 2, y1) if x2 < x1 else (x1, y1 - bh / 2 if y2 < y1 else y1 + bh / 2))
            p2 = (x2 - bw / 2, y2) if fwd else ((x2 + bw / 2, y2) if x2 < x1 else (x2, y2 + bh / 2 if y2 < y1 else y2 - bh / 2))
            rad = 0.0 if fwd else -0.35
            ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=9, lw=0.8,
                                         color="#555555" if fwd else "#b45f06",
                                         connectionstyle=f"arc3,rad={rad}", zorder=1))
            t = 0.38 + 0.24 * ((i % 3) / 2)
            lx, ly = p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t
            if not fwd:
                ly += 0.03
            ax.text(lx, ly, f"{v:,.4g}", fontsize=6.5, ha="center", va="center", color="#222222",
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85), zorder=3)
        for k in keys:
            x, y = pos[k]
            t = self.twins[k]
            ax.add_patch(FancyBboxPatch((x - bw / 2, y - bh / 2), bw, bh, boxstyle="round,pad=0.004",
                                        fc=rolec[t["role"]], ec="#333333" if t["onsite"] else "#999999",
                                        ls="-" if t["onsite"] else "--", lw=0.9, zorder=2))
            import textwrap
            ax.text(x, y, "\n".join(textwrap.wrap(t["display"], 17)), fontsize=6.8, ha="center", va="center", zorder=4, linespacing=0.95)
        unit = self.units(system)["flowUnit"] if system else "system units"
        ax.set_title((title or f"{system} flows") + f"  [{unit}]  (green = input, yellow = process, blue = output; "
                     "dashed = off-site)", fontsize=9)
        fig.tight_layout()
        fig.savefig(path, dpi=170)
        plt.close(fig)


# ---------- PDF report ----------
def build_report(path, title, subtitle, items, design, ledger, checks):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9, leading=12.5, spaceAfter=5)
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=14, spaceBefore=10, spaceAfter=6, textColor=colors.HexColor("#1f3b4d"))
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#1f3b4d"))
    cell = ParagraphStyle("c", parent=ss["BodyText"], fontSize=7.2, leading=8.8)
    cellb = ParagraphStyle("cb", parent=cell, fontName="Helvetica-Bold")
    W = A4[0] - 30 * mm

    def table(rows, widths=None, header=True):
        data = [[Paragraph(str(c).replace("₂", "<sub>2</sub>"), cellb if (header and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
        n = len(rows[0])
        if widths is None:
            widths = [W / n] * n
        else:
            s = sum(widths)
            widths = [W * w / s for w in widths]
        t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
        st = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#aaaaaa")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
              ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
        if header:
            st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe8ee")))
        t.setStyle(TableStyle(st))
        return t

    def fmt(v):
        return f"{v:,.3f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)

    story = [Paragraph(title, ParagraphStyle("t", parent=ss["Title"], fontSize=18, leading=22)),
             Paragraph(subtitle, ParagraphStyle("st", parent=body, alignment=1, textColor=colors.HexColor("#555555"))),
             Spacer(1, 6)]
    for it in items:
        k = it[0]
        if k == "h1":
            story.append(Paragraph(it[1], h1))
        elif k == "h2":
            story.append(Paragraph(it[1], h2))
        elif k == "p":
            story.append(Paragraph(it[1].replace("₂", "<sub>2</sub>"), body))
        elif k == "table":
            story.append(table(it[1], it[2] if len(it) > 2 else None))
            story.append(Spacer(1, 6))
        elif k == "img":
            from PIL import Image as PI
            w, h = PI.open(it[1]).size
            width = W * (it[2] if len(it) > 2 else 1.0)
            story.append(Image(it[1], width=width, height=width * h / w))
            story.append(Spacer(1, 4))
        elif k == "pb":
            story.append(PageBreak())
    # appendices generated from the exported data
    story += [PageBreak(), Paragraph("Appendix A. Twins (exported graph)", h1)]
    story.append(table([["Twin ID", "Role", "Asset", "System", "Location"]] +
                       [[t["id"], t["role"], t["name"], t["system"], t["boundaryStatus"]] for t in ledger["twins"]],
                       [3, 1, 5, 1.3, 2]))
    story.append(Paragraph("Appendix B. Stocks (opening and closing levels for the boundary period)", h1))
    story.append(table([["Stock ID", "Asset", "Quantity", "Opening", "Closing", "Unit", "Basis / capacity"]] +
                       [[s["id"], s["asset"], s["quantityName"], fmt(s["opening"]), fmt(s["closing"]), s["unit"],
                         (s["basis"] + (f" Capacity: {s['capacity']}." if s["capacity"] else ""))] for s in ledger["stocks"]],
                       [2.6, 2.2, 2.6, 1, 1, 1.1, 4]))
    story.append(Paragraph("Appendix C. Flows between assets", h1))
    story.append(table([["Flow ID", "From → To", "Quantity", "Value", "Unit", "Class", "Basis"]] +
                       [[f["id"], f"{f['source']} → {f['target']}", f["quantityName"], fmt(f["value"]), f["unit"],
                         f["evidenceClass"], f["basis"]] for f in ledger["flows"]],
                       [2.4, 3, 2.6, 1, 1.3, 1.6, 3.2]))
    story.append(Paragraph("Appendix D. Boundary exchanges (no asset at the other end)", h1))
    story.append(table([["Exchange ID", "Asset", "Dir.", "Quantity", "Value", "Unit", "Class", "Basis"]] +
                       [[x["id"], x["asset"], x["direction"], x["quantityName"], fmt(x["value"]), x["unit"],
                         x["evidenceClass"], x["basis"]] for x in ledger["boundaryExchanges"]],
                       [2.4, 2.2, 1, 2.6, 1, 1.3, 1.6, 3]))
    story.append(Paragraph("Appendix E. Balance checks computed from the exported data", h1))
    story.append(table([["Asset", "System", "Inflow", "Outflow", "Stock change", "Residual", "Unit", "Closes"]] +
                       [[r["name"], r["system"], fmt(r["inflow"]), fmt(r["outflow"]), fmt(r["stockChange"]),
                         fmt(r["residual"]), r["unit"], "yes" if r["closes"] else "NO"] for r in ledger["assetBalances"]],
                       [3, 1.4, 1.2, 1.2, 1.2, 1, 1.6, 0.8]))
    story.append(table([["Boundary, by system", "In across boundary", "Out across boundary", "On-site stock change",
                         "Residual", "Unit", "Closes"]] +
                       [[r["system"], fmt(r["inflowAcrossBoundary"]), fmt(r["outflowAcrossBoundary"]),
                         fmt(r["onSiteStockChange"]), fmt(r["residual"]), r["unit"], "yes" if r["closes"] else "NO"]
                        for r in ledger["boundaryBalances"]], [2.2, 1.6, 1.6, 1.6, 1, 1.6, 0.8]))
    story.append(Paragraph("Appendix F. Local structural checks of the export", h1))
    story.append(table([["Check", "Result", "Detail"]] +
                       [[c["check"], "pass" if c["passed"] else "FAIL", c["detail"]] for c in checks], [5, 1, 4]))
    story.append(Paragraph(ledger["validationScope"], body))
    if ledger["unresolved"] or ledger["schemaLimitations"]:
        story.append(Paragraph("Appendix G. Unresolved quantities and schema limitations", h1))
        if ledger["unresolved"]:
            story.append(table([["ID", "Asset", "Dir.", "System", "Quantity", "Unit", "Reason", "Affected check"]] +
                               [[u["id"], u["asset"], u["direction"], u["system"], u["quantity"], u["unit"], u["reason"],
                                 u["affectedCheck"]] for u in ledger["unresolved"]], [2, 2, 0.8, 1, 2, 0.8, 3.5, 2.5]))
        for l in ledger["schemaLimitations"]:
            story.append(Paragraph("• " + l, body))

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.grey)
        canvas.drawString(15 * mm, 8 * mm, title)
        canvas.drawRightString(A4[0] - 15 * mm, 8 * mm, f"Page {doc.page}")
    SimpleDocTemplate(path, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm,
                      bottomMargin=14 * mm, title=title).build(story, onFirstPage=footer, onLaterPages=footer)
