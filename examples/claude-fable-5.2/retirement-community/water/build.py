"""Build graph.json (Azure Digital Twins Explorer import file) and ledger.json from results.json.
Run after design.py:  python3 build.py
"""
import json
R = json.load(open("results.json"))
P = R["params"]; EV = ["2yr", "10yr", "100yr"]
EVN = {"2yr": "2-year", "10yr": "10-year", "100yr": "100-year"}
NS = "dtmi:com:example:"; PRE = "rcw-"; SYS = "water"; PK = "water-peak-rate"
B = PRE + "boundary"
r3 = lambda v: round(float(v), 3)

twins = [
    ("site", "Process", "Retirement community site (8 ha development parcel)", "Retirement site 8 ha"),
    ("offsite-land", "Input", "Neighboring upslope land draining onto the site (off-site, 39.0 ha by calibration)", "Neighboring land"),
    ("roofs", "Input", "Building roofs (residences, commons; 1.40 ha)", "Building roofs"),
    ("pavement", "Input", "Conventional paved roads and drives (0.90 ha)", "Roads and drives"),
    ("permeable-pavement", "Process", "Permeable pavement parking bays, paths and patios with stone reservoir (0.60 ha)", "Permeable pavement"),
    ("landscape", "Input", "Lawns, gardens and tree planting (remaining pervious site area)", "Lawns and gardens"),
    ("bioretention", "Process", "Bioretention rain-garden cells with raised underdrain (0.24 ha total)", "Rain gardens"),
    ("interceptor-swale", "Process", "Vegetated interceptor swale carrying off-site run-on to the basin (215 m)", "Interceptor swale"),
    ("basin", "Process", "Detention basin with shallow wetland permanent pool and sediment forebay", "Detention basin"),
    ("outlet-structure", "Process", "Three-stage outlet control wall and 1.05 m outlet barrel", "Outlet structure"),
    ("spillway", "Process", "Emergency overflow spillway (20 m armored crest)", "Emergency spillway"),
    ("receiving-stream", "Output", "Downstream receiving channel at the site outlet (off-site)", "Receiving channel"),
]
ONSITE = [t[0] for t in twins if t[0] not in ("site", "offsite-land", "receiving-stream")]

stock = {t[0]: {} for t in twins}
ledger_stocks, ledger_flows, ledger_ex = {}, {}, {}
flow_links = {}        # (src, dst, system) -> {flowId: record}
exchanges = []


def add_stock(asset, sid, qn, dn, opening, closing, **meta):
    assert len(dn) <= 30, dn
    stock[asset][PRE + sid] = dict(quantityName=qn, displayName=dn, opening=r3(opening), closing=r3(closing), unit="m3")
    ledger_stocks[PRE + sid] = dict(asset=PRE + asset, opening=r3(opening), closing=r3(closing), unit="m3", **meta)


def add_flow(src, dst, fid, qn, dn, value, unit="m3/event", system=SYS, **meta):
    assert len(dn) <= 30, dn
    flow_links.setdefault((src, dst, system), {})[PRE + fid] = dict(quantityName=qn, displayName=dn, value=r3(value), unit=unit)
    ledger_flows[PRE + fid] = dict(source=PRE + src, target=PRE + dst, system=system, value=r3(value), unit=unit, **meta)


def add_ex(asset, xid, direction, qn, dn, value, **meta):
    assert len(dn) <= 30, dn
    exchanges.append({"$relationshipId": PRE + xid, "$sourceId": B, "$targetId": PRE + asset,
                      "$relationshipName": "boundaryExchange", "direction": direction, "system": SYS,
                      "quantityName": qn, "displayName": dn, "value": r3(value), "unit": "m3/event"})
    ledger_ex[PRE + xid] = dict(asset=PRE + asset, direction=direction, value=r3(value), unit="m3/event", **meta)


