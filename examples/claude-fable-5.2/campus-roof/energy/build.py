"""Build graph.json (Azure Digital Twins Explorer import file) and ledger.json from results.json.

Run after energy_model.py:  python3 build.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json")))
MODELS = json.load(open(os.path.join(HERE, "model.json")))
P, D, B, K, PV = R["params"], R["design"], R["building"], R["kpi"], R["pv"]

NS = "dtmi:com:example:"
SYS = "energy"
UF, US = "kWh/year", "kWh"
PRE = "cr-en-"
BID = PRE + "boundary"
PERIOD = "One typical meteorological year (8,760 h, 1991-2020 climate normals), year 1 of operation"

twins, rels, ledger_flows, ledger_stocks, ledger_exch = [], [], {}, {}, {}
flow_ids, stock_ids = {}, {}


def twin(tid, role, name, display, stock=None):
    t = {"$dtId": PRE + tid, "$metadata": {"$model": NS + role + ";2"},
         "name": name, "displayName": display, "system": SYS}
    if stock:
        t["stock"] = stock
    twins.append(t)


def flow(src, dst, name, entries):
    """entries: list of (flowId, quantityName, displayName, value, basis, method)."""
    fmap = {}
    for fid, qn, dn, val, basis, method in entries:
        assert val >= 0, (fid, val)
        fmap[PRE + fid] = {"quantityName": qn, "displayName": dn, "value": round(val, 1), "unit": UF}
        flow_ids[PRE + fid] = True
        ledger_flows[PRE + fid] = {"source": PRE + src, "target": PRE + dst, "quantityName": qn,
                                   "value": round(val, 1), "unit": UF, "period": PERIOD,
                                   "basis": basis, "method": method}
    rels.append({"$relationshipId": f"{PRE}rel-{src}-to-{dst}", "$sourceId": PRE + src, "$targetId": PRE + dst,
                 "$relationshipName": "flowsTo", "name": name, "system": SYS, "flow": fmap})


def exchange(xid, asset, direction, qn, dn, val, basis, method):
    if val < 0:  # record nonnegative values: flip the direction of a net exchange
        val, direction = -val, ("inflow" if direction == "outflow" else "outflow")
    rels.append({"$relationshipId": PRE + xid, "$sourceId": BID, "$targetId": PRE + asset,
                 "$relationshipName": "boundaryExchange", "direction": direction, "system": SYS,
                 "quantityName": qn, "displayName": dn, "value": round(val, 1), "unit": UF})
    ledger_exch[PRE + xid] = {"asset": PRE + asset, "direction": direction, "quantityName": qn,
                              "value": round(val, 1), "unit": UF, "period": PERIOD,
                              "basis": basis, "method": method}


def stock(sid, qn, dn, val, method):
    stock_ids[PRE + sid] = True
    ledger_stocks[PRE + sid] = {"quantityName": qn, "opening": round(val, 2), "closing": round(val, 2),
                                "unit": US, "openingTime": "1 January 00:00", "closingTime": "31 December 24:00",
                                "basis": "calculated", "method": method}
    return {PRE + sid: {"quantityName": qn, "displayName": dn, "opening": round(val, 2),
                        "closing": round(val, 2), "unit": US}}


S, N = D["south"], D["north"]
CALC = "calculated"
HOURLY = "energy_model.py hourly quasi-steady roof surface heat balance (12 months x 3 day-types x 24 h)"
STOCK_M = ("Sensible heat of the roof assembly above a 0 degC datum: areal heat capacity "
           f"{P['c_areal']} kJ/m2K x area x mean assembly temperature at the first hour of the year; "
           "steady-periodic year, so closing equals opening")

# ---------------------------------------------------------------- twins
twin("site", "ProcessTwin", "Campus building roof site: 2,000 m2 dual-pitch roof (20 degree slope), the "
     "top-floor zone beneath it and the building electrical and HVAC plant", "Campus Roof Site")
twin("roof-south", "ProcessTwin", "South roof plane, 1,000 m2 at 20 degrees: white cool-coated standing-seam "
     "metal roof assembly (aged albedo 0.60, U 0.25 W/m2K) carrying the PV array", "South Cool Roof Plane",
     stock("stk-roof-south-heat", "Sensible heat stored in south roof assembly (0 degC datum)",
           "South roof stored heat", S["stock"], STOCK_M))
twin("roof-north", "ProcessTwin", "North roof plane, 1,000 m2 at 20 degrees: white cool-coated standing-seam "
     "metal roof assembly (aged albedo 0.60, U 0.25 W/m2K)", "North Cool Roof Plane",
     stock("stk-roof-north-heat", "Sensible heat stored in north roof assembly (0 degC datum)",
           "North roof stored heat", N["stock"], STOCK_M))
twin("pv-array", "InputTwin", f"Roof-parallel photovoltaic array on the south plane: {PV['n_modules']} modules x "
     f"{P['module_wp']:.0f} Wp = {PV['kwp']:.2f} kWp, {PV['module_area_m2']:.1f} m2, two strings", "PV Array")
twin("inverter", "ProcessTwin", f"String inverter, {PV['inverter_kw_ac']:.0f} kW AC, with AC feeder to the switchboard",
     "String Inverter")
twin("switchboard", "ProcessTwin", "Building main low-voltage switchboard with utility revenue meter",
     "Main Switchboard")
twin("heat-pump", "ProcessTwin", "Air-source heat pump plant conditioning the top-floor zone "
     "(roof-attributable share of its duty)", "Heat Pump Plant")
twin("top-floor-zone", "OutputTwin", "Conditioned top-floor zone directly beneath the roof", "Top-Floor Zone")
twin("building-loads", "OutputTwin", "Other building electrical end uses: lighting, plug loads, ventilation and "
     "HVAC duty not caused by the roof", "Other Building Loads")
twin("grid", "InputTwin", "Utility distribution grid service connection (off-site)", "Utility Grid")

boundary = {"$dtId": BID, "$metadata": {"$model": NS + "SpatiotemporalBoundary;2"},
            "spaceExtent": "Campus building plot: the 2,000 m2 dual-pitch roof (20 degree slope, ridge east-west), "
                           "the top-floor zone beneath it and the building electrical and HVAC plant; humid "
                           "continental climate (representative site Chicago, IL, 41.98 N)",
            "period": PERIOD, "isEnvironment": True}

on_site = ["roof-south", "roof-north", "pv-array", "inverter", "switchboard", "heat-pump",
           "top-floor-zone", "building-loads"]
rels.append({"$relationshipId": PRE + "rel-site-boundedBy", "$sourceId": PRE + "site", "$targetId": BID,
             "$relationshipName": "boundedBy"})
for t in on_site:
    rels.append({"$relationshipId": f"{PRE}rel-site-contains-{t}", "$sourceId": PRE + "site",
                 "$targetId": PRE + t, "$relationshipName": "spatiallyContains"})

# ---------------------------------------------------------------- electricity
inv_loss = D["pv_dc"] - D["pv_ac"]
flow("pv-array", "inverter", "PV DC electricity to inverter",
     [("flw-pv-dc", "DC electricity generated by PV array", "PV DC electricity", D["pv_dc"], CALC,
       "energy_model.py: plane-of-array irradiance x kWp x temperature, incidence, soiling, mismatch, wiring, "
       "LID, availability and snow factors")])
flow("inverter", "switchboard", "PV AC electricity to switchboard",
     [("flw-pv-ac", "AC electricity delivered by inverter (self-consumed)", "PV AC electricity", D["pv_ac"], CALC,
       f"DC x inverter efficiency {P['inverter_eff']} x AC wiring efficiency {P['ac_wiring_eff']}")])
flow("grid", "switchboard", "Grid electricity import",
     [("flw-grid-import", "Electricity imported from utility grid", "Grid import", R["grid_import_design"],
       "calculated from an assumed building total",
       "Other building loads + roof-attributable heat pump electricity - PV AC; the building total is an "
       "assumption (see assumptions A12)")])
flow("switchboard", "heat-pump", "Electricity to heat pump plant (roof-attributable)",
     [("flw-hp-elec-cool", "Electricity for cooling duty caused by roof heat gain", "Cooling electricity",
       D["elec_cool"], CALC, f"Roof-attributable cooling heat / seasonal COP {P['cop_cool']}"),
      ("flw-hp-elec-heat", "Electricity for heating duty caused by roof heat loss", "Heating electricity",
       D["elec_heat"], CALC, f"Roof-attributable heating heat / seasonal COP {P['cop_heat']}")])
flow("switchboard", "building-loads", "Electricity to other building end uses",
     [("flw-other-loads", "Electricity to end uses not affected by the roof", "Other loads electricity",
       B["other_loads"], "assumption",
       f"Assumed all-electric baseline {P['eui_elec']} kWh/m2 x {B['gfa_m2']:.0f} m2 GFA minus baseline "
       "roof-attributable heat pump electricity; identical in baseline and design")])

# ---------------------------------------------------------------- heat
for key, tid, lab in (("south", "roof-south", "South"), ("north", "roof-north", "North")):
    d = D[key]
    flow(tid, "top-floor-zone", f"{lab} roof heat gain into zone",
         [(f"flw-{tid}-gain", f"Heat conducted from {lab.lower()} roof plane into zone (gross, all hours)",
           f"{lab} roof heat gain", d["gain"], CALC, HOURLY)])
    flow("top-floor-zone", tid, f"Zone heat loss through {lab.lower()} roof",
         [(f"flw-{tid}-loss", f"Heat conducted from zone into {lab.lower()} roof plane (gross, all hours)",
           f"{lab} roof heat loss", d["loss"], CALC, HOURLY)])
    exchange(f"exc-{tid}-solar", tid, "inflow", f"Solar radiation incident on exposed {lab.lower()} roof plane",
             f"Solar on {lab.lower()} roof", d["solar"], CALC,
             "Monthly GHI transposed to the 20 degree plane (Erbs, Collares-Pereira & Rabl, isotropic sky)")
    exchange(f"exc-{tid}-reflected", tid, "outflow", f"Solar radiation reflected by {lab.lower()} roof plane",
             f"Reflected by {lab.lower()} roof", d["reflected"], CALC, "Aged albedo x incident solar")
    exchange(f"exc-{tid}-ambient", tid, "outflow",
             f"Net convective and long-wave heat from {lab.lower()} roof plane to outdoor air and sky",
             f"{lab} roof heat to air", d["ambient"], CALC,
             HOURLY + "; south plane includes the shaded strip under the PV modules exchanging with gap air")

if D["pv_to_roof"] >= 0:
    flow("pv-array", "roof-south", "Heat radiated from module backs to the roof beneath",
         [("flw-pv-roof-heat", "Net long-wave heat from PV module backs to shaded south roof", "PV heat to roof",
           D["pv_to_roof"], "calculated with assumed gap coefficients",
           f"h_rad {P['h_rad_gap']} W/m2K x (module temperature - roof surface temperature) under the array")])
else:
    flow("roof-south", "pv-array", "Heat radiated from shaded roof to module backs",
         [("flw-pv-roof-heat", "Net long-wave heat from shaded south roof to PV module backs", "Roof heat to PV",
           -D["pv_to_roof"], "calculated with assumed gap coefficients", "see energy_model.py pv_patch")])

flow("top-floor-zone", "heat-pump", "Heat extracted from zone (cooling)",
     [("flw-zone-cooling", "Roof heat gain removed from zone by heat pump in cooling hours", "Cooling heat removed",
       D["cool_th"], CALC, "Signed sum of roof heat flux into the zone over hours with outdoor air above "
       f"{P['t_cool_above']} degC")])
flow("heat-pump", "top-floor-zone", "Heat delivered to zone (heating)",
     [("flw-zone-heating", "Roof heat loss made up by heat pump in heating hours", "Heating heat delivered",
       D["heat_th"], CALC, "Signed sum of roof heat flux out of the zone over hours with outdoor air below "
       f"{P['t_heat_below']} degC")])

# ---------------------------------------------------------------- boundary exchanges
exchange("exc-pv-solar", "pv-array", "inflow", "Solar radiation incident on PV modules", "Solar on PV",
         D["pv_solar"], CALC, "Plane-of-array irradiation x module area")
exchange("exc-pv-losses", "pv-array", "outflow",
         "Solar radiation reflected and heat released by PV modules to outdoor air and sky", "PV optical+heat loss",
         D["pv_solar"] - D["pv_dc"] - D["pv_to_roof"], "closure",
         "Closure of the PV array energy balance: incident solar - DC electricity - heat to roof; not an "
         "independent estimate")
exchange("exc-inverter-loss", "inverter", "outflow", "Inverter and AC feeder conversion heat loss",
         "Inverter heat loss", inv_loss, CALC, "DC electricity - AC electricity delivered")
exchange("exc-hp-ambient-in", "heat-pump", "inflow", "Heat drawn from outdoor air by heat pump (heating)",
         "Outdoor air heat in", D["heat_th"] - D["elec_heat"], CALC, "Heating heat delivered - heating electricity")
exchange("exc-hp-reject", "heat-pump", "outflow", "Heat rejected to outdoor air by heat pump (cooling)",
         "Heat rejected outdoors", D["cool_th"] + D["elec_cool"], CALC, "Cooling heat removed + cooling electricity")
exchange("exc-zone-deadband", "top-floor-zone", "inflow",
         "Net roof heat loss in economiser/deadband hours made up by internal gains and ventilation air",
         "Deadband heat make-up", -D["dead_th"], CALC,
         f"Signed sum of roof heat flux in hours with outdoor air between {P['t_heat_below']} and "
         f"{P['t_cool_above']} degC; no heat pump energy attributed")
exchange("exc-loads-dissipation", "building-loads", "outflow",
         "Electricity dissipated by other building end uses as heat and work", "End-use dissipation",
         B["other_loads"], "assumption", "Equals the assumed electricity delivered to those end uses")

boundary["stockIds"] = stock_ids
boundary["flowIds"] = flow_ids
boundary["boundarySystemDefinition"] = {SYS: {"flowUnit": UF, "stockUnit": US, "flowToStockFactor": 1.0}}
twins.append(boundary)

graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"},
         "digitalTwinsModels": MODELS,
         "digitalTwinsGraph": {"digitalTwins": twins, "relationships": rels}}
json.dump(graph, open(os.path.join(HERE, "graph.json"), "w"), indent=2)

# ---------------------------------------------------------------- ledger
BASE = R["baseline"]
ledger = {
    "design": "Campus roof energy system: cool-coated roof planes plus a south-plane PV array",
    "boundary": {"id": BID, "period": PERIOD, "system": SYS, "flowUnit": UF, "stockUnit": US,
                 "flowToStockFactor": 1.0,
                 "note": "Electricity, heat and solar radiation are all energy in kWh and are balanced together "
                         "per asset by conservation of energy; quantityName states the form."},
    "systemUnits": {},
    "kpi": {
        "primary": {"name": "Reduction in annual grid electricity purchased by the building versus the same "
                            "building with a conventional dark roof (albedo 0.10) and no PV",
                    "target": K["target"], "unit": UF,
                    "year1": round(K["saving_total_y1"], 1), "year25": round(K["saving_total_eol"], 1),
                    "met_year1": K["met_y1"], "met_year25": K["met_eol"]},
        "components": {"demand_side_cool_roof_and_pv_shading": round(K["saving_demand"], 1),
                       "pv_self_consumed_year1": round(K["pv_ac_y1"], 1)},
        "strict_demand_only_reading": {"value": round(K["saving_demand"], 1), "target": K["target"],
                                       "met": K["met_demand_only"],
                                       "note": "If on-site PV generation is not counted as saved building "
                                               "electricity, the goal is not met by this or any albedo-only roof "
                                               "in this climate under the stated assumptions."},
        "baseline": {"grid_import": round(R["grid_import_baseline"], 1),
                     "roof_attributable_cooling_electricity": round(BASE["elec_cool"], 1),
                     "roof_attributable_heating_electricity": round(BASE["elec_heat"], 1)},
        "design": {"grid_import": round(R["grid_import_design"], 1),
                   "roof_attributable_cooling_electricity": round(D["elec_cool"], 1),
                   "roof_attributable_heating_electricity": round(D["elec_heat"], 1)},
    },
    "capacities": {
        PRE + "pv-array": {"dc_capacity_kWp": PV["kwp"], "modules": PV["n_modules"],
                           "module_area_m2": round(PV["module_area_m2"], 1), "tilt_deg": P["tilt"],
                           "azimuth": "south", "specific_yield_kWh_per_kWp": round(PV["specific_yield_kwh_per_kwp"], 1),
                           "performance_ratio": round(PV["performance_ratio"], 3)},
        PRE + "inverter": {"ac_capacity_kW": PV["inverter_kw_ac"], "dc_ac_ratio": round(PV["kwp"] / PV["inverter_kw_ac"], 2)},
        PRE + "roof-south": {"area_m2": P["area_plane"], "exposed_area_m2": round(D["a_south_exposed"], 1),
                             "aged_albedo": R["albedo_south"], "U_W_m2K": P["u_roof"]},
        PRE + "roof-north": {"area_m2": P["area_plane"], "aged_albedo": R["albedo_north"], "U_W_m2K": P["u_roof"]},
        PRE + "heat-pump": {"seasonal_cop_cooling": P["cop_cool"], "seasonal_cop_heating": P["cop_heat"]},
    },
    "stocks": ledger_stocks, "flows": ledger_flows, "exchanges": ledger_exch,
    "boundaryStatus": {"onSite": [PRE + t for t in on_site], "offSite": [PRE + "grid"],
                       "container": PRE + "site"},
    "assumptions": {
        "A1": "Roof geometry: 2,000 m2 is sloped surface area; dual-pitch gable, ridge east-west, 1,000 m2 facing south and 1,000 m2 facing north, both at 20 degrees; each plane taken as 50 m along the ridge by 20 m up the slope for the PV layout check.",
        "A2": "Climate: Chicago, IL taken as the representative humid continental site; monthly mean temperature, diurnal range and GHI as listed in results.json (consistent with NOAA 1991-2020 normals and NREL NSRDB; recalled, not re-downloaded in this run).",
        "A3": "Baseline: the same building and roof assembly (U 0.25 W/m2K) with a conventional dark finish, aged albedo 0.10, no PV. Insulation is held equal so the saving is caused by the roof energy system only.",
        "A4": "Cool finish: white coated standing-seam metal, 3-year aged albedo 0.60, emittance 0.85 (typical rated product range; no specific product selected).",
        "A5": "Building is all-electric: air-source heat pump plant, seasonal COP 3.5 cooling and 2.5 heating, so the winter heating penalty of a reflective roof lands inside the electricity KPI.",
        "A6": "Heat pump mode by outdoor air temperature: heating below 12 degC, mechanical cooling above 18 degC, economiser/deadband between; continuous conditioning, set points 21 / 24 degC; all roof heat flux reaches the zone (no ventilated attic, thermal mass neglected).",
        "A7": "Exterior convection 15 W/m2K, sky 10 K below air temperature (cloud-averaged), ground albedo 0.2; roof snow cover neglected for the roof heat balance (20 degree metal roof sheds snow).",
        "A8": "PV: 430 Wp modules of 1.953 m2, roof-parallel, temperature coefficient -0.35 %/K, Ross coefficient 0.032 K/(W/m2), incidence loss 3 %, DC losses 7.9 %, monthly snow losses 0-20 %, inverter 97 %, AC wiring 99 %, degradation 0.5 %/year over 25 years.",
        "A9": "PV sizing rule: smallest even module count for which the target is still met in year 25 with a 10 % PV yield shortfall.",
        "A10": "Roof under the modules: shaded, exchanging with gap air (5 W/m2K) and module backs (4.4 W/m2K); module night-time sky cooling neglected.",
        "A11": "All PV output is consumed in the building: inverter AC rating (15 kW) is below the assumed minimum building load (25 % of mean load = 16.1 kW).",
        "A12": "Building total: 2 storeys, 3,759 m2 gross floor area, baseline electricity 150 kWh/m2/year (563,816 kWh/year). Used only to show grid import in absolute terms; the KPI is a difference and does not depend on it.",
        "A13": "Economic and carbon factors (README) are indicative assumptions, not quotes.",
    },
    "unresolved": [
        {"id": PRE + "unr-grid-export", "asset": PRE + "switchboard", "direction": "outflow", "system": SYS,
         "quantityName": "Electricity exported to the grid in hours when PV exceeds building load", "unit": UF,
         "reason": "No hourly building load profile; assumed zero under A11. Affects the switchboard balance and self-consumption check only if minimum load is below 15 kW."},
        {"id": PRE + "unr-distribution-loss", "asset": PRE + "switchboard", "direction": "outflow", "system": SYS,
         "quantityName": "Building distribution losses downstream of the switchboard", "unit": UF,
         "reason": "Not modelled; contained in the assumed end-use totals."},
        {"id": PRE + "unr-roof-snow", "asset": PRE + "roof-south", "direction": "outflow", "system": SYS,
         "quantityName": "Additional solar reflected by snow lying on the roof planes", "unit": UF,
         "reason": "No snow-cover duration data for a 20 degree metal roof; neglecting it overstates the winter heating penalty of the cool finish (conservative for the KPI)."},
        {"id": PRE + "unr-thermal-mass", "asset": PRE + "top-floor-zone", "direction": "inflow", "system": SYS,
         "quantityName": "Heat stored and released by zone thermal mass within the day", "unit": UF,
         "reason": "Quasi-steady model; affects timing of loads, not the annual balance. Peak-demand effects are untested."},
        {"id": PRE + "unr-embodied-energy", "asset": PRE + "pv-array", "direction": "inflow", "system": SYS,
         "quantityName": "Embodied energy and carbon of PV modules, inverter and coating", "unit": "kWh",
         "reason": "Outside the one-year operational boundary; schema limitation: StockRecord has no field for life-cycle (non-operational) energy, so it is noted here and in the README only as an indicative carbon figure."},
    ],
    "schemaLimitations": [
        "Capacities (kWp, kW, m2, U-value, albedo, COP) have no declared twin property; recorded under capacities in this ledger.",
        "Quantity/StockRecord carry no evidence, time-stamp or uncertainty fields; recorded per ID in this ledger.",
        "Flow and exchange values must be nonnegative annual totals, so two-way heat conduction is recorded as separate gross gain and loss flows and net exchanges take the direction of their annual sign.",
    ],
}
json.dump(ledger, open(os.path.join(HERE, "ledger.json"), "w"), indent=2)
print(f"graph.json: {len(twins)} twins, {len(rels)} relationships; {len(flow_ids)} flows, "
      f"{len(stock_ids)} stocks, {len(ledger_exch)} exchanges")
