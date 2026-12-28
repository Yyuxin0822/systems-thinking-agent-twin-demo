#!/usr/bin/env python3
"""Build graph.json (Azure Digital Twins Explorer envelope) and ledger.json from calc_results.json.
Run after calc_design.py:  python3 scripts/build_export.py
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
R = json.load(open(os.path.join(ROOT, "calc_results.json")))
B = R["iteration_B"]; A = R["assumptions"]
P = "hotm-"; NS = "dtmi:com:example:"; SYS = "materials"; FU = "t/period"; SU = "t"
PERIOD = "2027-01-01/2028-12-31"

# key: (role, on_site, name, displayName)
TW = {
 "tankfarm": ("Input", True, "Existing tank farm: 8 steel tanks, concrete tank pads, bund floor and bund walls", "Tank farm and bunds"),
 "yard": ("Input", True, "Existing concrete hardstand, asphalt roads, separator pits, pipe trenches, pipework and loading gantry", "Hardstand, roads, pipework"),
 "buildings": ("Input", True, "Existing terminal buildings: office, workshop and pump house (1,500 m2 GFA)", "Terminal buildings"),
 "supplier": ("Input", False, "Off-site building-product suppliers delivering new park materials (only the share that becomes waste is recorded)", "Materials suppliers"),
 "decon": ("Process", True, "Steel decontamination and cutting pad (tank degassing, hot/cold cutting, scrap loading)", "Steel decon/cutting pad"),
 "salvage": ("Process", True, "Slab saw-cutting and salvage yard for whole-element reuse", "Slab salvage yard"),
 "crusher": ("Process", True, "Mobile jaw crusher, overband magnet, three-deck screen and segregated stockpile yard (5,000 m2)", "Crushing & screening yard"),
 "compound": ("Process", True, "Construction waste segregation compound (labelled skips for timber, packaging, plasterboard, mixed)", "Waste segregation compound"),
 "capbreak": ("Output", True, "Capillary-break and drainage layer of coarse recycled concrete aggregate under the clean soil cover of planted areas", "Capillary-break layer"),
 "subbase": ("Output", True, "Path and plaza sub-base of graded recycled concrete aggregate", "Path and plaza sub-base"),
 "landform": ("Output", True, "Viewing mound and flood-resilience grade raise built of recycled engineered fill", "Landform engineered fill"),
 "gabion": ("Output", True, "Gabion seat and retaining walls filled with oversize crushed concrete", "Gabion walls"),
 "features": ("Output", True, "Salvaged-element landscape features: saw-cut slab paving and seating, tank-plate edging and screens", "Salvaged slab/steel features"),
 "mill": ("Output", False, "Off-site electric-arc-furnace steel mill (via scrap merchant)", "EAF steel mill"),
 "asphaltplant": ("Output", False, "Off-site asphalt plant taking reclaimed asphalt pavement", "Asphalt plant (RAP)"),
 "recycler": ("Output", False, "Off-site licensed aggregate recycler taking surplus recycled concrete aggregate", "Aggregate recycler"),
 "mrf": ("Process", False, "Off-site materials recovery facility for timber, packaging and mixed construction waste", "Materials recovery facility"),
 "landfill": ("Output", False, "Off-site licensed non-hazardous landfill", "Landfill"),
 "haz": ("Output", False, "Off-site licensed hazardous waste treatment and disposal facility", "Hazardous waste facility"),
}
MAT = {  # material -> (quantityName, displayName, fate)
 "concrete": ("Demolition concrete and masonry", "Demolition concrete", "to_processing"),
 "concrete_slab": ("Saw-cut concrete slab elements", "Saw-cut slabs", "reuse"),
 "steel": ("Structural, tank and pipework steel", "Demolition steel", "to_processing"),
 "steel_plate": ("Cleaned tank steel plate for reuse", "Reused steel plate", "reuse"),
 "steel_scrap": ("Cleaned steel scrap", "Steel scrap", "recycling"),
 "steel_residue": ("Oily scale, coatings and sludge-fouled steel residue", "Steel cleaning residue", "hazardous"),
 "rebar": ("Reinforcing steel recovered by magnet", "Recovered rebar", "recycling"),
 "asphalt": ("Cold-milled reclaimed asphalt pavement", "Reclaimed asphalt", "recycling"),
 "timber": ("Demolition timber", "Timber", "to_processing"),
 "mixed": ("Mixed non-hazardous demolition waste", "Mixed demolition waste", "to_processing"),
 "newbuild": ("Park construction waste (offcuts, packaging, surplus)", "Park construction waste", "to_processing"),
 "acm": ("Asbestos-containing materials", "Asbestos materials", "hazardous"),
 "stained_concrete": ("Oil-stained concrete scabblings", "Oil-stained scabblings", "hazardous"),
 "rca_coarse": ("Recycled concrete aggregate 20-75 mm", "RCA 20-75 mm", "recycling"),
 "rca_graded": ("Recycled concrete aggregate 0-40 mm graded sub-base", "RCA 0-40 mm sub-base", "recycling"),
 "rca_oversize": ("Crushed concrete 75-150 mm gabion stone", "Gabion stone 75-150 mm", "recycling"),
 "rca_fill": ("Recycled concrete aggregate engineered fill", "RCA engineered fill", "backfilling"),
 "rca_surplus": ("Surplus recycled concrete aggregate", "Surplus RCA", "recycling"),
 "crusher_residue": ("Crusher rejects (wood, plastic, clay lumps)", "Crusher rejects", "landfill"),
 "mrf_residue": ("Materials recovery facility residue", "MRF residue", "landfill"),
}
STOCK_NAMES = {"concrete": ("In-situ concrete and masonry", "Concrete in place"), "steel": ("In-situ steel", "Steel in place"),
 "asphalt": ("In-situ asphalt pavement", "Asphalt in place"), "timber": ("In-situ timber", "Timber in place"),
 "mixed": ("In-situ mixed fit-out and finishes", "Mixed fit-out in place"), "acm": ("In-situ asbestos-containing materials", "Asbestos in place")}

flows = B["flows"]
stocks = {}      # twin -> {stockId: record}
qledger = {}
def add_stock(tw, sid, qn, dn, op, cl, basis, extra=None):
    stocks.setdefault(tw, {})[sid] = dict(quantityName=qn, displayName=dn, opening=float(op), closing=float(cl), unit=SU)
    qledger[sid] = dict(kind="stock", twin=P + tw, insideBoundary=TW[tw][1], openingAt="2027-01-01", closingAt="2028-12-31", basis=basis, **(extra or {}))

for tw in ("tankfarm", "yard", "buildings"):
    for m, v in B["inventory"][tw].items():
        add_stock(tw, f"{P}stk-{tw}-{m}", STOCK_NAMES[m][0], STOCK_NAMES[m][1], v, 0.0,
                  "assumed pre-demolition inventory (geometry x density, see assumptions); all removed by period end", dict(evidence="assumption"))
add_stock("crusher", P + "stk-crusher-feed", "Unprocessed concrete feed stockpile", "Feed stockpile", 0, 0,
          "yard empty at start and cleared at end; peak from monthly schedule simulation",
          dict(evidence="calculation", peakTotalYardStock_t=R["schedule"]["peak_stock_t"], yardCapacity_m2=A["yard_m2"]))
add_stock("crusher", P + "stk-crusher-product", "Recycled aggregate product stockpiles", "Product stockpiles", 0, 0,
          "yard empty at start and cleared at end; peak from monthly schedule simulation", dict(evidence="calculation"))
add_stock("decon", P + "stk-decon-steel", "Steel awaiting cleaning and cutting", "Steel on pad", 0, 0, "pad cleared at end", dict(evidence="assumption"))
add_stock("salvage", P + "stk-salvage-slabs", "Saw-cut slabs awaiting placement", "Slabs in yard", 0, 0, "yard cleared at end", dict(evidence="assumption"))
add_stock("compound", P + "stk-compound-skips", "Segregated waste held in skips", "Waste in skips", 0, 0, "skips emptied at end", dict(evidence="assumption"))
SINK = {"capbreak": ("Recycled aggregate incorporated in capillary-break layer", "RCA in capillary break"),
        "subbase": ("Recycled aggregate incorporated in sub-base", "RCA in sub-base"),
        "landform": ("Recycled fill incorporated in landform", "RCA fill in landform"),
        "gabion": ("Crushed concrete incorporated in gabions", "Stone in gabions")}
for tw, (qn, dn) in SINK.items():
    add_stock(tw, f"{P}stk-{tw}-rca", qn, dn, 0, B["placed"][tw], "placed mass = min(geometric capacity, available product)",
              dict(evidence="calculation", capacity_t=B["cap"][tw]))
fin = lambda dst, m: sum(f["t"] for f in flows if f["dst"] == dst and f["material"] == m)
add_stock("features", P + "stk-features-slab", "Saw-cut slabs incorporated in paving and seating", "Slabs in features", 0, fin("features", "concrete_slab"), "assumed salvage quantity", dict(evidence="assumption"))
add_stock("features", P + "stk-features-steel", "Tank plate incorporated in edging and screens", "Steel plate in features", 0, fin("features", "steel_plate"), "assumed salvage quantity", dict(evidence="assumption"))

twins = [{"$dtId": P + "site", "$metadata": {"$model": NS + "ProcessTwin;2"}, "name": "Former harbor oil terminal site under conversion to public park (2.6 ha)",
          "displayName": "Harbor park site (2.6 ha)", "system": SYS}]
for k, (role, on, name, dn) in TW.items():
    t = {"$dtId": P + k, "$metadata": {"$model": f"{NS}{role}Twin;2"}, "name": name, "displayName": dn, "system": SYS}
    if k in stocks: t["stock"] = stocks[k]
    twins.append(t)
BID = P + "boundary"
rels = [{"$relationshipId": P + "rel-site-boundedBy", "$sourceId": P + "site", "$targetId": BID, "$relationshipName": "boundedBy"}]
for k, v in TW.items():
    if v[1]:
        rels.append({"$relationshipId": f"{P}rel-contains-{k}", "$sourceId": P + "site", "$targetId": P + k, "$relationshipName": "spatiallyContains"})
pairs = {}
for f in flows: pairs.setdefault((f["src"], f["dst"]), []).append(f)
flow_ids = {}
MONTHS = {"capbreak": "months 9-12", "subbase": "months 11-14", "landform": "months 5-9", "gabion": "month 12", "recycler": "months 6-9",
          "crusher": "months 3-8 (demolition); crushing months 4-10"}
for (s, d), fl in pairs.items():
    fm = {}
    for f in fl:
        fid = f"{P}flw-{s}-{d}-{f['material'].replace('_', '')}"
        qn, dn, fate = MAT[f["material"]]
        fm[fid] = dict(quantityName=qn, displayName=dn, value=float(f["t"]), unit=FU)
        inside = TW[s][1] or TW[d][1]
        flow_ids[fid] = inside
        qledger[fid] = dict(kind="flow", source=P + s, target=P + d, material=f["material"], fate=fate, crossesBoundary=TW[s][1] != TW[d][1],
                            atLeastOneEndInside=inside, timeBasis="total over boundary period " + PERIOD, timing=MONTHS.get(d, MONTHS.get(s, "within period")),
                            evidence="calculation from assumed inventory (scripts/calc_design.py)")
    rels.append({"$relationshipId": f"{P}rel-flow-{s}-{d}", "$sourceId": P + s, "$targetId": P + d, "$relationshipName": "flowsTo",
                 "name": f"{TW[s][3]} to {TW[d][3]}", "system": SYS, "flow": fm})
boundary = {"$dtId": BID, "$metadata": {"$model": NS + "SpatiotemporalBoundary;2"},
            "spaceExtent": "2.6 ha (26,000 m2) former harbor oil terminal parcel to the quay edge, humid subtropical climate (Koeppen Cfa); surface to formation level",
            "period": PERIOD, "isEnvironment": True,
            "stockIds": {sid: True for sid, q in qledger.items() if q["kind"] == "stock" and q["insideBoundary"]},
            "flowIds": {fid: True for fid, ins in flow_ids.items() if ins},
            "boundarySystemDefinition": {SYS: {"flowUnit": FU, "stockUnit": SU, "flowToStockFactor": 1.0}}}
twins.append(boundary)
graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": json.load(open(os.path.join(ROOT, "model.json"))),
         "digitalTwinsGraph": {"digitalTwins": twins, "relationships": rels}}
json.dump(graph, open(os.path.join(ROOT, "graph.json"), "w"), indent=1)

sch = R["schedule"]; see = R["see"]
ledger = {
 "design": "Harbor oil terminal to public park - materials system (construction waste diversion)",
 "model": "Claude Fable 5.2 (claude-fable-5-2)", "date": "2026-12-28", "idPrefix": P, "boundaryId": BID, "period": PERIOD,
 "units": {"system": SYS, "flowUnit": FU, "stockUnit": SU, "flowToStockFactor": 1.0,
           "massBasis": "tonnes as weighed at point of generation (weighbridge / load-cell bucket); flows are totals over the 24-month period"},
 "systemUnits": {},
 "goal": {"statement": "Divert 20,100 t of construction waste from landfill", "target_t": R["goal_t"]},
 "kpis": [
  {"id": "K1", "name": "Construction waste diverted from landfill", "target": ">= 20100 t over the period", "value": B["diverted"], "unit": "t",
   "definition": "Non-hazardous construction and demolition waste arising inside the boundary that is reused on site, incorporated in park works, or delivered to an off-site recycler, net of off-site sorting residue. Hazardous consignments, landfill residues, materials retained in place and soil are not counted."},
  {"id": "K2", "name": "Share of diverted mass in reuse or recycling-grade applications (not backfilling)", "target": ">= 0.667", "value": round(B["nonbackfill_share"], 4), "unit": "fraction"},
  {"id": "K3", "name": "Share of diverted mass kept on site", "target": ">= 0.80", "value": round(B["onsite_share"], 4), "unit": "fraction"},
  {"id": "K4", "name": "Non-hazardous diversion rate", "target": "reported, no target set", "value": round(B["diversion_rate"], 4), "unit": "fraction"}],
 "totals_t": {k: B[k] for k in ("generated", "non_haz_generated", "diverted", "onsite", "offsite_rec", "landfill", "haz", "backfill", "surplus", "feed", "rca", "rebar")},
 "iterations": [
  {"id": "A", "description": "Whole oil-stained slabs consigned as hazardous; timber, mixed and park construction waste in one unsorted skip stream to landfill; no element salvage",
   "diverted_t": R["iteration_A"]["diverted"], "landfill_t": R["iteration_A"]["landfill"], "hazardous_t": R["iteration_A"]["haz"], "goalMet": R["iteration_A"]["diverted"] >= R["goal_t"]},
  {"id": "B", "description": "Adopted. Stained surfaces scabbled 25 mm so the slab body is recyclable; source segregation and MRF; slab and tank-plate salvage; recycling-grade sinks filled before landform fill",
   "diverted_t": B["diverted"], "landfill_t": B["landfill"], "hazardous_t": B["haz"], "goalMet": B["diverted"] >= R["goal_t"]}],
 "capacities": {
  "sinkCapacity_t": B["cap"], "crusherCapacity_t_per_month": sch["crusher_capacity_t_month"], "peakDemolitionFeed_t_per_month": sch["peak_month_demand_t"],
  "yardArea_m2": A["yard_m2"], "yardAreaNeededAtPeak_m2": sch["yard_area_needed_m2"], "peakYardStock_t": sch["peak_stock_t"],
  "coarseFractionNeeded": round(B["coarse_needed"], 4), "coarseFractionAchievable_assumed": A["coarse_fraction_achievable"]},
 "schedule": sch["rows"],
 "see": dict(see, note="Indicative only: unit rates, haul distances and emission factors are labelled assumptions, not quotes or measured data. Steel recycling credit, demolition cost and off-site gate fees are excluded."),
 "sensitivity": {"diverted_t_by_arisings_scale": R["sensitivity_diverted_t_by_arisings_scale"], "breakevenArisingsScale": R["breakeven_arisings_scale"]},
 "assumptions": A,
 "quantities": qledger,
 "unresolved": [
  {"id": P + "unres-moisture", "asset": P + "crusher", "direction": "inflow", "system": SYS, "quantity": "Rainwater absorbed by stockpiles (humid subtropical wet season)", "unit": FU,
   "reason": "No moisture monitoring data; recycled aggregate can gain several percent by mass when wet. Masses are fixed at the point of generation so the KPI is unaffected, but placed-mass weighbridge tickets will not close against generation tickets without a moisture correction. Affects: crusher yard balance (complete on generation basis only)."},
  {"id": P + "unres-dust", "asset": P + "crusher", "direction": "outflow", "system": SYS, "quantity": "Fugitive dust from crushing, screening and stockpiles", "unit": FU,
   "reason": "Not estimated; expected well below weighbridge resolution with water suppression. Affects: crusher yard balance and the air-quality check (untested)."},
  {"id": P + "unres-offsite-stocks", "asset": P + "mrf", "direction": "outflow", "system": SYS, "quantity": "Recovered materials leaving the MRF to end markets", "unit": FU,
   "reason": "End markets are not identified; recovered mass is inferred as MRF input minus residue using assumed recovery rates. Off-site twins carry no stocks and are not balanced, except the MRF residue split."}],
 "schemaLimitations": [
  "StockRecord has opening and closing only: peak stockpile level, capacity and monthly profile are held in ledger.capacities and ledger.schedule. Extension needed: capacity and peak fields or a linked time-series record.",
  "Quantity (flow record) has no fate or timing field: diversion fate (reuse, recycling, backfilling, landfill, hazardous) and placement months are held in ledger.quantities by flowId. Extension needed: a fate enum and a period field on the flow record.",
  "No field for material class or evidence grade on stock or flow records: held in ledger.quantities.",
  "Materials retained in place (quay apron, granular pavement sub-base, piles) are waste prevention and are not stocks of this system; listed in README only."],
}
json.dump(ledger, open(os.path.join(ROOT, "ledger.json"), "w"), indent=1)
print("twins", len(twins), "relationships", len(rels), "stocks", sum(len(v) for v in stocks.values()), "flows", len(flow_ids))