CN_METHOD = "NRCS curve-number excess routed with gamma unit hydrograph (design.py)"
for e in EV:
    d = R["events"][e]; v = d["vol_m3"]; rain = d["rain_m3"]; n = EVN[e]; s = d["stock_m3"]; pk = d["peak_m3s"]
    period = f"{n} 24-h design storm, t = 0-72 h"
    m = dict(event=e, period=period, basis="calculated")
    # ---- flows between assets (volumes over the 72-h window)
    add_flow("offsite-land", "interceptor-swale", f"f-runon-{e}", f"Off-site run-on volume, {n} storm", f"Run-on {e}", v["runon"], method=CN_METHOD, **m)
    add_flow("interceptor-swale", "basin", f"f-swale-basin-{e}", f"Swale discharge to basin forebay, {n} storm", f"Swale to basin {e}", v["swale_out"], method="run-on plus swale-surface runoff, no attenuation credited", **m)
    add_flow("roofs", "bioretention", f"f-roof-bio-{e}", f"Roof runoff to rain gardens, {n} storm", f"Roof runoff {e}", v["roof"], method=CN_METHOD, **m)
    add_flow("pavement", "bioretention", f"f-pave-bio-{e}", f"Road and drive runoff to rain gardens, {n} storm", f"Road runoff {e}", v["pave"], method=CN_METHOD, **m)
    add_flow("bioretention", "basin", f"f-bio-basin-{e}", f"Rain-garden underdrain and overflow to basin, {n} storm", f"Rain garden outflow {e}", v["bio_out"], method="bucket model: underdrain %.1f m3 + overflow %.1f m3" % (v["bio_underdrain"], v["bio_overflow"]), **m)
    add_flow("permeable-pavement", "basin", f"f-pp-basin-{e}", f"Permeable pavement reservoir overflow to basin, {n} storm", f"Pavement overflow {e}", v["pp_out"], method="bucket model; computed value (reservoir does not fill), not a placeholder", **m)
    add_flow("landscape", "basin", f"f-land-basin-{e}", f"Lawn and garden runoff to basin, {n} storm", f"Lawn runoff {e}", v["land"], method=CN_METHOD, **m)
    add_flow("basin", "outlet-structure", f"f-basin-outlet-{e}", f"Basin release through outlet openings, {n} storm", f"Basin release {e}", v["basin_out"], method="level-pool routing", **m)
    add_flow("outlet-structure", "receiving-stream", f"f-outlet-stream-{e}", f"Controlled discharge to receiving channel, {n} storm", f"Site discharge {e}", v["basin_out"], method="pass-through, no storage in structure", **m)
    add_flow("basin", "spillway", f"f-basin-spill-{e}", f"Basin overflow to emergency spillway, {n} storm", f"Spillway inflow {e}", v["spill"], method="level-pool routing; computed value (water level stays below crest)", **m)
    add_flow("spillway", "receiving-stream", f"f-spill-stream-{e}", f"Spillway discharge to receiving channel, {n} storm", f"Spillway flow {e}", v["spill"], method="pass-through; computed value", **m)
    # ---- peak rates (separate system: m3/s, not additive, not balanced)
    mp = dict(event=e, period=period, basis="calculated", note="instantaneous peak rate; peaks at different times do not add")
    add_flow("offsite-land", "interceptor-swale", f"p-runon-{e}", f"Peak off-site run-on rate, {n} storm", f"Run-on peak {e}", pk["runon"], "m3/s", PK, peak_time_h=r3(d["peak_time_h"]["runon"]), **mp)
    add_flow("interceptor-swale", "basin", f"p-swale-basin-{e}", f"Peak swale discharge rate to basin, {n} storm", f"Swale peak {e}", pk["swale_out"], "m3/s", PK, **mp)
    add_flow("basin", "outlet-structure", f"p-basin-outlet-{e}", f"Peak basin release rate, {n} storm", f"Release peak {e}", pk["outlet"], "m3/s", PK, **mp)
    add_flow("outlet-structure", "receiving-stream", f"p-outlet-stream-{e}", f"Peak post-development discharge at site outlet, {n} storm (goal KPI)", f"Outlet peak {e}", pk["outlet"], "m3/s", PK, peak_time_h=r3(d["peak_time_h"]["outlet"]), **mp)
    # ---- boundary exchanges: rainfall in
    for asset, key, lab in [("roofs", "roofs", "roofs"), ("pavement", "pavement", "roads"), ("permeable-pavement", "permeable", "perm. pavement"),
                            ("landscape", "landscape", "lawns"), ("bioretention", "bioretention", "rain gardens"),
                            ("interceptor-swale", "swale", "swale"), ("basin", "basin_parcel", "basin")]:
        add_ex(asset, f"x-rain-{asset}-{e}", "inflow", f"Rainfall on {twins[[t[0] for t in twins].index(asset)][3].lower()}, {n} storm", f"Rain on {lab} {e}", rain[key],
               event=e, period=period, basis="assumed design depth %.0f mm x area %.0f m2" % (d["storm_depth_mm"], d["areas_m2"][key]))
    # ---- boundary exchanges: losses out (independent of routed volumes: rain minus CN excess)
    def cn_loss(key, cn):
        S = 25400.0 / cn - 254.0; Pm = d["storm_depth_mm"]; Q = (Pm - 0.2 * S) ** 2 / (Pm + 0.8 * S) if Pm > 0.2 * S else 0.0
        return (Pm - Q) / 1000.0 * d["areas_m2"][key]
    mm = dict(event=e, period=period, basis="calculated from curve number")
    add_ex("roofs", f"x-loss-roofs-{e}", "outflow", f"Roof wetting and evaporation loss, {n} storm", f"Roof wetting loss {e}", cn_loss("roofs", P["cn_roof"]), **mm)
    add_ex("pavement", f"x-loss-pavement-{e}", "outflow", f"Pavement depression storage and evaporation loss, {n} storm", f"Road wetting loss {e}", cn_loss("pavement", P["cn_pavement"]), **mm)
    add_ex("landscape", f"x-loss-landscape-{e}", "outflow", f"Infiltration and interception on lawns and gardens, {n} storm", f"Lawn infiltration {e}", cn_loss("landscape", P["cn_landscape"]), **mm)
    add_ex("interceptor-swale", f"x-loss-swale-{e}", "outflow", f"Infiltration of direct rainfall on swale, {n} storm", f"Swale infiltration {e}", cn_loss("swale", P["cn_swale"]), **mm)
    mb = dict(event=e, period=period, basis="calculated, bucket model at %.1f mm/h subsoil rate" % P["subsoil_exfiltration_mm_h"])
    add_ex("bioretention", f"x-exf-bioretention-{e}", "outflow", f"Rain-garden exfiltration to subsoil, {n} storm", f"Rain garden seepage {e}", v["bio_exfiltration"], **mb)
    add_ex("permeable-pavement", f"x-exf-permeable-{e}", "outflow", f"Permeable pavement exfiltration to subsoil, {n} storm", f"Pavement seepage {e}", v["pp_exfiltration"], **mb)
    # ---- stocks
    add_stock("bioretention", f"s-bio-{e}", f"Water held in rain-garden ponding, media and sump, {n} storm", f"Rain garden water {e}", 0.0, s["bio_close"],
              event=e, period=period, capacity_m3=r3(R["lid"]["bio_capacity_m3"]), peak_m3=r3(s["bio_peak"]), basis="calculated; opening assumed drained")
    add_stock("permeable-pavement", f"s-pp-{e}", f"Water held in permeable pavement stone reservoir, {n} storm", f"Pavement reservoir {e}", 0.0, s["pp_close"],
              event=e, period=period, capacity_m3=r3(R["lid"]["pp_capacity_m3"]), peak_m3=r3(s["pp_peak"]), basis="calculated; opening assumed drained")
    add_stock("basin", f"s-basin-active-{e}", f"Flood water stored above permanent pool, {n} storm", f"Flood storage {e}", 0.0, s["basin_close"],
              event=e, period=period, capacity_m3=r3(R["basin"]["storage_to_spillway_crest_m3"]), capacity_note="to emergency spillway crest",
              peak_m3=r3(s["basin_peak"]), peak_depth_m=r3(d["basin_max_depth_m"]), basis="calculated; opening at permanent pool level")
