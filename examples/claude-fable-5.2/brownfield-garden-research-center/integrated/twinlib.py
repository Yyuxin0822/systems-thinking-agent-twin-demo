"""Small helper library for environmental metabolism models.

Builds an Azure Digital Twins Explorer graph (twins, flowsTo, spatiallyContains,
boundedBy, boundaryExchange) from the bundled model.json interfaces, writes the
ledger, runs structural and balance checks, and renders a PDF report.

Every stock, flow and boundary exchange is entered once, through this library, so
the exported graph, the ledger and the balance checks all read the same numbers.
"""
import json
import math
import os
import subprocess
from collections import defaultdict

NS = "dtmi:com:example:"
ROLE = {"input": NS + "InputTwin;2", "process": NS + "ProcessTwin;2", "output": NS + "OutputTwin;2"}
BOUNDARY_MODEL = NS + "SpatiotemporalBoundary;2"

# Chart colours: default validated categorical palette (light surface), fixed order.
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


class Graph:
    def __init__(self, prefix, space_extent, period, site_id, site_name, site_display, site_system):
        self.prefix = prefix
        self.boundary_id = f"{prefix}-boundary"
        self.space_extent, self.period = space_extent, period
        self.twins = {}          # id -> dict
        self.onsite = {}         # id -> bool
        self.parent = {}         # id -> parent id
        self.flows = []          # dicts
        self.exchanges = []      # dicts
        self.unresolved = []
        self.sysdefs = {}        # requested systems
        self.other_units = {}    # supporting systems
        self.stock_system = {}   # stock id -> system
        self.ledger_stock, self.ledger_flow, self.ledger_exch = {}, {}, {}
        self.ids = set()
        self.site_id = self.tid(site_id)
        self.twins[self.site_id] = self._twin(self.site_id, "process", site_name, site_display, site_system)
        self.onsite[self.site_id] = True

    # ---- construction -------------------------------------------------
    def tid(self, short):
        return f"{self.prefix}-{short}"

    def _uid(self, i):
        assert i not in self.ids, f"duplicate id {i}"
        self.ids.add(i)
        return i

    def _twin(self, tid, role, name, display, system):
        assert len(display) <= 30, f"displayName too long: {display}"
        self._uid(tid)
        return {"$dtId": tid, "$metadata": {"$model": ROLE[role]}, "name": name,
                "displayName": display, "system": system, "stock": {}}

    def twin(self, short, role, name, display, system, onsite=True, parent=None):
        tid = self.tid(short)
        self.twins[tid] = self._twin(tid, role, name, display, system)
        self.onsite[tid] = onsite
        if onsite:
            self.parent[tid] = self.tid(parent) if parent else self.site_id
        return tid

    def system(self, system, flow_unit, stock_unit, factor, requested=True, conserved=True, note=""):
        d = {"flowUnit": flow_unit, "stockUnit": stock_unit, "flowToStockFactor": float(factor)}
        if requested:
            self.sysdefs[system] = d
        self.other_units[system] = dict(d, requested=requested, conserved=conserved, note=note)

    def stock(self, twin, sid, qname, display, opening, closing, unit, system, **meta):
        assert len(display) <= 30, display
        sid = self._uid(f"{self.prefix}-stk-{sid}")
        for v in (opening, closing):
            assert math.isfinite(v)
        self.twins[self.tid(twin)]["stock"][sid] = {"quantityName": qname, "displayName": display,
                                                    "opening": float(opening), "closing": float(closing), "unit": unit}
        self.stock_system[sid] = system
        self.ledger_stock[sid] = dict(twin=self.tid(twin), system=system, **meta)
        return sid

    def flow(self, src, dst, fid, qname, display, value, unit, system, **meta):
        assert len(display) <= 30, display
        assert math.isfinite(value) and value >= 0, (fid, value)
        fid = self._uid(f"{self.prefix}-flw-{fid}")
        self.flows.append(dict(id=fid, src=self.tid(src), dst=self.tid(dst), qname=qname, display=display,
                               value=float(value), unit=unit, system=system))
        self.ledger_flow[fid] = dict(source=self.tid(src), target=self.tid(dst), system=system, **meta)
        return fid

    def exchange(self, twin, xid, direction, qname, display, value, unit, system, **meta):
        assert direction in ("inflow", "outflow") and len(display) <= 30, display
        assert math.isfinite(value) and value >= 0, (xid, value)
        xid = self._uid(f"{self.prefix}-exc-{xid}")
        self.exchanges.append(dict(id=xid, twin=self.tid(twin), direction=direction, qname=qname, display=display,
                                   value=float(value), unit=unit, system=system))
        self.ledger_exch[xid] = dict(asset=self.tid(twin), system=system, **meta)
        return xid

    def unresolved_item(self, uid, asset, direction, system, quantity, unit, reason, affects):
        self.unresolved.append(dict(id=f"{self.prefix}-unr-{uid}", asset=self.tid(asset) if asset else None,
                                    direction=direction, system=system, quantity=quantity, unit=unit,
                                    reason=reason, affectedCheck=affects))

    # ---- export -------------------------------------------------------
    def relationships(self):
        rels = []
        rels.append({"$relationshipId": f"{self.prefix}-rel-bounded", "$sourceId": self.site_id,
                     "$targetId": self.boundary_id, "$relationshipName": "boundedBy"})
        for child, par in self.parent.items():
            rels.append({"$relationshipId": f"{self.prefix}-rel-contains-{child[len(self.prefix) + 1:]}",
                         "$sourceId": par, "$targetId": child, "$relationshipName": "spatiallyContains"})
        grouped = defaultdict(list)
        for f in self.flows:
            grouped[(f["src"], f["dst"], f["system"])].append(f)
        for (src, dst, system), fl in grouped.items():
            rid = f"{self.prefix}-rel-flow-{src[len(self.prefix) + 1:]}--{dst[len(self.prefix) + 1:]}--{system}"
            rels.append({"$relationshipId": rid, "$sourceId": src, "$targetId": dst, "$relationshipName": "flowsTo",
                         "name": f"{self.twins[src]['name']} to {self.twins[dst]['name']} ({system})",
                         "system": system,
                         "flow": {f["id"]: {"quantityName": f["qname"], "displayName": f["display"],
                                            "value": f["value"], "unit": f["unit"]} for f in fl}})
        for x in self.exchanges:
            rels.append({"$relationshipId": x["id"], "$sourceId": self.boundary_id, "$targetId": x["twin"],
                         "$relationshipName": "boundaryExchange", "direction": x["direction"], "system": x["system"],
                         "quantityName": x["qname"], "displayName": x["display"], "value": x["value"],
                         "unit": x["unit"]})
        return rels

    def boundary_twin(self):
        stock_ids = {sid: True for t, tw in self.twins.items() if self.onsite[t] for sid in tw["stock"]}
        flow_ids = {f["id"]: True for f in self.flows if self.onsite[f["src"]] or self.onsite[f["dst"]]}
        return {"$dtId": self.boundary_id, "$metadata": {"$model": BOUNDARY_MODEL},
                "spaceExtent": self.space_extent, "period": self.period, "isEnvironment": True,
                "stockIds": stock_ids, "flowIds": flow_ids, "boundarySystemDefinition": self.sysdefs}

    def graph_json(self, models):
        return {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": models,
                "digitalTwinsGraph": {"digitalTwins": [self.boundary_twin()] + list(self.twins.values()),
                                      "relationships": self.relationships()}}

    def ledger_json(self, extra):
        led = {"boundary": {"id": self.boundary_id, "spaceExtent": self.space_extent, "period": self.period},
               "systemUnits": self.other_units,
               "assets": {t: {"name": tw["name"], "role": tw["$metadata"]["$model"].split(":")[-1].split(";")[0],
                              "location": "inside boundary" if self.onsite[t] else "outside boundary"}
                          for t, tw in self.twins.items()},
               "stocks": {}, "flows": {}, "boundaryExchanges": {}, "unresolved": self.unresolved}
        for t, tw in self.twins.items():
            for sid, s in tw["stock"].items():
                led["stocks"][sid] = dict(s, **self.ledger_stock[sid])
        for f in self.flows:
            led["flows"][f["id"]] = dict(quantityName=f["qname"], value=f["value"], unit=f["unit"],
                                         **self.ledger_flow[f["id"]])
        for x in self.exchanges:
            led["boundaryExchanges"][x["id"]] = dict(quantityName=x["qname"], direction=x["direction"],
                                                     value=x["value"], unit=x["unit"], **self.ledger_exch[x["id"]])
        led.update(extra)
        return led

    # ---- balances -----------------------------------------------------
    def asset_balance(self, tid, system):
        """inflows - outflows - stock change / factor, in the system's flow unit."""
        fac = self.other_units[system]["flowToStockFactor"]
        inn = sum(f["value"] for f in self.flows if f["dst"] == tid and f["system"] == system)
        inn += sum(x["value"] for x in self.exchanges if x["twin"] == tid and x["system"] == system and x["direction"] == "inflow")
        out = sum(f["value"] for f in self.flows if f["src"] == tid and f["system"] == system)
        out += sum(x["value"] for x in self.exchanges if x["twin"] == tid and x["system"] == system and x["direction"] == "outflow")
        dstock = sum(s["closing"] - s["opening"] for sid, s in self.twins[tid]["stock"].items()
                     if self.stock_system[sid] == system)
        return inn, out, dstock, inn - out - dstock / fac

    def boundary_balance(self, system):
        fac = self.other_units[system]["flowToStockFactor"]
        inn = out = dstock = 0.0
        for f in self.flows:
            if f["system"] != system:
                continue
            a, b = self.onsite[f["src"]], self.onsite[f["dst"]]
            if b and not a:
                inn += f["value"]
            if a and not b:
                out += f["value"]
        for x in self.exchanges:
            if x["system"] == system:
                if x["direction"] == "inflow":
                    inn += x["value"]
                else:
                    out += x["value"]
        for t, tw in self.twins.items():
            if self.onsite[t]:
                dstock += sum(s["closing"] - s["opening"] for sid, s in tw["stock"].items()
                              if self.stock_system[sid] == system)
        return inn, out, dstock, inn - out - dstock / fac

    def balance_report(self, tol=1e-6):
        """Returns (lines, all_ok). Conserved systems only."""
        lines, ok = [], True
        for system, d in self.other_units.items():
            if not d["conserved"]:
                lines.append(f"[SKIP] {system}: state indicator, not a conserved quantity - no balance applies")
                continue
            for t in self.twins:
                if not self.onsite[t] or t == self.site_id:
                    continue
                inn, out, ds, res = self.asset_balance(t, system)
                if inn == 0 and out == 0 and ds == 0:
                    continue
                scale = max(inn, out, abs(ds), 1e-9)
                good = abs(res) <= tol * scale + 1e-9
                ok &= good
                lines.append(f"[{'PASS' if good else 'FAIL'}] {system} | {self.twins[t]['displayName']}: "
                             f"in {inn:.3f} - out {out:.3f} - dStock {ds:.3f}/{d['flowToStockFactor']:g} "
                             f"= {res:+.4f} {d['flowUnit']}")
            inn, out, ds, res = self.boundary_balance(system)
            good = abs(res) <= tol * max(inn, out, abs(ds), 1e-9) + 1e-9
            ok &= good
            lines.append(f"[{'PASS' if good else 'FAIL'}] {system} | WHOLE BOUNDARY: in {inn:.3f} - out {out:.3f} "
                         f"- dStock {ds:.3f}/{d['flowToStockFactor']:g} = {res:+.4f} {d['flowUnit']}")
        return lines, ok


