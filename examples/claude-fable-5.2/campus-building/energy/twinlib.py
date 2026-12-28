"""Shared helper for the campus-building designs: collects twins, stocks, flows and
boundary exchanges, then writes the Azure Digital Twins Explorer graph.json and ledger.json.
Uses the bundled model.json definitions of the environmental-metabolism-modeling skill unchanged."""
import json, math, os, re

NS = "dtmi:com:example:"
ROLE = {"input": NS + "InputTwin;2", "process": NS + "ProcessTwin;2", "output": NS + "OutputTwin;2"}
BOUNDARY_MODEL = NS + "SpatiotemporalBoundary;2"
KEY_RE = re.compile(r"^[A-Za-z0-9_]+$")


def r6(x):
    """Round for export; keeps balances exact to 1e-6."""
    return round(float(x), 6)


class Design:
    def __init__(self, prefix, space, period, requested, support_units=None):
        self.P = prefix                      # e.g. "cb-en"
        self.K = prefix.replace("-", "_")    # key prefix for stock/flow ids
        self.space, self.period = space, period
        self.requested = requested           # system -> dict(flowUnit, stockUnit, flowToStockFactor)
        self.support_units = support_units or {}
        self.twins, self.contain = {}, []
        self.rels = {}                       # (src,dst,system) -> dict
        self.exchanges, self.unresolved_list = [], []
        self.led_stock, self.led_flow, self.led_exch = {}, {}, {}
        self.boundary_id = f"{prefix}-boundary"
        self.site = None
        self.assumptions, self.limitations, self.kpis, self.notes = [], [], [], {}

    # ---- assets -------------------------------------------------------------
    def twin(self, key, role, name, display, system, onsite=True, parent=None, note=None):
        tid = f"{self.P}-{key}"
        if tid in self.twins:
            return tid
        assert len(display) <= 30, display
        self.twins[tid] = dict(role=role, name=name, displayName=display, system=system,
                               onsite=onsite, stock={}, note=note)
        if parent:
            self.contain.append((parent, tid))
        return tid

    def set_site(self, tid):
        self.site = tid

    def _unit_ok(self, system, unit, kind):
        d = self.requested.get(system) or self.support_units.get(system)
        assert d, f"system {system} has no unit definition"
        assert unit == d[kind], f"{system}: {unit} != {d[kind]}"

    # ---- quantities ---------------------------------------------------------
    def stock(self, twin, key, qname, display, opening, closing, unit, system, **meta):
        sid = f"{self.K}_s_{key}"
        assert KEY_RE.match(sid) and sid not in self.led_stock, sid
        assert len(display) <= 30, display
        self._unit_ok(system, unit, "stockUnit")
        self.twins[twin]["stock"][sid] = dict(quantityName=qname, displayName=display,
                                              opening=r6(opening), closing=r6(closing), unit=unit)
        self.led_stock[sid] = dict(twin=twin, system=system, quantityName=qname, opening=r6(opening),
                                   closing=r6(closing), unit=unit,
                                   insideBoundary=self.twins[twin]["onsite"], **meta)
        return sid

    def flow(self, src, dst, key, qname, display, value, unit, system, **meta):
        fid = f"{self.K}_f_{key}"
        assert KEY_RE.match(fid) and fid not in self.led_flow, fid
        assert len(display) <= 30, display
        assert value >= 0 and math.isfinite(value), (fid, value)
        assert src in self.twins and dst in self.twins and src != dst, (src, dst)
        self._unit_ok(system, unit, "flowUnit")
        rk = (src, dst, system)
        if rk not in self.rels:
            n = len(self.rels) + 1
            self.rels[rk] = dict(id=f"{self.P}-flow-{n:03d}", flow={}, names=[])
        self.rels[rk]["flow"][fid] = dict(quantityName=qname, displayName=display, value=r6(value), unit=unit)
        self.rels[rk]["names"].append(qname)
        ins = self.twins[src]["onsite"], self.twins[dst]["onsite"]
        status = "internal" if all(ins) else ("crosses boundary" if any(ins) else "outside boundary")
        self.led_flow[fid] = dict(relationshipId=self.rels[rk]["id"], source=src, target=dst, system=system,
                                  quantityName=qname, value=r6(value), unit=unit, boundaryStatus=status, **meta)
        return fid

    def exchange(self, twin, key, direction, qname, display, value, unit, system, **meta):
        assert direction in ("inflow", "outflow") and value >= 0 and math.isfinite(value)
        assert self.twins[twin]["onsite"], "boundaryExchange only for on-site assets"
        assert len(display) <= 30, display
        self._unit_ok(system, unit, "flowUnit")
        xid = f"{self.P}-x-{key}"
        assert xid not in self.led_exch, xid
        self.exchanges.append(dict(id=xid, twin=twin, direction=direction, system=system,
                                   quantityName=qname, displayName=display, value=r6(value), unit=unit))
        self.led_exch[xid] = dict(asset=twin, direction=direction, system=system, quantityName=qname,
                                  value=r6(value), unit=unit, **meta)
        return xid

    def unresolved(self, key, asset, direction, system, quantity, unit, reason, affects):
        self.unresolved_list.append(dict(id=f"{self.P}-u-{key}", asset=asset, direction=direction, system=system,
                                         quantity=quantity, unit=unit, reason=reason, affectedCheck=affects))

    def kpi(self, **k):
        self.kpis.append(k)

    # ---- export -------------------------------------------------------------
    def graph(self, models):
        tw, rel = [], []
        b = {"$dtId": self.boundary_id, "$metadata": {"$model": BOUNDARY_MODEL},
             "spaceExtent": self.space, "period": self.period, "isEnvironment": True,
             "stockIds": {s: True for s, v in self.led_stock.items() if v["insideBoundary"]},
             "flowIds": {f: True for f, v in self.led_flow.items() if v["boundaryStatus"] != "outside boundary"},
             "boundarySystemDefinition": self.requested}
        tw.append(b)
        for tid, t in self.twins.items():
            d = {"$dtId": tid, "$metadata": {"$model": ROLE[t["role"]]}, "name": t["name"],
                 "displayName": t["displayName"], "system": t["system"]}
            if t["stock"]:
                d["stock"] = t["stock"]
            tw.append(d)
        rel.append({"$relationshipId": f"{self.P}-bounded-001", "$sourceId": self.site,
                    "$targetId": self.boundary_id, "$relationshipName": "boundedBy"})
        for i, (p, c) in enumerate(self.contain, 1):
            rel.append({"$relationshipId": f"{self.P}-contains-{i:03d}", "$sourceId": p, "$targetId": c,
                        "$relationshipName": "spatiallyContains"})
        for (s, d, sysname), r in self.rels.items():
            nm = "; ".join(r["names"])
            rel.append({"$relationshipId": r["id"], "$sourceId": s, "$targetId": d,
                        "$relationshipName": "flowsTo", "name": nm, "system": sysname, "flow": r["flow"]})
        for x in self.exchanges:
            rel.append({"$relationshipId": x["id"], "$sourceId": self.boundary_id, "$targetId": x["twin"],
                        "$relationshipName": "boundaryExchange", "direction": x["direction"],
                        "system": x["system"], "quantityName": x["quantityName"],
                        "displayName": x["displayName"], "value": x["value"], "unit": x["unit"]})
        return {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": models,
                "digitalTwinsGraph": {"digitalTwins": tw, "relationships": rel}}

    def ledger(self, header):
        return dict(header, boundary=dict(id=self.boundary_id, spaceExtent=self.space, period=self.period,
                                          siteTwin=self.site),
                    requestedSystems=self.requested, systemUnits=self.support_units,
                    twins={t: dict(role=v["role"], system=v["system"], insideBoundary=v["onsite"],
                                   **({"note": v["note"]} if v["note"] else {})) for t, v in self.twins.items()},
                    assumptions=self.assumptions, schemaLimitations=self.limitations,
                    stocks=self.led_stock, flows=self.led_flow, boundaryExchanges=self.led_exch,
                    unresolved=self.unresolved_list, kpis=self.kpis, notes=self.notes)

    def export(self, folder, header, results):
        here = os.path.dirname(os.path.abspath(__file__))
        models = json.load(open(os.path.join(here, "model.json")))
        for name, obj in (("graph.json", self.graph(models)), ("ledger.json", self.ledger(header)),
                          ("results.json", results)):
            with open(os.path.join(folder, name), "w") as f:
                json.dump(obj, f, indent=1, allow_nan=False)
                f.write("\n")