add_stock("basin", "s-basin-pool", "Permanent wetland pool volume (constant through each event window)", "Permanent pool",
          R["basin"]["permanent_pool_m3"], R["basin"]["permanent_pool_m3"], event="all", period="each 72-h event window",
          basis="assumed: floor area x 0.45 m mean depth; outlet invert at pool level so level is unchanged; evaporation and seepage unresolved (u1, u2)")

# ------------------------------------------------------------------ graph
MODEL = {"Input": NS + "InputTwin;2", "Process": NS + "ProcessTwin;2", "Output": NS + "OutputTwin;2"}
dts, rels = [], []
all_stock_ids = {}
for tid, role, name, dn in twins:
    assert len(dn) <= 30
    t = {"$dtId": PRE + tid, "$metadata": {"$model": MODEL[role]}, "name": name, "displayName": dn, "system": SYS}
    if stock[tid]:
        t["stock"] = stock[tid]
        all_stock_ids.update({k: True for k in stock[tid]})
    dts.append(t)
flow_ids = {}
for (src, dst, system), fl in flow_links.items():
    tag = "flow" if system == SYS else "peak"
    rels.append({"$relationshipId": f"{PRE}{tag}-{src}-to-{dst}", "$sourceId": PRE + src, "$targetId": PRE + dst,
                 "$relationshipName": "flowsTo",
                 "name": ("Stormwater volume" if system == SYS else "Peak flow rate") + f" from {src} to {dst}",
                 "system": system, "flow": fl})
    flow_ids.update({k: True for k in fl})