# ---- structural validation of an exported graph.json ----------------------
def validate_export(graph, ledger, model_ids):
    lines, ok = [], True

    def chk(cond, msg):
        nonlocal ok
        ok &= bool(cond)
        lines.append(f"[{'PASS' if cond else 'FAIL'}] {msg}")

    g = graph["digitalTwinsGraph"]
    twins, rels = g["digitalTwins"], g["relationships"]
    chk(graph["digitalTwinsFileInfo"] == {"fileVersion": "1.0.0"}, "Explorer envelope fileVersion 1.0.0")
    ids = [t["$dtId"] for t in twins]
    chk(len(ids) == len(set(ids)), f"twin IDs unique ({len(ids)})")
    chk(all(t["$metadata"]["$model"] in model_ids for t in twins), "every twin references a model ID defined in model.json")
    bnds = [t for t in twins if t["$metadata"]["$model"] == BOUNDARY_MODEL]
    chk(len(bnds) == 1, "exactly one SpatiotemporalBoundary")
    b = bnds[0]
    assets = [t for t in twins if t is not b]
    allowed = {"$dtId", "$metadata", "name", "displayName", "system", "stock"}
    chk(all(set(t) <= allowed for t in assets), "twins carry only declared properties")
    chk(all(isinstance(t["name"], str) and isinstance(t["system"], str) and 0 < len(t["displayName"]) <= 30
            for t in assets), "twin name/system are strings; displayName <= 30 chars")
    sids, bad = [], 0
    for t in assets:
        for sid, s in t["stock"].items():
            sids.append(sid)
            if set(s) != {"quantityName", "displayName", "opening", "closing", "unit"} or not all(
                    isinstance(s[k], float) and math.isfinite(s[k]) for k in ("opening", "closing")) or len(s["displayName"]) > 30:
                bad += 1
    chk(bad == 0, f"stock map entries well-formed with finite opening/closing ({len(sids)} stocks)")
    rids = [r["$relationshipId"] for r in rels]
    chk(len(rids) == len(set(rids)), f"relationship IDs unique ({len(rids)})")
    idset = set(ids)
    chk(all(r["$sourceId"] in idset and r["$targetId"] in idset for r in rels), "relationship endpoints exist")
    names = {"flowsTo", "spatiallyContains", "boundedBy", "boundaryExchange"}
    chk(all(r["$relationshipName"] in names for r in rels), "relationship names declared in model")
    fids, bad = [], 0
    for r in rels:
        if r["$relationshipName"] == "flowsTo":
            if set(r) - {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "name", "system", "flow"}:
                bad += 1
            for fid, f in r["flow"].items():
                fids.append(fid)
                if set(f) != {"quantityName", "displayName", "value", "unit"} or not (
                        isinstance(f["value"], float) and math.isfinite(f["value"]) and f["value"] >= 0) or len(f["displayName"]) > 30:
                    bad += 1
            if r["$sourceId"] == b["$dtId"] or r["$targetId"] == b["$dtId"]:
                bad += 1
    chk(bad == 0, f"flowsTo relationships and flow map entries well-formed ({len(fids)} flows)")
    chk(len(sids + fids) == len(set(sids + fids)), "stock and flow IDs unique across the graph")
    ex = [r for r in rels if r["$relationshipName"] == "boundaryExchange"]
    chk(all(r["$sourceId"] == b["$dtId"] and r["direction"] in ("inflow", "outflow") and isinstance(r["value"], float)
            and math.isfinite(r["value"]) and r["value"] >= 0 for r in ex),
        f"boundary exchanges run boundary -> asset with direction and nonnegative value ({len(ex)})")
    bb = [r for r in rels if r["$relationshipName"] == "boundedBy"]
    chk(len(bb) == 1 and bb[0]["$targetId"] == b["$dtId"], "site twin linked to the boundary with boundedBy")
    chk(set(b["stockIds"]) <= set(sids) and set(b["flowIds"]) <= set(fids) and all(b["stockIds"].values())
        and all(b["flowIds"].values()), "boundary stockIds/flowIds reference existing IDs, all true")
    # containment: tree, no cycles, single parent
    par = {}
    multi = False
    for r in rels:
        if r["$relationshipName"] == "spatiallyContains":
            multi |= r["$targetId"] in par
            par[r["$targetId"]] = r["$sourceId"]
    cyc = False
    for n in par:
        seen, x = set(), n
        while x in par:
            if x in seen:
                cyc = True
                break
            seen.add(x)
            x = par[x]
    chk(not cyc and not multi, "containment has no cycles and one parent per asset")
    site = bb[0]["$sourceId"] if bb else None
    chk(not next((t for t in assets if t["$dtId"] == site), {"stock": 1})["stock"], "no stocks attached to the site container twin")
    inside = set(par) | {site}
    onsite_sids = {sid for t in assets if t["$dtId"] in inside for sid in t["stock"]}
    chk(set(b["stockIds"]) == onsite_sids, "boundary stockIds = all stocks of contained (on-site) assets")
    cross = {fid for r in rels if r["$relationshipName"] == "flowsTo" and (r["$sourceId"] in inside or r["$targetId"] in inside)
             for fid in r["flow"]}
    chk(set(b["flowIds"]) == cross, "boundary flowIds = all flows with at least one end inside")
    chk(all(set(d) == {"flowUnit", "stockUnit", "flowToStockFactor"} for d in b["boundarySystemDefinition"].values())
        and len(b["boundarySystemDefinition"]) >= 1, f"boundarySystemDefinition entries: {sorted(b['boundarySystemDefinition'])}")
    # ledger agreement
    stock_by_id = {sid: s for t in assets for sid, s in t["stock"].items()}
    flow_by_id = {fid: f for r in rels if r["$relationshipName"] == "flowsTo" for fid, f in r["flow"].items()}
    agree = set(ledger["stocks"]) == set(stock_by_id) and set(ledger["flows"]) == set(flow_by_id) and \
        set(ledger["boundaryExchanges"]) == {r["$relationshipId"] for r in ex}
    agree = agree and all(ledger["stocks"][k]["opening"] == v["opening"] and ledger["stocks"][k]["closing"] == v["closing"]
                          for k, v in stock_by_id.items())
    agree = agree and all(ledger["flows"][k]["value"] == v["value"] for k, v in flow_by_id.items())
    agree = agree and all(ledger["boundaryExchanges"][r["$relationshipId"]]["value"] == r["value"] for r in ex)
    chk(agree, "ledger.json lists the same stocks, flows and exchanges with identical values")
    used_sys = {r["system"] for r in rels if "system" in r}
    chk(used_sys <= set(ledger["systemUnits"]), "every system name used on a relationship has units recorded in the ledger")
    return lines, ok


