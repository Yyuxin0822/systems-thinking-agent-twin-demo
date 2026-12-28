#!/usr/bin/env python3
"""Builds graph.json (Azure Digital Twins Explorer import envelope) and ledger.json from results.json.
Run after calc_design.py:  python3 build_export.py
"""
import json
R = json.load(open("results.json")); S = R["selected"]; I = R["inputs"]
pv, eu, th, ds = S["pv"], S["end_use_mwh"], S["thermal"], S["dispatch"]
P = "sso-en-"                      # design-specific ID prefix
NS = "dtmi:com:example:"
SYS, FU, SU = "energy", "MWh/year", "MWh"
r6 = lambda x: round(float(x), 6)

twins, rels, ledger_flows, ledger_stocks, ledger_exch = [], [], [], [], []
def twin(tid, role, name, disp, stocks=None):
    assert len(disp) <= 30, disp
    t = {"$dtId": P + tid, "$metadata": {"$model": NS + role + ";2"}, "name": name, "displayName": disp, "system": SYS}
    if stocks: t["stock"] = stocks
    twins.append(t)

def flow(fid, src, dst, qname, disp, value, method, carrier):
    assert len(disp) <= 30, disp
    rels.append({"$relationshipId": P + "rel-" + fid, "$sourceId": P + src, "$targetId": P + dst, "$relationshipName": "flowsTo",
                 "name": qname, "system": SYS,
                 "flow": {P + fid: {"quantityName": qname, "displayName": disp, "value": r6(value), "unit": FU}}})
    ledger_flows.append({"flowId": P + fid, "source": P + src, "target": P + dst, "carrier": carrier, "value": r6(value), "unit": FU,
                         "period": "typical year, 8,760 h", "basis": "calculated (calc_design.py)", "method": method})

def exch(xid, asset, direction, qname, disp, value, method, carrier):
    assert len(disp) <= 30 and value >= 0, disp
    rels.append({"$relationshipId": P + "x-" + xid, "$sourceId": P + "boundary", "$targetId": P + asset,
                 "$relationshipName": "boundaryExchange", "direction": direction, "system": SYS, "quantityName": qname,
                 "displayName": disp, "value": r6(value), "unit": FU})
    ledger_exch.append({"exchangeId": P + "x-" + xid, "asset": P + asset, "direction": direction, "carrier": carrier,
                        "value": r6(value), "unit": FU, "period": "typical year, 8,760 h",
                        "basis": "calculated (calc_design.py)", "method": method})

def contains(parent, child):
    rels.append({"$relationshipId": P + "has-" + child, "$sourceId": P + parent, "$targetId": P + child,
                 "$relationshipName": "spatiallyContains"})

# ------------------------------------------------------------------ derived quantities
fans = eu["ventilation_fans"]; gshp_el = th["gshp_elec_mwh"]
light_el = eu["lighting_interior"] + eu["lighting_exterior_emergency"]
tank_stock = I["LOADS"]["dhw_tank_l"] * 4.186 * I["LOADS"]["dhw_dt_k"] / 3600 / 1000          # MWh above mains temp
bore_net = th["ground_rejected_mwh"] - th["ground_extracted_mwh"]
floors_in = (eu["lighting_interior"] + eu["plug_equipment"] + eu["elevators"] + 0.5 * fans + th["people_gain_mwh"]
             + th["dhw_tank_loss_mwh"] + th["solar_gain_mwh"] + th["q_heat_mwh"])
env_loss = floors_in - th["q_cool_mwh"]