for a in ONSITE:
    rels.append({"$relationshipId": f"{PRE}contains-{a}", "$sourceId": PRE + "site", "$targetId": PRE + a, "$relationshipName": "spatiallyContains"})
rels.append({"$relationshipId": PRE + "site-boundedby", "$sourceId": PRE + "site", "$targetId": B, "$relationshipName": "boundedBy"})
rels += exchanges
boundary = {"$dtId": B, "$metadata": {"$model": NS + "SpatiotemporalBoundary;2"},
            "spaceExtent": "8.0 ha retirement-community development parcel; neighboring upslope land and the receiving channel are outside",
            "period": "Three independent design-storm events (2-, 10- and 100-year, 24-h NRCS Type II), each accounted from storm start to t = 72 h; stock, flow and exchange IDs carry the event suffix",
            "isEnvironment": True, "stockIds": all_stock_ids, "flowIds": flow_ids,
            "boundarySystemDefinition": {SYS: {"flowUnit": "m3/event", "stockUnit": "m3", "flowToStockFactor": 1.0}}}
dts.append(boundary)
graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": json.load(open("model.json")),
         "digitalTwinsGraph": {"digitalTwins": dts, "relationships": rels}}
json.dump(graph, open("graph.json", "w"), indent=1)

# ------------------------------------------------------------------ ledger
bz, o = R["basin"], R["outlet"]
ledger = dict(
    design="Retirement community stormwater system (peak-flow reduction)", idPrefix=PRE,
    boundary=dict(id=B, spaceExtent=boundary["spaceExtent"], period=boundary["period"]),
    systemUnits={PK: dict(flowUnit="m3/s", stockUnit=None, note="Instantaneous peak rates on separate flowsTo links. Used for the goal KPIs; not additive and excluded from volume balances.")},
    kpis={e: R["events"][e]["kpi"] for e in EV},
    stocks=ledger_stocks, flows=ledger_flows, boundaryExchanges=ledger_ex,
    offsiteRecords={e: dict(asset=PRE + "offsite-land", unit="m3/event", location="outside boundary",
                            rainfall=r3(R["events"][e]["offsite"]["rain_m3"]), abstraction=r3(R["events"][e]["offsite"]["abstraction_m3"]),
                            runoff_to_site=r3(R["events"][e]["offsite"]["runoff_m3"]),
                            note="Rain on and losses from off-site land cannot be boundaryExchange records (those run to on-site assets only); kept here.") for e in EV},
    capacities=dict(
        basin=dict(floor_area_m2=bz["floor_area_m2"], floor_length_m=r3(bz["length_m"]), floor_width_m=r3(bz["width_m"]), side_slope_h_per_v=bz["side_slope"],
                   spillway_crest_m=bz["spillway_crest_m"], top_of_berm_m=bz["top_of_berm_m"], storage_to_spillway_crest_m3=r3(bz["storage_to_spillway_crest_m3"]),
                   storage_to_top_m3=r3(bz["storage_to_top_m3"]), footprint_with_access_m2=r3(bz["footprint_with_access_m2"]), parcel_m2=P["basin_parcel_m2"],
                   datum="elevations in m above permanent pool level"),
        outlet=dict(stage1=dict(invert_m=0.0, width_m=o["b1"], height_m=o["a1"]), stage2=dict(invert_m=o["z2"], width_m=o["b2"], height_m=o["a2"]),
                    stage3=dict(crest_m=o["z3"], width_m=o["b3"], height="open top"), discharge_coefficient=P["cd"],
                    barrel=R["barrel"], emergency_spillway=dict(crest_m=o["z_sp"], width_m=o["b_sp"], coefficient=o["c_sp"], design_head_m=P["spillway_head_m"])),
        bioretention=R["lid"], swale=R["swale"]),
    calibration=R["calibration"],
    sensitivity=R["sensitivity"], convergence=R["convergence"], cost=R["cost"],
    assumptions=[
        "Location is not given. Design storms are 24-h NRCS Type II with assumed depths of 70, 104 and 150 mm (2-, 10-, 100-year), typical of a Great Lakes / upper Midwest humid continental climate. They are not site data and must be replaced by local values.",
        "The stated predevelopment peaks are read as the peaks at the site outlet, including run-on from neighboring land. 8 ha alone cannot produce 7.06 m3/s in this climate.",
        "Off-site contributing area (39.0 ha), curve number (74.8, used for off-site land and the predevelopment site) and off-site time of concentration (0.75 h) were calibrated so the predevelopment model reproduces the three stated peaks.",
        "Neighboring land stays in its present condition. Any upstream development changes the run-on and voids the result.",
        "Goal reading: post-development peak at the site outlet <= (1 - reduction) x stated predevelopment peak, for each storm.",
        "Site layout (areas) is assumed: roofs 1.40 ha, roads 0.90 ha, permeable pavement 0.60 ha, rain gardens 0.24 ha, swale 0.30 ha, basin parcel 1.45 ha, lawns and gardens 3.11 ha.",
        "Soils are hydrologic group C (lawn CN 74); subsoil exfiltration 2.5 mm/h.",
        "All run-on and all site runoff reach the basin; rain on the whole basin parcel enters the pool with no loss.",
        "LID storage starts empty and the basin starts at permanent pool level. The basin and outlet were sized with rain gardens and permeable pavement switched off, so the goal does not rely on them.",
        "Free outfall: no tailwater at the outlet. Swale travel time and attenuation are ignored.",
        "Cost rates are order-of-magnitude assumptions (USD 2026, +/-50 %).",
    ],
    unresolved=[
        dict(id="u1", asset=PRE + "basin", direction="outflow", system=SYS, quantity="Evaporation from the pool and wet surfaces during the 72-h window", unit="m3/event", reason="Not estimated; depends on season. Affects the basin and boundary balances, which are otherwise closed."),
        dict(id="u2", asset=PRE + "basin", direction="outflow", system=SYS, quantity="Seepage from the basin to groundwater", unit="m3/event", reason="Soil and groundwater data missing; a liner is assumed."),
        dict(id="u3", asset=PRE + "interceptor-swale", direction="outflow", system=SYS, quantity="Infiltration of run-on along the swale", unit="m3/event", reason="Ignored (conservative for peaks); no soil data."),
        dict(id="u4", asset=PRE + "offsite-land", direction="inflow", system=SYS, quantity="Snowmelt and rain-on-snow run-on over frozen ground", unit="m3/event", reason="No snowpack data; frozen-ground runoff from neighboring land not modeled."),
        dict(id="u5", asset=PRE + "basin", direction="inflow", system=SYS, quantity="Dry-weather base flow sustaining the permanent pool", unit="m3/year", reason="Outside the event period; annual water balance of the pool not modeled."),
    ],
    schemaLimitations=[
        "SpatiotemporalBoundary has one period string; three storm events are held as event-suffixed stock, flow and exchange IDs.",
        "Peak rates (m3/s) are not volumes; they sit in a second system, 'water-peak-rate', on their own flowsTo links.",
        "boundaryExchange targets on-site assets only, so rain and losses on off-site land are in offsiteRecords here.",
        "No fields for capacities, geometry, peak levels or timing; these are in this ledger, keyed by stock or flow ID.",
    ],
)
json.dump(ledger, open("ledger.json", "w"), indent=1)
print("twins", len(dts), "relationships", len(rels), "stocks", len(all_stock_ids), "flows", len(flow_ids), "exchanges", len(exchanges))