# ---- diagram (graphviz) ----------------------------------------------------
def fmt(v):
    a = abs(v)
    if a >= 1000:
        return f"{v:,.0f}"
    if a >= 100:
        return f"{v:.0f}"
    if a >= 10:
        return f"{v:.1f}"
    if a >= 0.1 or a == 0:
        return f"{v:.2f}"
    return f"{v:.2g}"


def diagram(G, path, systems=None, title="", rankdir="TB", size="8.5,10", aggregate=False):
    """Flow diagram: inputs / processes / outputs, off-site assets dashed. Exchanges with the
    environment are listed inside each box (in: / out:)."""
    col = {"InputTwin": "#dcebfb", "ProcessTwin": "#e3f6f1", "OutputTwin": "#fdebd9"}
    L = [f'digraph G {{ rankdir={rankdir}; size="{size}"; ratio=compress; nodesep=0.3; ranksep=0.45; '
         f'labelloc=t; label="{title}"; fontname="Helvetica"; fontsize=16;',
         'node [shape=box, style="filled,rounded", fontname="Helvetica", fontsize=11, color="#666666", penwidth=0.8];',
         'edge [fontname="Helvetica", fontsize=9, color="#666666", fontcolor="#191919", arrowsize=0.6, penwidth=0.9];']
    used = set()
    edges = defaultdict(list)
    for f in G.flows:
        if systems is None or f["system"] in systems:
            edges[(f["src"], f["dst"])].append(f)
            used |= {f["src"], f["dst"]}
    exch = [x for x in G.exchanges if systems is None or x["system"] in systems]
    used |= {x["twin"] for x in exch}
    xin, xout = defaultdict(list), defaultdict(list)
    for x in exch:
        (xin if x["direction"] == "inflow" else xout)[x["twin"]].append(f'{x["display"]} {fmt(x["value"])}')
    for t in used:
        tw = G.twins[t]
        role = tw["$metadata"]["$model"].split(":")[-1].split(";")[0]
        style = "filled,rounded" + ("" if G.onsite[t] else ",dashed")
        sub = "".join(f'<BR/><FONT POINT-SIZE="8.5" COLOR="#555555">&#8594; in: {v}</FONT>' for v in xin[t])
        sub += "".join(f'<BR/><FONT POINT-SIZE="8.5" COLOR="#555555">out &#8594;: {v}</FONT>' for v in xout[t])
        L.append(f'"{t}" [label=<<B>{tw["displayName"]}</B>{sub}>, fillcolor="{col[role]}", style="{style}"];')
    for (s, d), fl in edges.items():
        lab = "\\n".join(f'{f["display"]} {fmt(f["value"])}' for f in fl)
        if aggregate and len(fl) > 1:
            lab = f'{len(fl)} materials, {fmt(sum(f["value"] for f in fl))}'
        L.append(f'"{s}" -> "{d}" [label="{lab}"];')
    L.append("}")
    subprocess.run(["dot", "-Tpng", "-Gdpi=200", "-o", path], input="\n".join(L).encode(), check=True)
    return path