# ------------------------------------------------------------------ twins
twin("site", "ProcessTwin", "Office site parcel, 940 m2, marine climate (ASHRAE 4C reference location Seattle, WA)", "Office site (940 m2)")
twin("building", "ProcessTwin", "Six-story all-electric office building, 4,800 m2 gross floor area, 800 m2 floor plate", "Six-story office building")
twin("pv-canopy", "InputTwin", "Photovoltaic canopy over roof and site setbacks: %.0f m2 modules, %.1f kWp, 5 deg south monoslope" % (pv["canopy_module_m2"], pv["canopy_kwp"]), "PV canopy %.0f kWp" % pv["canopy_kwp"])
twin("pv-facade", "InputTwin", "South facade spandrel BIPV, floors 3-6: %.0f m2 modules, %.1f kWp" % (pv["facade_module_m2"], pv["facade_kwp"]), "South facade BIPV %.0f kWp" % pv["facade_kwp"])
twin("switchboard", "ProcessTwin", "PV string inverters (190 kW AC) and main low-voltage switchboard with bidirectional utility meter", "Inverters + switchboard")
twin("battery", "ProcessTwin", "Lithium iron phosphate battery, %.0f kWh / %.0f kW, AC-coupled" % (I["BATTERY"]["capacity_kwh"], I["BATTERY"]["power_kw"]), "Battery 200 kWh",
     {P + "stk-battery-energy": {"quantityName": "Electrical energy stored in battery (state of charge)", "displayName": "Battery charge",
                                 "opening": r6(ds["soc_open_mwh"]), "closing": r6(ds["soc_close_mwh"]), "unit": SU}})
twin("gshp", "ProcessTwin", "Ground-source heat pump plant with hydronic circulators and free-cooling heat exchanger, 70 kW thermal", "Ground-source heat pumps")
twin("borefield", "ProcessTwin", "Closed-loop borehole heat exchanger field under the slab: %d x %.0f m" % (I["PLANT"]["boreholes"], I["PLANT"]["borehole_depth_m"]), "Borehole field %d x %.0f m" % (I["PLANT"]["boreholes"], I["PLANT"]["borehole_depth_m"]),
     {P + "stk-borefield-heat": {"quantityName": "Heat stored in borefield ground volume relative to its state at period start", "displayName": "Ground heat (rel. to start)",
                                 "opening": 0.0, "closing": r6(bore_net), "unit": SU}})
twin("dhw-tank", "ProcessTwin", "Domestic hot water storage tank, 1,000 L at 55 degC", "Hot water tank 1,000 L",
     {P + "stk-dhw-heat": {"quantityName": "Heat stored in hot water tank above mains temperature", "displayName": "Tank heat",
                           "opening": r6(tank_stock), "closing": r6(tank_stock), "unit": SU}})
twin("ahu", "ProcessTwin", "Dedicated outdoor-air handling units with 75 % heat recovery and demand control, 2.4 m3/s", "Heat-recovery air handlers")
twin("lighting", "OutputTwin", "LED lighting system with daylight and occupancy controls, 4.0 W/m2, plus exterior and emergency lighting", "LED lighting system")
twin("equipment", "OutputTwin", "Workplace plug-in equipment: workstations, IT network rooms, kitchenettes, printers, BMS and security", "Workplace equipment")
twin("elevators", "OutputTwin", "Two regenerative traction elevators", "Elevators (2, regenerative)")
twin("floors", "OutputTwin", "Occupied office floors and thermal envelope: triple glazing, 0.15 W/m2K walls, exterior blinds, operable windows", "Office floors + envelope")
twin("grid", "OutputTwin", "Utility low-voltage distribution feeder and service connection (off-site)", "Utility grid feeder")

boundary = {"$dtId": P + "boundary", "$metadata": {"$model": NS + "SpatiotemporalBoundary;2"},
            "spaceExtent": "940 m2 office parcel (property lines, ground to top of PV canopy, and the borehole field volume below the slab)",
            "period": "One typical meteorological year, first full operating year (8,760 h)", "isEnvironment": True}

rels.append({"$relationshipId": P + "bounded-site", "$sourceId": P + "site", "$targetId": P + "boundary", "$relationshipName": "boundedBy"})
contains("site", "building"); contains("site", "borefield")
for c in ("pv-canopy", "pv-facade", "switchboard", "battery", "gshp", "dhw-tank", "ahu", "lighting", "equipment", "elevators", "floors"):
    contains("building", c)

