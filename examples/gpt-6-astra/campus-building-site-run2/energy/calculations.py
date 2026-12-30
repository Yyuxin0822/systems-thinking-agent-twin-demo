#!/usr/bin/env python3
"""Reproducible annual energy design. Standard library only.

python calculations.py --check
python calculations.py --reproduce /absolute/path/to/new-empty-directory

The default is read-only. Reproduction refuses a nonempty destination and never
changes the delivered package. build-report.py independently regenerates the PDF.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
P = "cbsr2e_"
MODEL = "dtmi:com:example:"
UNIT = "MWh/year"


def r(x):
    value = round(float(x), 10)
    return 0.0 if value == 0 else value


def read(p):
    return json.loads(Path(p).read_text())


def dump(p, x):
    Path(p).write_text(json.dumps(x, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def calculate(inputs):
    a, g = inputs["assumptions"], inputs["given"]
    area = g["floor_area_m2"]
    load = {k: r(v * area / 1000) for k, v in inputs["end_use_eui_kwh_per_m2_year"].items()}
    end_use = sum(load.values())
    pv = {}
    for name in ("roof", "canopy"):
        module_area = a[name + "_module_area_m2"]
        solar = module_area * a["plane_of_array_irradiation_kwh_per_m2_year"] / 1000
        dc = solar * a["module_reference_efficiency"] * a["dc_performance_factor"]
        ac = dc * a["inverter_efficiency"]
        pv[name] = {"module_area_m2": module_area, "capacity_kwp": r(module_area * a["module_power_density_kwp_per_m2"]), "incident_solar_mwh": r(solar), "dc_mwh": r(dc), "ac_mwh": r(ac), "non_electric_release_mwh": r(solar - dc)}
    total = {k: r(sum(p[k] for p in pv.values())) for k in pv["roof"]}
    total["inverter_loss_mwh"] = r(total["dc_mwh"] - total["ac_mwh"])
    distribution = r(end_use * a["distribution_loss_fraction_of_end_use"])
    ac_use = r(end_use + distribution)
    # Conservative primary KPI includes generation-conversion loss in denominator.
    strict_use = r(ac_use + total["inverter_loss_mwh"])
    grid_import = r(ac_use - a["direct_pv_served_load_mwh_year"])
    grid_export = r(total["ac_mwh"] - a["direct_pv_served_load_mwh_year"])
    gains = r(sum(load[k] for k in ("ventilation_fans", "lighting", "plug_and_process", "controls_and_network")))
    cooling = r(area * a["cooling_eui_kwh_per_m2_year"] / 1000)
    heating = r(area * a["heating_eui_kwh_per_m2_year"] / 1000)
    assert abs(cooling / a["cooling_seasonal_cop"] - load["cooling_compressor"]) < 1e-8
    assert abs(heating / a["heating_seasonal_cop"] - load["heating_compressor"]) < 1e-8
    thermal = {
        "space_cooling_mwh": cooling,
        "space_heating_mwh": heating,
        "internal_gains_mwh": gains,
        "cooling_season_environment_gain_mwh": r(cooling - gains * a["internal_gains_cooling_season_fraction"]),
        "heating_season_environment_loss_mwh": r(heating + gains * (1 - a["internal_gains_cooling_season_fraction"])),
        "hvac_rejected_mwh": r(cooling + load["cooling_compressor"]),
        "hvac_ambient_absorbed_mwh": r(heating - load["heating_compressor"]),
        "dhw_generated_mwh": r(load["hot_water_heat_pump"] * a["hot_water_seasonal_cop"]),
        "dhw_ambient_absorbed_mwh": r(load["hot_water_heat_pump"] * (a["hot_water_seasonal_cop"] - 1)),
        "tank_loss_mwh": a["tank_standing_loss_mwh_year"],
        "dhw_use_release_mwh": r(load["hot_water_heat_pump"] * a["hot_water_seasonal_cop"] - a["tank_standing_loss_mwh_year"])
    }
    stocks = {
        "tank_thermal_mwh": r(a["hot_water_tank_volume_m3"] * a["water_density_kg_per_m3"] * a["water_specific_heat_kj_per_kg_K"] * (a["hot_water_tank_temperature_C"] - a["thermal_reference_temperature_C"]) / 3600000),
        "building_thermal_mwh": r(area * a["building_effective_heat_capacity_wh_per_m2_K"] * (a["building_endpoint_temperature_C"] - a["thermal_reference_temperature_C"]) / 1000000)
    }
    scenarios = []
    base_yield = total["ac_mwh"] * 1000 / total["capacity_kwp"]
    for s in inputs["scenario_definitions"]:
        y = base_yield if s["specific_ac_yield_kwh_per_kwp"] is None else s["specific_ac_yield_kwh_per_kwp"]
        generation = total["capacity_kwp"] * y / 1000
        scenario_use = ac_use * s["end_use_multiplier"] + generation * (1 / a["inverter_efficiency"] - 1)
        scenarios.append({"name": s["name"], "specific_ac_yield_kwh_per_kwp": r(y), "end_use_multiplier": s["end_use_multiplier"], "generation_mwh": r(generation), "site_use_including_inverter_loss_mwh": r(scenario_use), "generation_ratio": r(generation / scenario_use), "margin_above_105pct_mwh": r(generation - g["minimum_generation_ratio"] * scenario_use), "passes": generation >= g["minimum_generation_ratio"] * scenario_use})
    threshold_generation = g["minimum_generation_ratio"] * ac_use / (1 - g["minimum_generation_ratio"] * (1 / a["inverter_efficiency"] - 1))
    return {
        "units": {"annual_energy": "MWh/year", "stock": "MWh", "power": "kW", "pv_nameplate": "kWp DC"},
        "end_use_mwh": load, "end_use_total_mwh": r(end_use), "end_use_eui_kwh_per_m2_year": r(end_use * 1000 / area),
        "pv": pv, "pv_total": total,
        "distribution_loss_mwh": distribution,
        "site_ac_use_mwh": ac_use,
        "site_use_including_inverter_loss_mwh": strict_use,
        "generation_ratio_primary": r(total["ac_mwh"] / strict_use),
        "generation_ratio_ac_only": r(total["ac_mwh"] / ac_use),
        "target_mwh": r(g["minimum_generation_ratio"] * strict_use),
        "margin_above_target_mwh": r(total["ac_mwh"] - g["minimum_generation_ratio"] * strict_use),
        "grid_import_mwh": grid_import, "grid_export_mwh": grid_export, "net_grid_export_mwh": r(grid_export - grid_import),
        "thermal": thermal, "stocks": stocks,
        "spatial": {"site_m2": r(g["site_area_ha"] * 10000), "building_footprint_m2": r(area / a["storeys"]), "canopy_m2": a["canopy_ground_area_m2"], "access_m2": a["access_hardscape_area_m2"], "landscape_m2": a["landscape_area_m2"], "plant_m2": a["plant_service_area_m2"]},
        "specific_ac_yield_kwh_per_kwp": r(base_yield), "scenarios": scenarios,
        "minimum_specific_ac_yield_at_base_load_kwh_per_kwp": r(threshold_generation * 1000 / total["capacity_kwp"]),
        "minimum_specific_ac_yield_at_10pct_higher_load_kwh_per_kwp": r(threshold_generation * 1.1 * 1000 / total["capacity_kwp"]),
        "minimum_pv_capacity_at_1050_yield_and_10pct_higher_load_kwp": r(threshold_generation * 1.1 / 1.05),
        "maximum_end_use_eui_at_base_yield_kwh_per_m2_year": r((total["ac_mwh"] / g["minimum_generation_ratio"] - total["inverter_loss_mwh"]) / (1 + a["distribution_loss_fraction_of_end_use"]) * 1000 / area)
    }


def build(inputs, model, c):
    period = inputs["period"]
    a, t, load = inputs["assumptions"], c["thermal"], c["end_use_mwh"]
    twins, rels = [], []
    ledger = {"designId": inputs["design_id"], "inputPolicy": inputs["input_policy"], "sourceRequest": inputs["frozen_request"], "period": period,
      "designStage": "Assumption-based concept, not a weather simulation, construction design, or verified operating result.",
      "calculationConventions": "PV array AC contributions, direct PV use, total loads, KPI margins and scenario values are derived allocations/aggregates, not additional physical transfers. Only the selected base operating design is instantiated in graph.json; scenario changes are parametric sensitivity tests, not simultaneous flows.",
      "boundary": {"space": "Entire 5000 m2 site, 3400 m2 two-storey building and all operational energy assets; public utility network is off-site.", "requestedSystem": "energy", "accounting": "Annual energy totals; electricity, solar radiation and thermal energy kept identifiable by carrier in ledger. Sum only for first-law energy balance, never as an electrical generation credit.", "primaryKPI": "PV AC generation / (all end-use electricity + electrical distribution loss + PV inverter conversion loss) >= 1.05. Inverter loss included conservatively. Ambient heat and solar radiation are not credited as generated electricity.", "exclusions": "Embodied energy, construction, off-site transport and upstream utility losses are outside operational boundary. No combustion fuels, export credits, purchased renewable certificates or off-site generation. Ordinary teaching/office use assumed; laboratory/process/EV loads require a new demand assessment.", "grid": "Grid connected, bidirectional; annual import/export split is an assumed allocation, not an hourly dispatch result. Supply and export capacity approvals unresolved."},
      "systemUnits": {"energy": {"flowUnit": UNIT, "stockUnit": "MWh", "flowToStockFactor": 1.0}}, "assets": {}, "stocks": {}, "flows": {}, "boundaryExchanges": {}, "assumptions": [], "unresolved": [], "schemaLimitations": [],
      "evidence": [{"id": "E1", "type": "human_request", "content": "3400 m2 floor area; 0.5 ha site; humid subtropical climate; annual generation >=105% of use."}, {"id": "E2", "type": "permitted_skill", "content": "Original environmental-metabolism-modeling SKILL.md, references/dtdl-export.md and references/model.json; no -v2 or other designs used."}, {"id": "E3", "type": "export_validation_only", "url": "https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph", "content": "Current documentation reviewed during this run: DTDL v2 supported, JSON graph import can include models, preview then Save. Documentation does not expose the exact JSON envelope; that structure follows the bundled export instruction. This source supplies no design numbers."}]}
    def asset(key, name, label, role, capacity, receives, transforms, accumulates, releases, offsite=False):
        tid = P + key
        twins.append({"$dtId": tid, "$metadata": {"$model": MODEL + role + "Twin;2"}, "name": name, "displayName": label, "system": "energy", "stock": {}})
        ledger["assets"][tid] = {"role": role.lower(), "location": "off-site" if offsite else "on-site", "capacitiesAndLayout": capacity, "receives": receives, "transforms": transforms, "accumulates": accumulates, "releases": releases, "capacityBasis": "explicit concept design assumption; not a selected product or verified peak-load sizing"}
        return tid
    asset("site", "Campus building and site physical assembly", "Campus site", "Process", {"siteArea_m2": 5000}, "contained infrastructure", "physical assembly only", "stocks held by child assets", "transfers modeled at child assets")
    asset("building", "Campus occupied building fabric and conditioned-space assembly", "Campus building", "Process", {"floorArea_m2": 3400, "storeys": 2, "footprint_m2": 1700, "effectiveHeatCapacity_Wh_per_m2_K": 50}, "heat gains and space heat", "envelope and ventilation thermal exchange", "effective fabric thermal energy", "cooling extraction and heat loss")
    asset("roof_pv", "Rooftop photovoltaic module assembly", "Roof PV", "Input", {"DC_kWp": 180, "moduleArea_m2": 900, "reservedLayout_m2": 1080}, "incident solar radiation", "solar radiation into DC electricity", "no annual retained energy modeled", "DC electricity and non-electric solar release")
    asset("canopy_pv", "Photovoltaic shade-canopy module and support assembly", "Canopy PV", "Input", {"DC_kWp": 120, "moduleArea_m2": 600, "groundReservation_m2": 750}, "incident solar radiation", "solar radiation into DC electricity", "no annual retained energy modeled", "DC electricity and non-electric solar release")
    asset("inverters", "Photovoltaic inverters and DC collection assembly", "PV inverters", "Process", {"AC_kW": 250, "annualEfficiency": 0.97}, "PV DC electricity", "DC into AC", "annual net change assumed nil", "AC electricity and heat")
    asset("switchboard", "Site main switchboard, revenue meter and distribution feeders", "Main switchboard", "Process", {"preliminaryService_kVA": 400, "distributionLossFraction": 0.01}, "PV AC and utility AC", "distribution and bidirectional metering", "annual net change assumed nil", "end-use electricity, export and wiring heat")
    asset("hvac", "Reversible heat pump and air-side cooling/heating plant assembly", "Heat pump HVAC", "Process", {"cooling_kW_thermal": 220, "heating_kW_thermal": 120, "coolingSeasonalCOP": 4, "heatingSeasonalCOP": 3}, "electricity, extracted indoor heat and ambient heat", "reversible heat transfer including latent cooling budget", "annual net change assumed nil", "space heating and outdoor rejection")
    asset("fans", "Dedicated outdoor-air and ventilation fan assembly", "Ventilation fans", "Process", {"electricityBudget_MWh_year": 30.6}, "electricity", "air movement; eventual internal heat", "annual net change assumed nil", "internal heat")
    asset("lighting", "Efficient luminaires and occupancy/daylight control assembly", "Lighting", "Output", {"electricityBudget_MWh_year": 27.2}, "electricity", "lighting; eventual internal heat", "annual net change assumed nil", "internal heat")
    asset("plugs", "Campus teaching, office and plug-equipment assembly", "Campus equipment", "Output", {"electricityBudget_MWh_year": 81.6}, "electricity", "equipment service; eventual internal heat", "no annual stored energy change assumed", "internal heat")
    asset("controls", "Building management, monitoring and network equipment assembly", "Controls and network", "Output", {"electricityBudget_MWh_year": 6.8}, "electricity", "control, metering and communication", "no annual stored energy change assumed", "internal heat")
    asset("site_services", "External site lighting, circulation pumps and service equipment", "Site services", "Output", {"electricityBudget_MWh_year": 20.4}, "electricity", "site services; eventual heat", "annual net change assumed nil", "outdoor heat and light")
    asset("dhw_hp", "Outdoor domestic-hot-water heat pump assembly", "Hot-water heat pump", "Process", {"thermal_kW": 20, "seasonalCOP": 2.8}, "electricity and ambient heat", "ambient heat uplift", "annual net change assumed nil", "heat into hot-water assembly")
    asset("hot_water", "Insulated hot-water tank, distribution and draw-off assembly", "Hot-water assembly", "Output", {"tank_m3": 2, "storedWater_C": 60, "reference_C": 20, "standingLoss_MWh_year": 1.8}, "hot-water heat", "buffering and delivery of heated water", "tank sensible heat relative to 20 C", "draw-off thermal energy and standing heat loss")
    asset("utility", "Existing public electricity distribution network connection", "Utility network", "Input", {"importExportApproval": "unresolved"}, "site export", "external grid network not balanced in full", "off-site stock outside study", "electricity imports to site", True)
    byid = {x["$dtId"]: x for x in twins}
    def stock(key, asset_key, quantity, label, value, basis):
        sid, aid = P + "s_" + key, P + asset_key
        q = {"quantityName": quantity, "displayName": label, "opening": r(value), "closing": r(value), "unit": "MWh"}
        byid[aid]["stock"][sid] = q
        ledger["stocks"][sid] = {**q, "asset": aid, "system": "energy", "openingTime": "Y1 start", "closingTime": "Y2 start", "period": period, "basis": basis, "status": "estimated cyclic operating stock, not storage capacity"}
    stock("tank_heat", "hot_water", "Sensible thermal energy in tank water above 20 degrees C", "Tank stored heat", c["stocks"]["tank_thermal_mwh"], "2 m3 x 1000 kg/m3 x 4.186 kJ/kg/K x (60-20) K / 3600000; matched endpoint temperatures. Tank water energy only, not total assembly material inventory.")
    stock("fabric_heat", "building", "Effective building fabric thermal energy above 20 degrees C", "Fabric stored heat", c["stocks"]["building_thermal_mwh"], "3400 m2 x assumed 50 Wh/m2/K x (24-20) K / 1000000. Lumped effective fabric, not an as-built material inventory; matched endpoint state.")
    def flow(key, src, dst, quantity, label, value, carrier, basis):
        fid, rid = P + "f_" + key, P + "r_" + key
        q = {"quantityName": quantity, "displayName": label, "value": r(value), "unit": UNIT}
        rels.append({"$relationshipId": rid, "$sourceId": P + src, "$targetId": P + dst, "$relationshipName": "flowsTo", "name": quantity, "system": "energy", "flow": {fid: q}})
        ledger["flows"][fid] = {**q, "relationshipId": rid, "source": P + src, "destination": P + dst, "system": "energy", "carrier": carrier, "period": period, "basis": basis, "boundaryStatus": "crossing" if "utility" in (src, dst) else "internal"}
    def exch(key, asset_key, direction, quantity, label, value, carrier, basis):
        rid = P + "x_" + key
        q = {"direction": direction, "system": "energy", "quantityName": quantity, "displayName": label, "value": r(value), "unit": UNIT}
        rels.append({"$relationshipId": rid, "$sourceId": P + "boundary", "$targetId": P + asset_key, "$relationshipName": "boundaryExchange", **q})
        ledger["boundaryExchanges"][rid] = {**q, "asset": P + asset_key, "carrier": carrier, "period": period, "basis": basis}
    for key in ("roof", "canopy"):
        p = c["pv"][key]
        flow(key + "_dc", key + "_pv", "inverters", key.title() + " photovoltaic DC electricity", key.title() + " DC", p["dc_mwh"], "electricity_DC", "module area x irradiation x reference efficiency x DC performance factor")
        exch(key + "_sun", key + "_pv", "inflow", key.title() + " module incident solar energy", key.title() + " sunlight", p["incident_solar_mwh"], "solar_radiation", "module plane area x assumed 1450 kWh/m2/year; not site-wide solar")
        exch(key + "_release", key + "_pv", "outflow", key.title() + " non-electric solar energy release", key.title() + " solar release", p["non_electric_release_mwh"], "thermal_and_reflected_radiation", "incident solar minus DC; includes reflection, thermal conversion losses and availability/clipping losses; subcomponents unresolved")
    flow("pv_ac", "inverters", "switchboard", "Net photovoltaic AC electricity generation", "PV AC generation", c["pv_total"]["ac_mwh"], "electricity_AC", "PV DC x assumed annual inverter efficiency 0.97")
    exch("inverter_heat", "inverters", "outflow", "Inverter conversion heat release", "Inverter heat", c["pv_total"]["inverter_loss_mwh"], "thermal", "PV DC minus PV AC")
    flow("grid_import", "utility", "switchboard", "Imported utility electricity", "Grid import", c["grid_import_mwh"], "electricity_AC", "end use + distribution loss - assumed direct PV use 180 MWh/year; unvalidated allocation")
    flow("grid_export", "switchboard", "utility", "Exported photovoltaic electricity", "Grid export", c["grid_export_mwh"], "electricity_AC", "PV AC generation - assumed direct PV use 180 MWh/year; no curtailment assumed")
    flow("cooling_electricity", "switchboard", "hvac", "Cooling compressor electricity", "Cooling electricity", load["cooling_compressor"], "electricity_AC", "3400 m2 x 20 kWh/m2/year; cooling thermal load / seasonal COP 4")
    flow("heating_electricity", "switchboard", "hvac", "Heating compressor electricity", "Heating electricity", load["heating_compressor"], "electricity_AC", "3400 m2 x 3 kWh/m2/year; heating thermal load / seasonal COP 3")
    for dst, keys, label in (("fans", ("ventilation_fans",), "Fan electricity"), ("lighting", ("lighting",), "Lighting electricity"), ("plugs", ("plug_and_process",), "Equipment electricity"), ("controls", ("controls_and_network",), "Control electricity"), ("site_services", ("site_services",), "Site electricity"), ("dhw_hp", ("hot_water_heat_pump",), "Hot-water electricity")):
        flow(dst + "_electricity", "switchboard", dst, label, label, sum(load[k] for k in keys), "electricity_AC", "3400 m2 x corresponding EUI budget / 1000; end-use components in calculations.json")
    exch("wire_heat", "switchboard", "outflow", "Electrical distribution heat release", "Wiring heat", c["distribution_loss_mwh"], "thermal", "assumed 1% of end-use electricity")
    for src, key, label in (("fans", "ventilation_fans", "Fan internal heat"), ("lighting", "lighting", "Lighting internal heat"), ("plugs", "plug_and_process", "Equipment internal heat"), ("controls", "controls_and_network", "Control internal heat")):
        flow(src + "_heat", src, "building", label, label, load[key], "thermal", "100% of electrical energy eventually becomes internal heat; no annual retained energy assumed")
    flow("cooling_heat", "building", "hvac", "Heat extracted by space cooling including latent load", "Cooling extraction", t["space_cooling_mwh"], "thermal", "3400 m2 x assumed 80 kWh thermal/m2/year")
    flow("heating_heat", "hvac", "building", "Useful space heating delivery", "Space heat", t["space_heating_mwh"], "thermal", "3400 m2 x assumed 9 kWh thermal/m2/year")
    exch("cooling_reject", "hvac", "outflow", "Outdoor heat rejection during cooling", "Cooling rejection", t["hvac_rejected_mwh"], "thermal", "space cooling extraction + cooling compressor electricity")
    exch("heating_ambient", "hvac", "inflow", "Outdoor heat absorbed during space heating", "Ambient heating input", t["hvac_ambient_absorbed_mwh"], "thermal", "space heating output minus heating compressor electricity")
    exch("building_gain", "building", "inflow", "Net envelope and ventilation gain in cooling season", "Cooling-season gain", t["cooling_season_environment_gain_mwh"], "thermal", "cooling load minus 85% of annual internal gains; inferred compatibility residual, not simulated weather evidence")
    exch("building_loss", "building", "outflow", "Net envelope and ventilation loss in heating season", "Heating-season loss", t["heating_season_environment_loss_mwh"], "thermal", "heating delivery + 15% of annual internal gains; inferred compatibility residual, not simulated weather evidence")
    exch("site_release", "site_services", "outflow", "Final outdoor site service energy dissipation", "Site service release", load["site_services"], "thermal_and_light", "annual terminal electrical energy eventually released; no annual stored energy assumed")
    exch("dhw_ambient", "dhw_hp", "inflow", "Ambient heat absorbed for hot water", "Hot-water ambient input", t["dhw_ambient_absorbed_mwh"], "thermal", "hot-water heat-pump electricity x (COP-1)")
    flow("dhw_heat", "dhw_hp", "hot_water", "Heat delivered to domestic hot water", "Hot-water heat", t["dhw_generated_mwh"], "thermal", "hot-water heat-pump electricity x assumed seasonal COP 2.8")
    exch("tank_loss", "hot_water", "outflow", "Hot-water assembly standing heat loss", "Tank heat loss", t["tank_loss_mwh"], "thermal", "assumed annual standing loss to external plant area")
    exch("draw_heat", "hot_water", "outflow", "Hot-water draw-off energy released after use", "Draw-off heat", t["dhw_use_release_mwh"], "thermal", "hot-water generation - standing loss; water supply/return mass outside requested energy accounting")
    for x in twins:
        if x["$dtId"] not in (P + "site", P + "utility"):
            rels.append({"$relationshipId": P + "contains_" + x["$dtId"][len(P):], "$sourceId": P + "site", "$targetId": x["$dtId"], "$relationshipName": "spatiallyContains"})
    rels.append({"$relationshipId": P + "bounded_by", "$sourceId": P + "site", "$targetId": P + "boundary", "$relationshipName": "boundedBy"})
    boundary = {"$dtId": P + "boundary", "$metadata": {"$model": MODEL + "SpatiotemporalBoundary;2"}, "spaceExtent": "5000 m2 campus site, including 3400 m2 building, rooftop and canopy PV, utility meter and all on-site energy assets.", "period": period, "isEnvironment": True, "stockIds": {k: True for k in ledger["stocks"]}, "flowIds": {k: True for k in ledger["flows"]}, "boundarySystemDefinition": {"energy": {"flowUnit": UNIT, "stockUnit": "MWh", "flowToStockFactor": 1.0}}}
    twins.append(boundary)
    for key, value in a.items():
        ledger["assumptions"].append({"id": "A_" + key, "parameter": key, "value": value, "basis": "explicit engineering assumption selected for this concept; no external performance evidence supplied", "source": "design-inputs.json"})
    ledger["assumptions"].extend([
      {"id": "A_end_use", "parameter": "end_use_eui_kwh_per_m2_year", "value": inputs["end_use_eui_kwh_per_m2_year"], "basis": "teaching/office energy budget including all stated site services, not a benchmark or simulation"},
      {"id": "A_zero_stock_change", "parameter": "annual_other_asset_stock_change", "value": 0.0, "unit": "MWh", "basis": "steady repeating operation of conversion/distribution assets with no storage function; zero is an explicit cyclic-state condition, not a substitute for missing capacity or inventory"}])
    unresolved = [
      ("weather", P + "roof_pv", "inflow", "Local plane-of-array solar resource", "kWh/m2/year", "No geographic location, weather file, horizon or shade survey. 1450 is an assumption; PV yield and degradation require site study.", "Actual generation target unverified"),
      ("demand", P + "building", "inflow", "Actual annual and hourly site energy demand", UNIT, "No occupancy, calendar, process loads, ventilation rates or metered history. 75 kWh/m2/year is a design budget.", "Actual demand and hourly match unverified"),
      ("thermal", P + "building", "inflow/outflow", "Weather-resolved envelope, ventilation and latent heat exchanges", UNIT, "147.73/52.53 MWh are derived compatibility residuals, not independently predicted gains/losses; detailed thermal and moisture model missing.", "Comfort, humidity and peak HVAC sizing unverified"),
      ("pv_release_split", P + "roof_pv", "outflow", "Separate reflected, thermal and unavailable solar energy components", UNIT, "Only total non-electric solar release estimated; independent components and canopy components unresolved.", "Aggregate first-law balance only"),
      ("grid", P + "utility", "inflow/outflow", "Hourly import, export, curtailment and service peaks", "kW", "No hourly simulation or utility agreement. 180 MWh direct use is an illustrative allocation; no daily autonomy claim.", "Grid capacity and revenue not validated"),
      ("structure", P + "site", "not_applicable", "Roof/canopy strength and safe buildable geometry", "not_quantified", "No survey, orientation, drainage, wind or structural data. Two-storey massing and area reservations need confirmation.", "Spatial fit is arithmetic, not permit-ready geometry"),
      ("economics", P + "site", "not_applicable", "Capital cost, tariff, lifecycle cost and embodied impacts", "not_quantified", "No supplier quotes, tariffs, budget, material inventory or carbon factors permitted/supplied.", "Economic optimum and lifecycle impact untested"),
      ("material_stocks", P + "site", "not_applicable", "Installed material and refrigerant inventories", "not_quantified", "Not needed in annual operational-energy balances; design does not quantify embodied material stocks or refrigerant leakage.", "Lifecycle environmental balance incomplete"),
      ("import", P + "boundary", "not_applicable", "Official DTDL validation and Azure import", "not_applicable", "No official DTDL parser or Azure instance used. Local structural validation and current documentation review only.", "Actual cloud import untested")]
    for key, aid, direction, quantity, unit, reason, affected in unresolved:
        ledger["unresolved"].append({"id": P + "u_" + key, "asset": aid, "direction": direction, "system": "energy", "quantity": quantity, "unit": unit, "reason": reason, "affectedCheck": affected})
    ledger["schemaLimitations"] = [{"id": "SL1", "limitation": "Bundled DTDL has no per-quantity carrier, timing, capacity, uncertainty, evidence or unresolved fields.", "resolution": "Keep agreed model unchanged. ledger.json links those fields by exact stock/flow/exchange or asset ID; period also stored on boundary. No undeclared properties are added."}, {"id": "SL2", "limitation": "Bundled boundary interface does not declare displayName.", "resolution": "Boundary itself has no undeclared label; all asset twins and every quantity/exchange have 1-30 character displayName."}]
    graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": model, "digitalTwinsGraph": {"digitalTwins": twins, "relationships": rels}}
    ledger["designResults"] = {k: c[k] for k in ("generation_ratio_primary", "target_mwh", "margin_above_target_mwh", "site_use_including_inverter_loss_mwh", "scenarios")}
    return graph, ledger


def validate(model, graph, ledger, c, inputs):
    checks = []
    def check(name, result):
        if not result:
            raise AssertionError(name)
        checks.append({"check": name, "status": "PASS"})
    def finite(x):
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            return math.isfinite(x)
        if isinstance(x, dict): return all(finite(v) for v in x.values())
        if isinstance(x, list): return all(finite(v) for v in x)
        return True
    check("finite JSON numbers", finite([model, graph, ledger, c]))
    ids = {m["@id"]: m for m in model}
    check("exact five agreed interfaces and DTDL v2 context", set(ids) == {MODEL + x + ";2" for x in ("Twin", "InputTwin", "ProcessTwin", "OutputTwin", "SpatiotemporalBoundary")} and all(m["@context"] == "dtmi:dtdl:context;2" for m in model))
    check("Explorer envelope and embedded model agreement", set(graph) == {"digitalTwinsFileInfo", "digitalTwinsModels", "digitalTwinsGraph"} and graph["digitalTwinsFileInfo"] == {"fileVersion": "1.0.0"} and graph["digitalTwinsModels"] == model)
    ts = graph["digitalTwinsGraph"]["digitalTwins"]
    rs = graph["digitalTwinsGraph"]["relationships"]
    ti = {x["$dtId"]: x for x in ts}
    check("unique twin and relationship IDs", len(ti) == len(ts) and len({x["$relationshipId"] for x in rs}) == len(rs))
    boundary = ti[P + "boundary"]
    assets = {k: v for k, v in ti.items() if k != P + "boundary"}
    def contents(mid):
        m = ids[mid]
        return ({x["name"]: x for x in m.get("contents", [])} | contents(m["extends"])) if "extends" in m else {x["name"]: x for x in m.get("contents", [])}
    schemas = {s["@id"]: s for m in model for s in m.get("schemas", [])}
    def type_ok(v, sch):
        if sch == "string": return isinstance(v, str)
        if sch == "boolean": return isinstance(v, bool)
        if sch == "double": return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        if isinstance(sch, str): return type_ok(v, schemas[sch])
        if sch["@type"] == "Map": return isinstance(v, dict) and all(type_ok(k, sch["mapKey"]["schema"]) and type_ok(x, sch["mapValue"]["schema"]) for k, x in v.items())
        if sch["@type"] == "Object": return isinstance(v, dict) and set(v) == {f["name"] for f in sch["fields"]} and all(type_ok(v[f["name"]], f["schema"]) for f in sch["fields"])
        if sch["@type"] == "Enum": return v in [x["enumValue"] for x in sch["enumValues"]]
        raise ValueError(sch)
    for x in ts:
        mid = x["$metadata"]["$model"]
        assert mid in ids
        spec = {k: v for k, v in contents(mid).items() if v["@type"] == "Property"}
        assert set(x) - {"$dtId", "$metadata"} == set(spec)
        assert all(type_ok(x[k], spec[k]["schema"]) for k in spec)
    check("all twin declared and inherited property names and types", True)
    stocks, flows, exchanges = {}, {}, {}
    def is_a(mid, target):
        return mid == target or ("extends" in ids[mid] and is_a(ids[mid]["extends"], target))
    for x in rs:
        assert x["$sourceId"] in ti and x["$targetId"] in ti
        src, dst = ti[x["$sourceId"]], ti[x["$targetId"]]
        spec = contents(src["$metadata"]["$model"])[x["$relationshipName"]]
        assert spec["@type"] == "Relationship" and is_a(dst["$metadata"]["$model"], spec["target"])
        props = {p["name"]: p for p in spec.get("properties", [])}
        assert set(x) - {"$relationshipId", "$sourceId", "$targetId", "$relationshipName"} == set(props)
        assert all(type_ok(x[k], props[k]["schema"]) for k in props)
        if x["$relationshipName"] == "flowsTo":
            for fid, q in x["flow"].items():
                assert fid not in flows
                flows[fid] = (x, q)
        if x["$relationshipName"] == "boundaryExchange": exchanges[x["$relationshipId"]] = x
    for aid, x in assets.items():
        for sid, q in x["stock"].items():
            assert sid not in stocks
            stocks[sid] = (aid, q)
    check("relationship declarations endpoints target types and quantity structures", True)
    check("global stock and flow ID uniqueness", not set(stocks) & set(flows))
    labels = [x["displayName"] for x in assets.values()] + [q["displayName"] for _, q in stocks.values()] + [q["displayName"] for _, q in flows.values()] + [q["displayName"] for q in exchanges.values()]
    check("every asset and quantity displayName 1-30 characters", all(1 <= len(x) <= 30 for x in labels))
    check("single requested energy system and exact annual conversion", boundary["boundarySystemDefinition"] == {"energy": {"flowUnit": UNIT, "stockUnit": "MWh", "flowToStockFactor": 1.0}} and boundary["isEnvironment"] is True and all(x["system"] == "energy" for x in assets.values()))
    contained = {x["$targetId"] for x in rs if x["$relationshipName"] == "spatiallyContains"}
    onsite = set(assets) - {P + "utility"}
    check("site containment leaves utility off-site", contained == onsite - {P + "site"} and all(x["$sourceId"] == P + "site" for x in rs if x["$relationshipName"] == "spatiallyContains"))
    adj = {}
    for x in rs:
        if x["$relationshipName"] == "spatiallyContains": adj.setdefault(x["$sourceId"], []).append(x["$targetId"])
    def walk(node, chain):
        assert node not in chain
        for dest in adj.get(node, []): walk(dest, chain | {node})
    for node in adj: walk(node, set())
    check("containment acyclic", True)
    check("single site boundedBy relationship", [(x["$sourceId"], x["$targetId"]) for x in rs if x["$relationshipName"] == "boundedBy"] == [(P + "site", P + "boundary")])
    check("boundary stock and flow references exactly complete", boundary["stockIds"] == {k: True for k in stocks} and boundary["flowIds"] == {k: True for k, (x, q) in flows.items() if x["$sourceId"] in onsite or x["$targetId"] in onsite})
    check("ledger quantity keys agree exactly", set(stocks) == set(ledger["stocks"]) and set(flows) == set(ledger["flows"]) and set(exchanges) == set(ledger["boundaryExchanges"]))
    for key, (aid, q) in stocks.items():
        assert all(ledger["stocks"][key][k] == v for k, v in q.items()) and ledger["stocks"][key]["asset"] == aid
        assert q["unit"] == "MWh"
    for key, (x, q) in flows.items():
        l = ledger["flows"][key]
        assert all(l[k] == v for k, v in q.items()) and l["source"] == x["$sourceId"] and l["destination"] == x["$targetId"] and l["relationshipId"] == x["$relationshipId"]
        assert q["unit"] == UNIT and q["value"] >= 0
    for key, x in exchanges.items():
        l = ledger["boundaryExchanges"][key]
        assert all(l[k] == x[k] for k in ("direction", "system", "quantityName", "displayName", "value", "unit")) and l["asset"] == x["$targetId"]
        assert x["unit"] == UNIT and x["value"] >= 0 and x["$sourceId"] == P + "boundary" and x["$targetId"] in onsite
    check("ledger values units timing and links agree with reopened graph", all("period" in x for group in (ledger["stocks"], ledger["flows"], ledger["boundaryExchanges"]) for x in group.values()))
    balances = {}
    for aid in sorted(onsite):
        ins = sum(q["value"] for x, q in flows.values() if x["$targetId"] == aid)
        outs = sum(q["value"] for x, q in flows.values() if x["$sourceId"] == aid)
        ins += sum(x["value"] for x in exchanges.values() if x["$targetId"] == aid and x["direction"] == "inflow")
        outs += sum(x["value"] for x in exchanges.values() if x["$targetId"] == aid and x["direction"] == "outflow")
        delta = sum(q["closing"] - q["opening"] for aa, q in stocks.values() if aa == aid)
        residual = r(ins - outs - delta)
        assert abs(residual) < 1e-8
        balances[aid] = {"input_MWh": r(ins), "output_MWh": r(outs), "stock_change_MWh": r(delta), "residual_MWh": residual, "status": "PASS_assumption_based" if aid != P + "site" else "CONTAINER_no_local_flows"}
    bi = sum(q["value"] for x, q in flows.values() if x["$sourceId"] not in onsite and x["$targetId"] in onsite) + sum(x["value"] for x in exchanges.values() if x["direction"] == "inflow")
    bo = sum(q["value"] for x, q in flows.values() if x["$sourceId"] in onsite and x["$targetId"] not in onsite) + sum(x["value"] for x in exchanges.values() if x["direction"] == "outflow")
    delta = sum(q["closing"] - q["opening"] for _, q in stocks.values())
    check("every on-site asset first-law balance and annual stock change", True)
    check("whole-boundary first-law energy balance", abs(bi - bo - delta) < 1e-8)
    check("electrical bus and generation-use-export identity", abs(c["pv_total"]["dc_mwh"] + c["grid_import_mwh"] - c["site_use_including_inverter_loss_mwh"] - c["grid_export_mwh"]) < 1e-8)
    s = c["spatial"]
    check("5000 m2 nonoverlapping ground allocation and roof reservation", abs(sum(v for k, v in s.items() if k != "site_m2") - s["site_m2"]) < 1e-8 and inputs["assumptions"]["roof_layout_allowance_m2"] <= s["building_footprint_m2"] and c["pv"]["roof"]["module_area_m2"] <= inputs["assumptions"]["roof_layout_allowance_m2"] and c["pv"]["canopy"]["module_area_m2"] <= s["canopy_m2"])
    check("base annual generation >=105% of conservative site energy use", c["generation_ratio_primary"] >= inputs["given"]["minimum_generation_ratio"])
    check("1050 yield with +10% demand passes", c["scenarios"][1]["passes"])
    return {"scope": "Local custom validation of JSON, agreed DTDL structure, ledger and arithmetic; not official DTDL parser certification or Azure import.", "status": "PASS_local_checks_with_unresolved_performance_evidence", "checks": checks, "counts": {"models": len(model), "asset_twins": len(assets), "boundaries": 1, "relationships": len(rs), "stock_entries": len(stocks), "flow_entries": len(flows), "boundary_exchanges": len(exchanges)}, "asset_energy_balances": balances, "boundary_energy_balance": {"input_MWh": r(bi), "output_MWh": r(bo), "stock_change_MWh": r(delta), "residual_MWh": r(bi-bo-delta)}, "unvalidated": ["site-specific weather, load, humidity and hourly simulation", "actual generation/use target", "peak plant sizing, structural and utility approvals", "economics, lifecycle impacts and accessibility layout", "official DTDL parser and Azure import"], "stress_test_failures": [s for s in c["scenarios"] if not s["passes"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="read-only comparison with all delivered JSON")
    parser.add_argument("--reproduce", type=Path, help="write JSON outputs only to a new/empty directory")
    args = parser.parse_args()
    inp, model = read(ROOT / "design-inputs.json"), read(ROOT / "model.json")
    c = calculate(inp)
    graph, ledger = build(inp, model, c)
    v = validate(model, graph, ledger, c, inp)
    products = {"calculations.json": c, "graph.json": graph, "ledger.json": ledger, "validation.json": v}
    if args.reproduce:
        out = args.reproduce.resolve()
        if out.exists() and any(out.iterdir()): raise SystemExit("Destination must be new or empty; delivered files are never overwritten.")
        out.mkdir(parents=True, exist_ok=True)
        for name, obj in products.items(): dump(out / name, obj)
        for name in ("design-inputs.json", "model.json"):
            shutil.copyfile(ROOT / name, out / name)
        # Reopen exported files, rather than checking only in-memory data.
        validate(read(out / "model.json"), read(out / "graph.json"), read(out / "ledger.json"), read(out / "calculations.json"), read(out / "design-inputs.json"))
        print("Reproduced and reopened JSON files in " + str(out))
    else:
        for name, expected in products.items():
            assert read(ROOT / name) == expected, "Reproduction mismatch: " + name
        validate(model, read(ROOT / "graph.json"), read(ROOT / "ledger.json"), read(ROOT / "calculations.json"), inp)
        print(json.dumps({"status": "PASS", "local_checks": len(v["checks"]), "counts": v["counts"], "generation_ratio": c["generation_ratio_primary"], "boundary_balance_MWh": v["boundary_energy_balance"]}, indent=2))


if __name__ == "__main__":
    main()