# ---- PDF report -------------------------------------------------------------
def build_pdf(path, title, subtitle, blocks):
    """blocks: list of ('h', text) | ('p', text) | ('b', [bullets]) | ('t', rows, colWidths|None) |
    ('img', path, width_mm) | ('pb',)"""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.lib.utils import ImageReader

    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.2, leading=12.6, spaceAfter=5)
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=14, spaceBefore=10, spaceAfter=6, keepWithNext=True)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=11, spaceBefore=8, spaceAfter=4, keepWithNext=True)
    cell = ParagraphStyle("cell", parent=body, fontSize=7.8, leading=9.6, spaceAfter=0)
    cellb = ParagraphStyle("cellb", parent=cell, fontName="Helvetica-Bold")
    ttl = ParagraphStyle("ttl", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=19, leading=23, alignment=0, spaceAfter=4)
    sub = ParagraphStyle("sub", parent=body, fontSize=10, textColor=colors.HexColor(INK2), spaceAfter=10)
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title=title)
    W = A4[0] - 36 * mm
    S = [Paragraph(title, ttl), Paragraph(subtitle, sub)]
    for b in blocks:
        k = b[0]
        if k == "h":
            S.append(Paragraph(b[1], h1))
        elif k == "h2":
            S.append(Paragraph(b[1], h2))
        elif k == "p":
            S.append(Paragraph(b[1], body))
        elif k == "b":
            for x in b[1]:
                S.append(Paragraph("&bull;&nbsp;" + x, ParagraphStyle("bl", parent=body, leftIndent=10, spaceAfter=2)))
            S.append(Spacer(1, 4))
        elif k == "t":
            rows = [[Paragraph(str(c), cellb if i == 0 else cell) for c in r] for i, r in enumerate(b[1])]
            cw = b[2] if len(b) > 2 and b[2] else None
            if cw:
                cw = [w * W / sum(cw) for w in cw]
            t = Table(rows, colWidths=cw, repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f0f0")),
                                   ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
            S += [t, Spacer(1, 7)]
        elif k == "img":
            iw, ih = ImageReader(b[1]).getSize()
            w = min(b[2] * mm, W)
            h = w * ih / iw
            if h > 225 * mm:
                w, h = w * 225 * mm / h, 225 * mm
            S += [Image(b[1], width=w, height=h), Spacer(1, 6)]
        elif k == "pb":
            S.append(PageBreak())

    def foot(c, d):
        c.setFont("Helvetica", 7.5)
        c.setFillColor(colors.HexColor(INK2))
        c.drawString(18 * mm, 9 * mm, title)
        c.drawRightString(A4[0] - 18 * mm, 9 * mm, f"page {d.page}")

    doc.build(S, onFirstPage=foot, onLaterPages=foot)


def stock_table(G, system=None):
    rows = [["Asset", "Stock", "Opening", "Closing", "Unit"]]
    for t, tw in G.twins.items():
        for sid, s in tw["stock"].items():
            if system is None or G.stock_system[sid] in system:
                rows.append([tw["displayName"], s["quantityName"], fmt(s["opening"]), fmt(s["closing"]), s["unit"]])
    return rows


def flow_table(G, system=None):
    rows = [["From", "To", "Flow", "Value", "Unit"]]
    for f in G.flows:
        if system is None or f["system"] in system:
            rows.append([G.twins[f["src"]]["displayName"], G.twins[f["dst"]]["displayName"], f["qname"], fmt(f["value"]), f["unit"]])
    for x in G.exchanges:
        if system is None or x["system"] in system:
            a = G.twins[x["twin"]]["displayName"]
            rows.append(["(environment)" if x["direction"] == "inflow" else a,
                         a if x["direction"] == "inflow" else "(environment)", x["qname"], fmt(x["value"]), x["unit"]])
    return rows


def write_outputs(G, here, extra_ledger, results, check_lines):
    models = json.load(open(os.path.join(here, "model.json")))
    graph = G.graph_json(models)
    ledger = G.ledger_json(extra_ledger)
    json.dump(graph, open(os.path.join(here, "graph.json"), "w"), indent=1)
    json.dump(ledger, open(os.path.join(here, "ledger.json"), "w"), indent=1)
    json.dump(results, open(os.path.join(here, "results.json"), "w"), indent=1)
    # re-read from disk and validate what was actually written
    graph = json.load(open(os.path.join(here, "graph.json")))
    ledger = json.load(open(os.path.join(here, "ledger.json")))
    s_lines, s_ok = validate_export(graph, ledger, {m["@id"] for m in models})
    b_lines, b_ok = G.balance_report()
    out = ["STRUCTURAL CHECKS ON EXPORTED graph.json / ledger.json (local; not an Azure import, not the official DTDL parser)"]
    out += s_lines + ["", "MASS / ENERGY BALANCES (inflows - outflows - stock change)"] + b_lines
    out += ["", "DESIGN AND PERFORMANCE CHECKS"] + check_lines
    open(os.path.join(here, "checks.txt"), "w").write("\n".join(out) + "\n")
    n_fail = sum(l.startswith("[FAIL]") for l in out)
    return graph, ledger, out, n_fail