# ------------------------------------------------------------------ flows (electricity)
E, H = "electricity", "heat"
flow("f-canopy-dc", "pv-canopy", "switchboard", "DC electricity from PV canopy", "Canopy PV power", pv["canopy_dc_mwh"], "hourly PV model, sum of 8,760 h", E)
flow("f-facade-dc", "pv-facade", "switchboard", "DC electricity from facade BIPV", "Facade PV power", pv["facade_dc_mwh"], "hourly PV model, vertical south plane", E)
flow("f-grid-import", "grid", "switchboard", "Electricity imported from utility grid", "Grid import", ds["import_mwh"], "hourly dispatch", E)
flow("f-grid-export", "switchboard", "grid", "Electricity exported to utility grid", "Grid export", ds["export_mwh"], "hourly dispatch", E)
flow("f-batt-charge", "switchboard", "battery", "Electricity charged into battery", "Battery charging", ds["charge_mwh"], "hourly dispatch", E)
flow("f-batt-discharge", "battery", "switchboard", "Electricity discharged from battery", "Battery discharge", ds["discharge_mwh"], "hourly dispatch", E)
flow("f-el-lighting", "switchboard", "lighting", "Electricity to lighting (interior, exterior, emergency)", "Lighting electricity", light_el, "LPD x area x hours x control factor + exterior allowance", E)
flow("f-el-equipment", "switchboard", "equipment", "Electricity to workplace equipment", "Equipment electricity", eu["plug_equipment"], "bottom-up equipment inventory", E)
flow("f-el-elevators", "switchboard", "elevators", "Electricity to elevators", "Elevator electricity", eu["elevators"], "allowance for two regenerative cars", E)
flow("f-el-ahu", "switchboard", "ahu", "Electricity to ventilation fans", "Fan electricity", fans, "air flow x specific fan power x hours", E)
flow("f-el-gshp", "switchboard", "gshp", "Electricity to heat pumps and circulators", "Heat pump electricity", gshp_el, "thermal demands / COP + circulator allowance", E)
# ------------------------------------------------------------------ flows (heat)
flow("f-heat-lighting", "lighting", "floors", "Heat released by interior lighting into office floors", "Lighting heat", eu["lighting_interior"], "all interior lighting electricity becomes heat", H)
flow("f-heat-equipment", "equipment", "floors", "Heat released by equipment into office floors", "Equipment heat", eu["plug_equipment"], "all equipment electricity becomes heat", H)
flow("f-heat-elevators", "elevators", "floors", "Heat released by elevators into the building", "Elevator heat", eu["elevators"], "all elevator electricity becomes heat", H)
flow("f-heat-ahu", "ahu", "floors", "Supply fan heat delivered with ventilation air", "Supply fan heat", 0.5 * fans, "50 % of fan electricity (supply side)", H)
flow("f-heat-gshp-floors", "gshp", "floors", "Space heating delivered by heat pumps to radiant floors", "Space heating", th["q_heat_mwh"], "monthly quasi-steady heat balance", H)
flow("f-heat-floors-gshp", "floors", "gshp", "Heat removed from office floors by radiant cooling", "Space cooling (heat removed)", th["q_cool_mwh"], "monthly quasi-steady heat balance", H)
flow("f-heat-gshp-dhw", "gshp", "dhw-tank", "Heat delivered by heat pump to hot water tank", "Hot water heating", th["q_dhw_mwh"], "draw-off + tank loss", H)
flow("f-heat-dhw-floors", "dhw-tank", "floors", "Standing heat loss of hot water tank into the building", "Tank standing loss", th["dhw_tank_loss_mwh"], "assumed standing loss", H)
flow("f-heat-bore-gshp", "borefield", "gshp", "Heat extracted from borefield by heat pumps", "Ground heat extracted", th["ground_extracted_mwh"], "heat delivered minus compressor electricity", H)
flow("f-heat-gshp-bore", "gshp", "borefield", "Heat rejected by cooling and circulators to borefield", "Heat rejected to ground", th["ground_rejected_mwh"], "cooling load + compressor + circulator electricity", H)
# ------------------------------------------------------------------ boundary exchanges
exch("solar-canopy", "pv-canopy", "inflow", "Solar irradiation on PV canopy modules", "Sunlight on canopy", pv["canopy_solar_in_mwh"], "plane-of-array irradiation x module area", "solar radiation")
exch("canopy-rejected", "pv-canopy", "outflow", "Reflected light and heat rejected by PV canopy", "Canopy heat + reflection", pv["canopy_solar_in_mwh"] - pv["canopy_dc_mwh"], "irradiation minus DC output", H)
exch("solar-facade", "pv-facade", "inflow", "Solar irradiation on facade BIPV modules", "Sunlight on facade PV", pv["facade_solar_in_mwh"], "plane-of-array irradiation x module area", "solar radiation")
exch("facade-rejected", "pv-facade", "outflow", "Reflected light and heat rejected by facade BIPV", "Facade PV heat + reflection", pv["facade_solar_in_mwh"] - pv["facade_dc_mwh"], "irradiation minus DC output", H)
exch("switchboard-loss", "switchboard", "outflow", "Inverter, AC wiring and availability losses", "Inverter + wiring losses", pv["conversion_loss_mwh"], "DC x (1 - 0.975 x 0.99 x 0.99)", H)
exch("battery-loss", "battery", "outflow", "Battery round-trip conversion losses", "Battery losses", ds["loss_mwh"], "charge - discharge - change in stored energy", H)
exch("lighting-exterior", "lighting", "outflow", "Exterior and emergency lighting energy released outdoors", "Exterior lighting", eu["lighting_exterior_emergency"], "allowance", H)
exch("ahu-exhaust", "ahu", "outflow", "Exhaust fan heat leaving with exhaust air", "Exhaust fan heat", 0.5 * fans, "50 % of fan electricity (exhaust side)", H)
exch("solar-gain", "floors", "inflow", "Solar heat gain through glazing", "Solar gain through glazing", th["solar_gain_mwh"], "vertical irradiation x glazing area x g x shading factors", "solar radiation")
exch("occupant-heat", "floors", "inflow", "Sensible heat from occupants", "Occupant heat", th["people_gain_mwh"], "204 persons x 75 W x 2,000 h", H)
exch("envelope-loss", "floors", "outflow", "Envelope transmission, infiltration and ventilation heat loss", "Envelope + ventilation loss", env_loss, "closure of the floors heat balance (bounded by set-point losses, see checks)", H)
exch("dhw-drain", "dhw-tank", "outflow", "Heat leaving site in used hot water", "Hot water to drain", th["dhw_draw_mwh"], "draw-off volume x 4.186 kJ/kgK x 45 K", H)

all_flow_ids = [k for r in rels if r["$relationshipName"] == "flowsTo" for k in r["flow"]]
all_stock_ids = [k for t in twins for k in t.get("stock", {})]
boundary["stockIds"] = {k: True for k in all_stock_ids}
boundary["flowIds"] = {k: True for k in all_flow_ids}        # every flow has at least one end on site
boundary["boundarySystemDefinition"] = {SYS: {"flowUnit": FU, "stockUnit": SU, "flowToStockFactor": 1.0}}

graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"},
         "digitalTwinsGraph": {"digitalTwins": [boundary] + twins, "relationships": rels},
         "digitalTwinsModels": json.load(open("model.json"))}
json.dump(graph, open("graph.json", "w"), indent=1)

# ------------------------------------------------------------------ ledger
ledger_stocks = [
 {"stockId": P + "stk-battery-energy", "asset": P + "battery", "opening": r6(ds["soc_open_mwh"]), "closing": r6(ds["soc_close_mwh"]), "unit": SU,
  "capacity": "200 kWh nameplate, 170 kWh usable (10-95 % state of charge), 100 kW", "basis": "calculated; dispatch iterated to a cyclic state of charge",
  "openingTime": "start of hour 1", "closingTime": "end of hour 8,760"},
 {"stockId": P + "stk-borefield-heat", "asset": P + "borefield", "opening": 0.0, "closing": r6(bore_net), "unit": SU,
  "capacity": "%d boreholes x %.0f m = %.0f m of heat exchanger" % (I["PLANT"]["boreholes"], I["PLANT"]["borehole_depth_m"], R["borefield"]["total_m"]),
  "basis": "calculated; opening 0.0 is the datum (level defined relative to the ground state at period start), not a missing value. "
           "A negative closing level means net heat was withdrawn. Far-field conduction recharge is unresolved (see unresolved).",
  "openingTime": "start of hour 1", "closingTime": "end of hour 8,760"},
 {"stockId": P + "stk-dhw-heat", "asset": P + "dhw-tank", "opening": r6(tank_stock), "closing": r6(tank_stock), "unit": SU,
  "capacity": "1,000 L at 55 degC over 10 degC mains = 52.3 kWh", "basis": "assumed full at both ends of the period",
  "openingTime": "start of hour 1", "closingTime": "end of hour 8,760"},
]
sens, bo = R["sensitivity"], R["borefield"]
ledger = {
 "design": "Six-story office energy system", "idPrefix": P, "model": "claude-fable-5-2", "date": "2026-12-28",
 "accounting": {"system": SYS, "flowUnit": FU, "stockUnit": SU, "flowToStockFactor": 1.0,
                "carrierMapping": "Electricity, heat and solar radiation are all recorded as energy in MWh. 1 MWh electricity dissipated = 1 MWh heat. "
                                  "The 105 % goal is evaluated on electricity only (AC generation vs. site electricity use); heat and sunlight entries close the first-law balances.",
                "period": boundary["period"]},
 "systemUnits": {},
 "capacities": {
   P + "pv-canopy": {"module_area_m2": r6(pv["canopy_module_m2"]), "plan_area_m2": pv["canopy_plan_m2"], "dc_kwp": r6(pv["canopy_kwp"]), "specific_yield_kwh_per_kwp": r6(pv["canopy_yield_kwh_kwp"]), "performance_ratio": r6(pv["canopy_pr"])},
   P + "pv-facade": {"module_area_m2": pv["facade_module_m2"], "dc_kwp": r6(pv["facade_kwp"]), "specific_yield_kwh_per_kwp": r6(pv["facade_yield_kwh_kwp"])},
   P + "switchboard": {"inverter_ac_kw": 190, "peak_pv_ac_kw": r6(S["peak_pv_ac_kw"]), "peak_load_kw": r6(S["peak_load_kw"])},
   P + "grid": {"peak_import_kw": r6(ds["peak_import_kw"]), "peak_export_kw": r6(ds["peak_export_kw"]), "assumed_service_kva": 250},
   P + "gshp": {"thermal_kw": 70, "design_heat_load_kw": r6(th["peak_heat_kw"]), "cop_heating": I["PLANT"]["cop_heating"], "cop_dhw": I["PLANT"]["cop_dhw"]},
   P + "borefield": {"total_m": bo["total_m"], "peak_extraction_w_per_m": r6(bo["peak_w_per_m"]), "annual_extraction_kwh_per_m": r6(bo["annual_extraction_kwh_per_m"])},
   P + "ahu": {"design_flow_m3s": I["LOADS"]["vent_design_m3s"], "heat_recovery": I["LOADS"]["hrv_eff"], "sfp_kw_per_m3s": I["LOADS"]["sfp_kw_per_m3s"]},
 },
 "stocks": ledger_stocks, "flows": ledger_flows, "boundaryExchanges": ledger_exch,
 "kpis": {
   "K1_goal_generation_over_use": {"target": ">= 1.05", "value": r6(S["ratio"]), "generation_ac_mwh": r6(S["gen_ac_mwh"]), "site_use_mwh": r6(S["use_mwh"]),
        "definition": "AC output of on-site PV inverters / all electricity used on site (end uses + battery losses), one typical year, year-1 module condition"},
   "K2_year25_ratio": {"target": ">= 1.05", "value": r6(sens["year25_ratio"]), "definition": "K1 with 0.4 %/yr module degradation for 24 years"},
   "K3_adverse_year25_ratio": {"target": ">= 1.05", "value": r6(sens["combined_adverse_year25_ratio"]), "definition": "use +15 %, solar resource -5 %, year-25 modules (self-set robustness criterion)"},
   "K4_site_eui_kwh_per_m2": {"target": "<= %.1f (break-even for K1)" % sens["breakeven_eui_kwh_m2"], "value": r6(S["eui_kwh_m2"])},
   "K5_net_export_mwh": {"value": r6(ds["export_mwh"] - ds["import_mwh"]), "self_sufficiency": r6(S["self_sufficiency"]), "self_consumption": r6(S["self_consumption"])},
 },
 "designOptions": R["options"], "batteryOptions": R["battery_options"], "sensitivity": sens,
 "assumptions": [
   "Location: 'marine climate' taken as ASHRAE zone 4C, reference city Seattle, WA (47.6 N). No address was given.",
   "Monthly horizontal irradiation: NREL 1961-1990 data-manual values for Seattle as recalled (annual 1,232 kWh/m2); the source could not be re-fetched in this run. Covered by the -5 % resource case.",
   "Air temperature: Seattle-Tacoma 1991-2020 monthly normals (looked up in this run).",
   "Massing: 6 x 800 m2 plates, 32 m x 25 m, long facades south/north, 3.9 m floor to floor; 140 m2 of the parcel is open setback.",
   "The PV canopy may cover the full parcel (zero setback at canopy level) and is not shaded by neighbours beyond a 3 % allowance.",
   "All-electric building; no on-site combustion. 240 occupants (20 m2 GFA per person), 85 % attendance, 250 workdays, 07:00-18:00.",
   "Electric loads follow the inventory in calc_design.py (LOADS); tenant plug loads are held to that budget through lease terms and metering.",
   "Hourly values use solar time and one average-day irradiance profile per month with a 3-day brightness cycle for dispatch; no measured weather file was used.",
   "Workdays are modelled as 5 of every 7 days without holidays (261 days) in the hourly dispatch; annual end-use totals use 250 workdays.",
 ],
 "unresolved": [
   {"id": P + "u-borefield-farfield", "asset": P + "borefield", "direction": "inflow", "system": SYS, "quantity": "Conductive heat recharge of the borefield from surrounding ground", "unit": FU,
    "reason": "Needs a borefield response (g-function) simulation with site geology. The borefield stock change therefore reports only injected minus extracted heat; multi-year ground temperature drift is untested."},
   {"id": P + "u-fabric-heat", "asset": P + "floors", "direction": "stock", "system": SYS, "quantity": "Sensible heat stored in building structure and contents", "unit": SU,
    "reason": "Absolute level not estimated; a steady-periodic year is assumed so opening equals closing and it does not enter the annual balance."},
   {"id": P + "u-embodied", "asset": P + "site", "direction": "inflow", "system": SYS, "quantity": "Embodied energy and carbon of PV, battery, boreholes and envelope", "unit": "MWh",
    "reason": "Outside the annual operational boundary; not quantified. Carbon payback also needs a utility-specific grid emission factor."},
   {"id": P + "u-interconnection", "asset": P + "grid", "direction": "outflow", "system": SYS, "quantity": "Export capacity the utility feeder will accept", "unit": "kW",
    "reason": "Peak export of about 183 kW is four times peak load; the utility interconnection limit is unknown. If export is capped, annual generation falls."},
 ],
 "schemaLimitations": [
   "boundaryExchange relationships have no flowId, so they cannot be listed in the boundary's flowIds map; they are identified here by $relationshipId.",
   "The model has no property for capacities, ratings, monthly or hourly profiles, or data provenance; these are held in this ledger and results.json.",
   "Role classes are single-valued: the utility feeder both supplies and receives electricity and is typed OutputTwin because it is a net receiver; the borefield is both source and sink and is typed ProcessTwin.",
   "Energy carrier (electricity / heat / solar radiation) has no field on a flow record; it is recorded per flow in this ledger under 'carrier'.",
 ],
}
json.dump(ledger, open("ledger.json", "w"), indent=1)
print("twins", len(twins) + 1, "relationships", len(rels), "flows", len(all_flow_ids), "stocks", len(all_stock_ids), "exchanges", len(ledger_exch))
print("bore net", bore_net, "env loss", env_loss)
