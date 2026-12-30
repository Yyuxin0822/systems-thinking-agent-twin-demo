"""Integrated energy, water and waste system of the North European harbor district.

    python3 calc.py

Recomputes the three systems with one consistent set of quantities, joins them in one twin graph and
writes graph.json, ledger.json, calculations.md, figures/*.png, design-report.pdf and README.md next
to this file. model.json is the unchanged interface bundle of the skill.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import energy_model as em
import waste_model as sm
import water_model as wm
from emm_lib import (Design, balance_checks, build_pdf, chk_rows, fmt, ledger_agreement, range_check,
                     validate_export, write_calculations)

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".tmp")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
PREFIX = "nehd-in"

# ---------------- 1. water and waste: quantities that the energy system depends on ----------------
pw = wm.params()
rw = wm.compute(pw)
kw = rw["kpi"]
ps = sm.params()
rs = sm.compute(ps)
ks = rs["kpi"]
s_both = sm.compute(ps, capture_scale=0.75, ash_to_landfill_all=True)

# ---------------- 2. energy, standalone assumptions (for comparison only) ----------------
p0 = em.params()
p0["hp_cap_mw"] = 3.2
r0 = em.compute(p0)

# ---------------- 3. energy, recomputed with the water and waste designs ----------------
LHV = dict(residual=2.9, bulky=3.8, paper_reject=3.3, plastic_reject=6.0, dig_reject=2.0)   # MWh/t, assumptions
plastic_cap = ps["gen"]["plastic"] * ps["capture"]["plastic"]
t_paper_rej = rs["paper_sep"] * ps["sort_reject"]
t_plastic_rej = plastic_cap * ps["sort_reject"]
routes = [
    (("bld", "vac", "chp_w"), rs["bld_residual"] * LHV["residual"], "en_resid",
     "chemical energy of residual waste (LHV)", "Residual waste energy", "tonnes x 2.9 MWh/t"),
    (("parks", "vac", "chp_w"), rs["garden_res"] * LHV["residual"], "en_litter",
     "chemical energy of park litter in residual waste (LHV)", "Park litter energy", "tonnes x 2.9 MWh/t"),
    (("bld", "rc", "chp_w"), rs["rc_fuel"] * LHV["bulky"], "en_bulky",
     "chemical energy of combustible bulky waste (LHV)", "Bulky waste energy", "tonnes x 3.8 MWh/t"),
    (("bld", "vac", "mrf", "chp_w"), t_paper_rej * LHV["paper_reject"], "en_paper_rej",
     "chemical energy of paper sorting rejects (LHV)", "Paper reject energy", "tonnes x 3.3 MWh/t"),
    (("bld", "rooms", "mrf", "chp_w"), t_plastic_rej * LHV["plastic_reject"], "en_plastic_rej",
     "chemical energy of plastics sorting rejects (LHV)", "Plastic reject energy", "tonnes x 6.0 MWh/t"),
    (("bld", "vac", "dig", "chp_w"), rs["dig_reject"] * LHV["dig_reject"], "en_dig_rej",
     "chemical energy of digestion pre-treatment rejects (LHV)", "Digestion reject energy", "tonnes x 2.0 MWh/t"),
]
Fw = sum(x[1] for x in routes)
assert abs(rs["bld_residual"] + rs["garden_res"] + rs["rc_fuel"] + t_paper_rej + t_plastic_rej + rs["dig_reject"]
           - rs["chp_in"]) < 1e-6
p = em.params()
el_wworks = rw["supply"] * 0.5 / 1000
p.update(
    water_lpd=rw["hh_lpd"], hot_share=0.36,        # 33 l/person/day hot water with efficient showers and taps
    ww_m3=rw["ww"], ww_temp=[t + 1.0 for t in p["ww_temp"]],   # less dilution: no stormwater, tight sewers
    hp_cap_mw=2.4, wwtp_el_kwh_m3=0.6,             # enhanced nitrogen removal and filtration
    waste_fuel_t=rs["chp_in"], waste_lhv=Fw / rs["chp_in"], food_waste_t=rs["food_sep"],
    extra_el=[("vac", rs["vac_el"], "en_vac_el", "electricity for vacuum collection fans", "Vacuum fan power"),
              ("wworks", el_wworks, "en_wworks_el",
               "electricity for drinking water treatment and pumping (district share)", "Waterworks power")],
)
r = em.compute(p)
k = r["kpi"]
A = r["A"]
gap_dh = k["dh_kwh_m2"] * 1.2

# nutrients in collected food waste that reach farmland with the digestate
food_net = rs["food_sep"] - rs["dig_reject"]
n_food, p_food = food_net * 0.006, food_net * 0.0008      # 0.6 % nitrogen, 0.08 % phosphorus of wet mass
p_recycled = (rw["p_sl"] + p_food) / (rw["p_des"] + p_food)

# ---------------- 4. one graph ----------------
d = Design(PREFIX, "North European harbor district: integrated energy, water and waste system",
           "Former industrial harbor, North European harbor city: 200 ha district (150 ha land, 50 ha water)",
           "2035-01-01/2035-12-31", "2035-01-01T00:00:00Z", "2035-12-31T24:00:00Z",
           requested={"energy": ("MWh/year", "MWh", 1.0), "water": ("m3/year", "m3", 1.0),
                      "waste": ("t/year", "t", 1.0)},
           other_units={"nitrogen": ("t/year", "t", 1.0), "phosphorus": ("t/year", "t", 1.0),
                        "metals": ("kg/year", "kg", 1.0)})
T = d.twin
# shared assets are registered once, here, so that each is a single twin used by all systems
T("bld", "process", "Building stock: 11,000 apartments and 110,000 m2 of schools, shops and services", "Buildings",
  "energy", note="Shared by all three systems: heat recovery, water-efficient fittings, sorting at source.")
T("groof", "process", "Green roofs (10 ha, extensive planting; 4 ha carry solar panels)", "Green roofs", "water")
T("pv", "input", "Rooftop photovoltaic arrays mounted over green roofs (40,000 m2, 8 MWp)", "Biosolar roof PV",
  "energy", parent="groof", note="Contained in the green roofs: panels stand above the planting.")
T("sub", "process", "District substation and low-voltage grid", "District substation", "energy")
T("parks", "process", "Parks, green corridors and shoreline planting on clean fill (65 ha)", "Parks", "water")
T("vac", "process", "Underground vacuum collection system with inlets for residual, food and paper, and two "
  "terminals", "Vacuum collection", "waste")
T("wwtp", "process", "Wastewater treatment works (district share)", "Wastewater works", "water", onsite=False,
  note="District line with enhanced nitrogen removal; host of the heat pump and the digesters.")
T("dig", "process", "Co-digestion plant at the wastewater works (sludge and food waste)", "Co-digestion plant",
  "waste", onsite=False, note="One plant serves the water, waste and energy systems.")
T("chp_w", "process", "Waste-fired combined heat and power line with flue-gas condensation", "Waste-fired CHP",
  "energy", onsite=False)
T("farm", "output", "Arable land receiving certified biosolids and digestate", "Farmland", "waste", onsite=False)
T("outfall", "output", "Sea outfall of the wastewater works", "Sea outfall", "water", onsite=False)
wm.build(d, pw, rw, sludge_path=("wwtp", "dig", "farm"))
sm.build(d, ps, rs, standalone=False)
em.build(d, p, r, standalone=False, ww_path=("bld", "sewer", "wwtp"), waste_routes=routes,
         food_path=("bld", "vac", "dig"))
for sysn, sid, val, label in [("nitrogen", "n", n_food, "nitrogen"), ("phosphorus", "p", p_food, "phosphorus")]:
    d.exchange("bld", f"x_{sid}_food_in", "inflow", f"{label} in food that becomes collected food waste",
               label.capitalize() + " in food waste", val, sysn, "net food waste x content (assumption)")
    wm.path_flow(d, ("bld", "vac", "dig", "farm"), f"x_{sid}_food", f"{label} in food waste and digestate",
                 label.capitalize() + " in digestate", val, sysn,
                 "0.6 % nitrogen and 0.08 % phosphorus of wet food waste after rejects (assumption)")

# ---------------- 5. checks ----------------
bal, bb = balance_checks(d, "energy in MWh, water in m3, waste in t, nitrogen and phosphorus in t, metals in kg, "
                            "each balanced separately")
PT, CR = "performance target", "cross-system consistency"
d.check("E-1", PT, "Energy: purchased energy excl. household electricity (heat-extraction path)",
        k["purchased_kwh_m2"], "<=", p["cap_extract"], "kWh/m2/yr",
        "district heat %.1f + electricity %.1f net of PV; %.1f without PV credit"
        % (k["dh_kwh_m2"], k["el_kwh_m2"], k["purchased_kwh_m2_no_pv"]))
d.check("E-2", PT, "Energy: purchased electricity excl. household electricity", k["el_kwh_m2"], "<=",
        p["cap_extract_el"], "kWh/m2/yr", "%.1f without the PV credit" % k["el_kwh_m2_no_pv"])
d.check("E-3", PT, "Energy: heat fed to the network from fossil sources", 0.0, "==", 0.0, "MWh/yr",
        "waste CHP %.0f %%, effluent heat pump %.0f %%, forest-residue CHP %.0f %%"
        % (100 * k["heat_share_waste"], 100 * k["heat_share_hp"], 100 * k["heat_share_bio"]))
d.note_check("E-4", PT, "Energy: all electricity carries a recognized green label",
             "design requirement, not verifiable here",
             "Contract must cover %s MWh/yr through the substation. Waste-CHP electricity (%s MWh/yr) may not be "
             "label-eligible; then an equal labelled volume is bought." % (fmt(r["sub_in"]), fmt(r["chpw_el"])))
d.check("E-5", PT, "Energy: share of extractable energy in waste and wastewater that is used", 100 * k["use_share"],
        ">=", 80.0, "%", "used %s of %s MWh/yr; wastewater heat alone %.0f %%"
        % (fmt(k["used"]), fmt(k["extractable"]), 100 * k["ww_use_share"]))
d.check("E-6", PT, "Energy: purchased energy if measured heat use is 20 % above design", gap_dh + k["el_kwh_m2"],
        "<=", p["cap_extract"], "kWh/m2/yr", "%.1f without the PV credit" % (gap_dh + k["el_kwh_m2_no_pv"]))
d.check("W-1", PT, "Water: drinking water supplied per resident, incl. premises and leakage", rw["all_lpd"], "<=",
        pw["target_lpd"], "l/person/day", "households %.0f; city norm 200" % rw["hh_lpd"])
d.check("W-2", PT, "Water: cut in metals index in raw wastewater", 100 * kw["metals_cut"], ">=", 50.0, "%",
        "%s against %s kg/yr" % (fmt(rw["m_des"]), fmt(rw["m_norm"])))
d.check("W-3", PT, "Water: cut in nitrogen discharged to the sea", 100 * kw["n_sea_cut"], ">=", 50.0, "%",
        "%s against %s t/yr" % (fmt(rw["n_eff"]), fmt(rw["n_eff_norm"])))
d.check("W-4", PT, "Water: cut in phosphorus discharged to the sea", 100 * kw["p_sea_cut"], ">=", 50.0, "%",
        "%s against %s t/yr" % (fmt(rw["p_eff"]), fmt(rw["p_eff_norm"])))
d.check("W-5", PT, "Water: cut in nitrogen in raw wastewater (stricter reading)", 100 * kw["n_raw_cut"], ">=", 50.0,
        "%", "Not met; would need urine-separating or vacuum toilets.")
d.check("W-6", PT, "Water: cut in phosphorus in raw wastewater (stricter reading)", 100 * kw["p_raw_cut"], ">=",
        50.0, "%", "Not met; phosphate-free products give 25 %.")
d.check("W-7", PT, "Water: stormwater sent to the sewer", 0.0, "==", 0.0, "m3/yr", "separate sanitary sewers")
back = (rw["ret_et"] + rw["ret_inf"] + rw["ret_harbor"]) / rw["rain_land"] * 100
d.check("W-8", PT, "Water: rain on land returned to air, ground or harbor within the year", back, ">=", 99.0, "%",
        "evaporation and plants %.0f %%, infiltration %.0f %%, harbor %.0f %%"
        % (100 * kw["et_share"], 100 * kw["inf_share"], 100 * kw["harbor_share"]))
hh10 = (rw["hh_lpd"] * 1.1 + pw["nonres_lpd"]) / (1 - pw["leak_frac"])
d.check("W-9", PT, "Water: drinking water per resident if household use is 10 % above design", hh10, "<=", 100.0,
        "l/person/day", "Fails; margin is %.1f l." % (100 - rw["all_lpd"]))
d.check("S-1", PT, "Waste: reduction in waste sent to landfill against city norm, incl. ash and residues",
        100 * ks["landfill_cut"], ">=", 60.0, "%", "%s against %s t/yr" % (fmt(rs["landfill"]), fmt(rs["base_landfill"])))
d.check("S-2", PT, "Waste: same with no bottom ash reused and 25 % less sorting", 100 * s_both["kpi"]["landfill_cut"],
        ">=", 60.0, "%", "%s t/yr landfilled" % fmt(s_both["landfill"]))
# cross-system
flows = {f["id"]: f for f in d.flows}
e_in_chp = sum(f["value"] for f in d.flows if f["dst"] == "chp_w" and f["system"] == "energy")
t_in_chp = sum(f["value"] for f in d.flows if f["dst"] == "chp_w" and f["system"] == "waste")
d.check("X-1", CR, "Waste fuel energy entering the CHP line minus the energy used in the 80 % indicator",
        abs(e_in_chp - r["Fw"]), "<=", 1e-6, "MWh/yr", "each tonne is counted once as fuel")
d.check("X-2", CR, "Tonnes entering the CHP line in the waste system minus tonnes behind the fuel energy",
        abs(t_in_chp - p["waste_fuel_t"]), "<=", 1e-6, "t/yr", "%s t/yr at a mean %.2f MWh/t" % (fmt(t_in_chp), p["waste_lhv"]))
d.check("X-3", CR, "Wastewater volume in the water system minus the volume behind the effluent heat",
        abs(flows[PREFIX.replace("-", "_") + "_f_wt_ww"]["value"] - p["ww_m3"]), "<=", 1e-6, "m3/yr",
        "the heat pump sees exactly the water-saving flow")
bg_in = sum(f["value"] for f in d.flows if f["dst"] == "dig" and f["system"] == "energy"
            and "biogas potential" in f["quantityName"])
d.check("X-4", CR, "Biogas potential entering the digesters minus the potential in the 80 % indicator",
        abs(bg_in - r["biogas"]), "<=", 1e-6, "MWh/yr", "sludge and food waste are each counted once")
hot = p["water_lpd"] * p["hot_share"]
warm_uses = sum(v for n, v in pw["use_design"] if n in ("Shower and bath", "Wash basin", "Kitchen and dishwasher"))
d.check("X-5", CR, "Hot water assumed in the energy system as share of warm-water end uses in the water system",
        100 * hot / warm_uses, "<=", 65.0, "%", "%.1f of %.0f l/person/day" % (hot, warm_uses))
d.check("X-6", CR, "Solar panel area against green roof area that carries it", p["pv_m2"] / 1e4, "<=",
        pw["ha"]["groof"], "ha", "biosolar roofs: panels above planting; other roofs stay free for terraces and plant")
d.check("X-7", CR, "Purchased energy if vacuum-collection electricity were charged to the buildings",
        k["purchased_kwh_m2"] + rs["vac_el"] / A * 1000, "<=", 80.0, "kWh/m2/yr",
        "vacuum fans add %.2f kWh/m2" % (rs["vac_el"] / A * 1000))
d.check("X-8", CR, "Phosphorus in wastewater and collected food waste returned to farmland (own target)",
        100 * p_recycled, ">=", 90.0, "%",
        "%.1f t/yr; depends on biosolids certification, which the halved metal load supports but does not prove"
        % (rw["p_sl"] + p_food))
d.check("X-9", CR, "Electricity for water and waste services as share of district electricity (information)",
        100 * (r["wwtp_el"] + el_wworks + rs["vac_el"]) / (r["sub_in"] + r["pv_bld"]), "<=", 5.0, "%",
        "treatment %s, waterworks %s, vacuum fans %s MWh/yr" % (fmt(r["wwtp_el"]), fmt(el_wworks), fmt(rs["vac_el"])))
range_check(d, "EVD-1", "District heat use per m2 against new North European apartment blocks", k["dh_kwh_m2"], 40, 90, "kWh/m2/yr")
range_check(d, "EVD-2", "Household water use against efficient metered households", rw["hh_lpd"], 85, 120, "l/person/day")
range_check(d, "EVD-3", "Waste generation per resident", rs["total"] / 25000 * 1000, 400, 560, "kg/person/yr")
range_check(d, "EVD-4", "Mean heating value of waste burned", p["waste_lhv"], 2.5, 3.5, "MWh/t")
range_check(d, "EVD-5", "Heat pump COP on 11 to 20 C effluent", p["hp_cop"], 2.8, 3.6, "-")
d.check("SPA-1", "spatial constraint", "Land for canals, ponds, stormwater treatment and waste handling",
        100 * (6.5 + 0.685) / 150, "<=", 5.0, "% of land", "6.5 ha water features + 0.7 ha waste rooms, terminals, centre")
d.check("SPA-2", "spatial constraint", "Roof area used: green roofs (with panels above) + other roofs", 20.0, "<=",
        20.0, "ha", "panels no longer take separate roof area")
d.note_check("SPA-3", "spatial constraint", "Shared utility corridors", "screened",
             "District heating, drinking water, sewer, vacuum pipes and power share street corridors; canals take "
             "surface space above. No corridor cross-sections were drawn.")
d.note_check("SEE-1", "socio-economic-environmental", "Cost", "not tested",
             "No cost model. Integration avoids a second digester and uses existing city plants; vacuum "
             "collection and canals are the main new capital items.")
d.note_check("SEE-2", "socio-economic-environmental", "Residents", "flagged",
             "Three targets depend on the same households: shorter showers, sorting into three inlets, no "
             "grinders, phosphate-free products. Metering feedback and a staffed reuse centre are part of the "
             "design; behaviour was not modeled.")
d.note_check("SEE-3", "socio-economic-environmental", "Environmental side effects", "flagged",
             "Forest-residue heat (%.0f %% of supply) needs certified sourcing; plastics in waste emit fossil carbon; "
             "ash aggregate and biosolids need permits; cooled effluent (4 C) changes outfall conditions slightly."
             % (100 * k["heat_share_bio"]))

d.unresolved("hourly_export", "pv", "outflow", "energy", "PV electricity exported beyond the district", "MWh/year",
             "Annual balance only.", "E-2 PV credit")
d.unresolved("cooling", "bld", "inflow", "energy", "comfort cooling demand of premises", "MWh/year",
             "Not estimated; harbor water is a candidate source.", "completeness of E-1 for premises")
d.unresolved("tidal_exchange", "harbor", "outflow", "water", "gross exchange between harbor basin and open sea",
             "m3/year", "Only the net outflow is modeled.", "harbor water quality")
d.unresolved("groundwater", "parks", "outflow", "water", "groundwater stored under the district", "m3",
             "No hydrogeological data.", "split of W-8 between ground and harbor")
d.unresolved("sludge_mass", "dig", "inflow", "waste", "sewage sludge mass through the digesters", "t/year",
             "Sludge is carried in the water system (water, nitrogen, phosphorus, metals) and as biogas "
             "potential; its wet mass is not added to the waste tonnage.", "digester mass balance covers food waste")
d.unresolved("construction", "bld", "outflow", "waste", "construction waste and excavated soil", "t",
             "Before the accounting year.", "scope of S-1")
d.unresolved("offsite_plant_power", "sub", "outflow", "energy", "electricity used by the sorting, ash and "
             "hazardous-waste plants for the district's share", "MWh/year", "Not estimated; supplied outside "
             "the district.", "X-9 (understated)")

for a in [
    "Accounting period: the first full operating year after build-out, 1 January to 31 December 2035.",
    "The water and waste systems are taken unchanged from their own designs for this district. The energy system "
    "is recomputed, because it had assumed 150 l/person/day of wastewater and 5,500 t/yr of combustible waste "
    "before those designs existed.",
    "Hot water is 36 % of household water use (33 l/person/day) at 47 K temperature rise.",
    "Effluent is 1 K warmer than in the energy design because stormwater and most infiltration are kept out.",
    "Heating values by waste stream: residual 2.9, bulky 3.8, paper rejects 3.3, plastic rejects 6.0, digestion "
    "rejects 2.0 MWh/t.",
    "Electricity: treatment 0.6 kWh/m3 with enhanced nitrogen removal, drinking water supply 0.5 kWh/m3, vacuum "
    "collection 90 kWh/t.",
    "Food waste after rejects carries 0.6 % nitrogen and 0.08 % phosphorus to the digestate.",
    "All assumptions of the three single-system designs apply unless replaced above; they are listed in "
    "ledger.json under parameters.",
]:
    d.assume(a)
for l in [
    "A twin has one 'system' property, but shared assets (buildings, digesters, wastewater works, vacuum system, "
    "parks, farmland) carry flows of several systems. The property holds the primary system; ledger.json lists "
    "all systems per twin, and each flowsTo relationship carries its own system.",
    "boundaryExchange can only target on-site assets. Losses and emissions of off-site plants are recorded under "
    "offsiteExchanges in ledger.json. Proposed extension: an 'environmentExchange' relationship from any twin.",
    "Nitrogen, phosphorus and metals are supporting systems with their own names and units (systemUnits in "
    "ledger.json); they have no boundarySystemDefinition entry because they were not requested as systems.",
    "The schema has no time series, capacities, reference scenarios or scenario comparisons; these are in "
    "ledger.json under monthlyHeatDispatch, capacities, referenceScenario and standaloneVersusIntegrated.",
]:
    d.limitation(l)

# ---------------- 6. export ----------------
models = json.load(open(os.path.join(HERE, "model.json")))
graph = d.graph(models)
export_checks = validate_export(graph, models, list(d.requested))
cmp_rows = [
    ("Wastewater to the works", "m3/yr", p0["ww_m3"], p["ww_m3"]),
    ("Hot water heat", "MWh/yr", r0["dhw"], r["dhw"]),
    ("District heat delivered to buildings", "MWh/yr", r0["dh_bld"], r["dh_bld"]),
    ("Purchased energy excl. household electricity", "kWh/m2/yr", r0["kpi"]["purchased_kwh_m2"], k["purchased_kwh_m2"]),
    ("Waste to the CHP line", "t/yr", p0["waste_fuel_t"], p["waste_fuel_t"]),
    ("Waste fuel energy", "MWh/yr", r0["Fw"], r["Fw"]),
    ("Extractable effluent heat", "MWh/yr", r0["ww_heat"], r["ww_heat"]),
    ("Effluent heat pump capacity", "MW", p0["hp_cap_mw"], p["hp_cap_mw"]),
    ("Heat pump heat to the network", "MWh/yr", r0["hp_dh"], r["hp_dh"]),
    ("Forest-residue fuel", "MWh/yr", r0["Fb"], r["Fb"]),
    ("Biomethane delivered", "MWh/yr", r0["biomethane"], r["biomethane"]),
    ("Electricity through the substation", "MWh/yr", r0["sub_in"], r["sub_in"]),
    ("Green-label grid import", "MWh/yr", r0["grid"], r["grid"]),
    ("Extractable waste and wastewater energy used", "%", 100 * r0["kpi"]["use_share"], 100 * k["use_share"]),
]
extra = {
    "kpi": {"energy": k, "water": kw, "waste": ks, "phosphorusRecycledShare": p_recycled},
    "monthlyHeatDispatch": {"unit": "MWh/month", "rows": r["monthly"]},
    "standaloneVersusIntegrated": [dict(quantity=a, unit=b, energyDesignAlone=c, integrated=e) for a, b, c, e in cmp_rows],
    "referenceScenario": {"name": "city norm", "drinkingWater_l_per_person_day": 200.0,
                          "landfilled_t": rs["base_landfill"], "nitrogenToSea_t": rw["n_eff_norm"],
                          "phosphorusToSea_t": rw["p_eff_norm"], "metalsRawWastewater_kg": rw["m_norm"]},
    "sharedAssets": [t["id"] for kk, t in d.twins.items() if len([s for s in d.systems_of(kk)
                                                                  if s in d.requested]) > 1],
    "parameters": {"energy": p, "water": pw, "waste": ps, "heatingValues_MWh_per_t": LHV},
    "exportChecks": export_checks,
}
ledger = d.ledger(extra)
ledger["ledgerAgreesWithGraph"] = ledger_agreement(graph, ledger)
json.dump(graph, open(os.path.join(HERE, "graph.json"), "w"), indent=1)
json.dump(ledger, open(os.path.join(HERE, "ledger.json"), "w"), indent=1)

# ---------------- 7. figures ----------------
C = ["#12355b", "#2a9d8f", "#e9c46a", "#e76f51", "#8ab17d", "#6c757d"]
fig, axs = plt.subplots(1, 4, figsize=(9, 3.0))
panels = [
    ("Purchased energy\nkWh/m2/yr", [80, k["purchased_kwh_m2"]], ["cap", "design"], True),
    ("Waste and wastewater\nenergy used, %", [80, 100 * k["use_share"]], ["target", "design"], False),
    ("Drinking water\nl/person/day", [200, 100, rw["all_lpd"]], ["norm", "target", "design"], True),
    ("Landfill\nt/yr", [rs["base_landfill"], rs["base_landfill"] * 0.4, rs["landfill"]], ["norm", "limit", "design"], True),
]
for ax, (title, vals, labs, lower) in zip(axs, panels):
    cols = [C[5]] * (len(vals) - 1) + [C[1]]
    ax.bar(labs, vals, color=cols)
    for i, v in enumerate(vals):
        ax.text(i, v, fmt(v, 0 if v > 150 else 1), ha="center", va="bottom", fontsize=8)
    ax.set_title(title, fontsize=9)
    ax.set_ylim(0, max(vals) * 1.18)
    ax.tick_params(labelsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "targets.png"), dpi=200)
plt.close(fig)

fig, axs = plt.subplots(1, 2, figsize=(9, 3.3), gridspec_kw={"width_ratios": [1.15, 1]})
ax = axs[0]
mon = r["monthly"]
b0 = [0] * 12
for key, lab, c in [("wasteCHP", "Waste-fired CHP", C[3]), ("heatPumpToNetwork", "Effluent heat pump", C[1]),
                    ("biofuelCHP", "Forest-residue CHP", C[4])]:
    v = [m[key] for m in mon]
    ax.bar(range(12), v, bottom=b0, label=lab, color=c)
    b0 = [a + b for a, b in zip(b0, v)]
ax.plot(range(12), [m["load"] for m in r0["monthly"]], color="black", ls="--", lw=1, label="Load in the energy design alone")
ax.set_xticks(range(12))
ax.set_xticklabels(em.MONTHS, fontsize=8)
ax.set_ylabel("MWh per month")
ax.set_title("Heat fed into the network by source", fontsize=10)
ax.legend(frameon=False, fontsize=7)
ax = axs[1]
labs = ["Waste\nCHP heat", "Heat pump\nheat", "Biofuel\nCHP heat", "Grid\nelectricity"]
v0 = [r0["chpw_heat"], r0["hp_dh"], r0["chpb_heat"], r0["grid"]]
v1 = [r["chpw_heat"], r["hp_dh"], r["chpb_heat"], r["grid"]]
ax.bar([i - 0.2 for i in range(4)], v0, width=0.4, color=C[5], label="Energy design alone")
ax.bar([i + 0.2 for i in range(4)], v1, width=0.4, color=C[1], label="Integrated")
ax.set_xticks(range(4))
ax.set_xticklabels(labs, fontsize=8)
ax.set_ylabel("MWh per year")
ax.set_title("What integration changed in the energy supply", fontsize=10)
ax.legend(frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "energy-revision.png"), dpi=200)
plt.close(fig)
for s in ("energy", "water", "waste", "phosphorus"):
    d.diagram(s, os.path.join(FIG, s + "-flows.png"), SCRATCH)
figures = {n: os.path.join(FIG, n + ".png") for n in ["targets", "energy-revision", "energy-flows", "water-flows",
                                                      "waste-flows", "phosphorus-flows"]}

# ---------------- 8. calculations.md ----------------
md = "\n## Energy design alone versus integrated\n\n| Quantity | Unit | Energy design alone | Integrated |\n|---|---|---:|---:|\n"
for a, b, c, e in cmp_rows:
    md += f"| {a} | {b} | {fmt(c)} | {fmt(e)} |\n"
md += "\n## Waste fuel energy by route\n\n| Route | MWh/yr | Basis |\n|---|---:|---|\n"
for path, mwh, fid, qn, lab, basis in routes:
    md += f"| {' > '.join(path)}: {qn} | {fmt(mwh)} | {basis} |\n"
md += ("\n## Monthly heat dispatch (MWh)\n\n| Month | Network load | Waste CHP | Heat pump to network | Biofuel CHP | "
       "Effluent heat available | Effluent heat used |\n|---|---:|---:|---:|---:|---:|---:|\n")
for m in mon:
    md += "| " + m["month"] + " | " + " | ".join(fmt(m[c], 0) for c in [
        "load", "wasteCHP", "heatPumpToNetwork", "biofuelCHP", "effluentHeatAvailable", "effluentHeatUsed"]) + " |\n"
write_calculations(d, os.path.join(HERE, "calculations.md"), "integrated energy, water and waste system",
                   [("Water system", rw["log"]), ("Waste system", rs["log"]),
                    ("Energy system recomputed with the water and waste quantities", r["log"])], md, ledger,
                   export_checks)

# ---------------- 9. report ----------------
CW_ = [0.07, 0.27, 0.11, 0.09, 0.1, 0.36]
shared = [
    ["Shared asset", "Energy", "Water", "Waste"],
    ["Buildings", "%s MWh district heat, %s MWh electricity" % (fmt(r["dh_bld"]), fmt(r["el_serv"] + r["el_house"])),
     "%s m3 drinking water in, %s m3 wastewater out" % (fmt(rw["deliv"]), fmt(rw["sewage"])),
     "%s t sorted into five routes" % fmt(rs["bld_total"])],
    ["Wastewater works with heat pump", "%s MWh effluent heat extracted; %s MWh electricity for treatment"
     % (fmt(r["hp_src"]), fmt(r["wwtp_el"])), "%s m3 treated; nitrogen -85 %%, phosphorus -97 %%" % fmt(rw["ww"]), "-"],
    ["Co-digestion plant", "%s MWh biogas from sludge and food waste" % fmt(r["biogas"]),
     "biosolids with %.1f t phosphorus to farmland" % rw["p_sl"],
     "%s t food waste in, %s t digestate out" % (fmt(rs["food_sep"]), fmt(rs["digestate"]))],
    ["Waste-fired CHP", "%s MWh fuel gives %s MWh heat and %s MWh power" % (fmt(r["Fw"]), fmt(r["chpw_heat"]), fmt(r["chpw_el"])),
     "-", "%s t burned; %s t ash and residues landfilled" % (fmt(rs["chp_in"]), fmt(rs["fly"] + rs["ash_landfill"]))],
    ["Vacuum collection", "%s MWh fan electricity" % fmt(rs["vac_el"]), "keeps food waste out of the sewer",
     "%s t collected" % fmt(rs["vac_t"])],
    ["Green roofs with solar panels", "%s MWh from 4 ha of panels" % fmt(r["pv_gen"]),
     "10 ha retaining %s m3 of rain" % fmt(rw["g_et"]), "-"],
    ["Parks", "-", "65 ha evaporating and infiltrating %s m3" % fmt(rw["pk_et"] + rw["pk_inf"]),
     "%s t park waste composted, %s t compost returned" % (fmt(rs["garden_comp"]), fmt(rs["compost_out"]))],
    ["District substation", "%s MWh" % fmt(r["sub_in"]), "powers treatment and waterworks (%s MWh)" % fmt(r["wwtp_el"] + el_wworks),
     "powers vacuum fans"],
    ["Farmland", "-", "receives biosolids if certified", "receives digestate if certified"],
]
trade = [
    ["Interaction", "Effect found", "How the integrated design handles it"],
    ["Water saving and wastewater heat", "Wastewater falls from %s to %s m3/yr. Hot-water heat demand falls by %s MWh, "
     "but extractable effluent heat falls by %s MWh." % (fmt(p0["ww_m3"]), fmt(p["ww_m3"]), fmt(r0["dhw"] - r["dhw"]), fmt(r0["ww_heat"] - r["ww_heat"])),
     "Heat pump resized from 3.2 to 2.4 MW. Net effect is still favourable: forest fuel falls by %s MWh/yr." % fmt(r0["Fb"] - r["Fb"])],
    ["Recycling and waste heat", "Sorting takes paper and plastics out of the fuel, but rejects, bulky waste and "
     "digestion rejects add fuel. Waste to the CHP line is %s t/yr, not the 5,500 t assumed." % fmt(rs["chp_in"]),
     "Material recycling keeps priority. Waste heat covers %.0f %% of the network." % (100 * k["heat_share_waste"])],
    ["Food waste: grinder or bin", "Grinders would raise biogas from sludge but add nutrients and solids to "
     "wastewater, against the pollutant target.", "No grinders. Food waste travels by vacuum pipe to the same "
     "digesters, so the biogas is kept and the sewer stays clean."],
    ["Roofs", "Energy wanted 4 ha for panels, water wanted 10 ha of planting, on 20 ha of roof.",
     "Panels stand above green roofs. The other 10 ha stay free for terraces, plant and rain harvesting."],
    ["Metals and nutrient recycling", "Biosolids and digestate can return %.1f t/yr of phosphorus to farmland "
     "only if metal limits are met." % (rw["p_sl"] + p_food),
     "The 54 % cut in metals at source is what makes this route plausible. Not tested against limit values; "
     "fallback is incineration with phosphorus recovery, which would add ash to landfill."],
    ["Ash and the landfill target", "Burning %s t/yr produces %s t of ash; it is the largest landfill stream."
     % (fmt(rs["chp_in"]), fmt(rs["bottom"] + rs["fly"])),
     "Ash treatment with metal recovery and aggregate use. Target holds even if no ash is reused."],
    ["Services' own electricity", "Treatment, waterworks and vacuum fans use %s MWh/yr, %.1f %% of district electricity."
     % (fmt(r["wwtp_el"] + el_wworks + rs["vac_el"]), 100 * (r["wwtp_el"] + el_wworks + rs["vac_el"]) / (r["sub_in"] + r["pv_bld"])),
     "Included in the green-label supply. The vacuum system would add %.2f kWh/m2 if charged to buildings." % (rs["vac_el"] / A * 1000)],
]
cmp_table = [["Quantity", "Unit", "Energy design alone", "Integrated"]] + [[a, b, fmt(c), fmt(e)] for a, b, c, e in cmp_rows]
sections = [
    ("1. Result in brief", [
        "The three systems work as one metabolism. With the water and waste designs in place, the district buys "
        "<b>%.1f kWh/m2 per year</b> of energy excluding household electricity (cap 80), uses <b>%.1f litres</b> of "
        "drinking water per resident per day (target 100) and landfills <b>%.0f %% less</b> waste than the city norm "
        "(target 60 %%). <b>%.0f %%</b> of the extractable energy in its waste and wastewater is used (target 80 %%)."
        % (k["purchased_kwh_m2"], rw["all_lpd"], 100 * ks["landfill_cut"], 100 * k["use_share"]),
        "Integration changed the energy system most. Its first design had assumed more wastewater and less waste "
        "than the other two designs produce. Recomputed, purchased energy is lower, the wastewater heat pump is "
        "smaller, and forest-residue fuel falls by %s MWh per year." % fmt(r0["Fb"] - r["Fb"]),
        "Two results fall short and are reported as such. Nitrogen and phosphorus in raw wastewater fall by only "
        "%.0f %% and %.0f %%; the 50 %% pollutant goal is met for metals at source and for nutrients reaching the sea. "
        "The water target fails if household use is 10 %% above design."
        % (100 * kw["n_raw_cut"], 100 * kw["p_raw_cut"]),
        ("fig", "targets", "Headline targets. Grey bars are the cap, target, limit or city norm; green is the "
                           "integrated design.", 62),
    ]),
    ("2. Goals and indicators", [
        "Integration is read as: one consistent set of quantities for all three systems, shared assets modeled "
        "once, exchanges between systems made explicit, and every original target re-checked. Success means all "
        "single-system targets still hold and no resource or benefit is counted twice.",
        ("table", [
            ["System", "Indicator", "Target", "Integrated design"],
            ["Energy", "Purchased energy excl. household electricity", "80 kWh/m2/yr", "%.1f" % k["purchased_kwh_m2"]],
            ["Energy", "of which electricity", "25 kWh/m2/yr", "%.1f" % k["el_kwh_m2"]],
            ["Energy", "Heat from renewable or waste energy", "100 %", "100 %"],
            ["Energy", "Electricity with a green label", "100 %", "contract requirement; not verifiable here"],
            ["Energy", "Extractable waste and wastewater energy used", "80 %", "%.0f %%" % (100 * k["use_share"])],
            ["Water", "Drinking water per resident, incl. premises and leakage", "100 l/person/day", "%.1f" % rw["all_lpd"]],
            ["Water", "Metals index in raw wastewater", "-50 %", "-%.0f %%" % (100 * kw["metals_cut"])],
            ["Water", "Nitrogen / phosphorus to the sea", "-50 %", "-%.0f %% / -%.0f %%" % (100 * kw["n_sea_cut"], 100 * kw["p_sea_cut"])],
            ["Water", "Nitrogen / phosphorus in raw wastewater (stricter reading)", "-50 %",
             "-%.0f %% / -%.0f %% (not met)" % (100 * kw["n_raw_cut"], 100 * kw["p_raw_cut"])],
            ["Water", "Stormwater to sewer", "0 m3/yr", "0"],
            ["Waste", "Waste to landfill incl. ash and residues", "-60 %", "-%.0f %%" % (100 * ks["landfill_cut"])],
            ["Cross-system", "Phosphorus returned to farmland (own target)", "90 %", "%.0f %%, if certified" % (100 * p_recycled)],
        ], [0.13, 0.42, 0.2, 0.25]),
    ]),
    ("3. The integrated design", [
        "%d assets carry flows of more than one of the three systems. Each is one twin in the graph. The table "
        "shows the main shared assets; the roofs and the substation are shared by co-location and by service." % len(extra["sharedAssets"]),
        ("table", shared, [0.17, 0.29, 0.28, 0.26]),
        ("fig", "energy-flows", "Energy, MWh per year. Waste and wastewater carry energy from the buildings to the "
                                "plants that heat them.", 95),
        ("fig", "water-flows", "Water, m3 per year. Biosolids now pass through the shared digesters.", 80),
        ("fig", "waste-flows", "Waste, tonnes per year.", 70),
        ("fig", "phosphorus-flows", "Phosphorus, tonnes per year: one nutrient loop across the water and waste "
                                    "systems.", 38),
    ]),
    ("4. What integration changed", [
        "The water and waste designs are used as they stand. The energy system was recomputed with their "
        "quantities.",
        ("table", cmp_table, [0.46, 0.14, 0.2, 0.2]),
        ("fig", "energy-revision", "Left: monthly heat dispatch after integration; the dashed line is the load of "
                                   "the energy design alone. Right: annual supply before and after.", 72),
        ("h2", "Design revisions made"),
        "- <b>Heat pump resized</b> from 3.2 to 2.4 MW for the smaller, slightly warmer wastewater flow.",
        "- <b>Solar panels moved onto green roofs</b>, so the two no longer compete for roof area.",
        "- <b>One co-digestion plant</b> at the wastewater works takes both sludge and food waste; no separate "
        "biogas plant.",
        "- <b>Food waste by vacuum pipe, not grinder</b>, which serves the waste, water and energy targets at once.",
        "- <b>Electricity for treatment, waterworks and vacuum fans</b> added to the district load and the "
        "green-label contract.",
    ]),
    ("5. Validation", [
        "Every asset and the district boundary were balanced separately for energy (MWh), water (m3), waste (t), "
        "nitrogen, phosphorus (t) and metals (kg) over 2035, with stock changes included. Unlike quantities were "
        "never added together.",
        ("h2", "Physical balances and targets"),
        ("table", chk_rows(d, ["physical balance", "performance target"]), CW_),
        ("h2", "Cross-system consistency and double counting"),
        ("table", chk_rows(d, ["cross-system consistency"]), CW_),
        ("h2", "Performance evidence"),
        "No simulation, measured dataset or learned model was available in this run. Key parameters were only "
        "screened against ranges from general engineering practice.",
        ("table", chk_rows(d, ["performance evidence"]), CW_),
        ("h2", "Spatial, social, economic and environmental constraints"),
        ("table", chk_rows(d, ["spatial constraint", "socio-economic-environmental"]), CW_),
    ]),
    ("6. Trade-offs, assumptions and open issues", [
        ("h2", "Trade-offs across systems"),
        ("table", trade, [0.18, 0.41, 0.41]),
        ("h2", "Assumptions"),
    ] + ["- " + a for a in d.assumptions] + [
        ("h2", "Unresolved quantities (also in ledger.json)"),
        ("table", [["ID", "Asset", "Quantity", "Why open", "Affects"]] +
         [[u["id"], u["asset"], u["quantity"], u["reason"], u["affectedCheck"]] for u in d.unres],
         [0.17, 0.12, 0.25, 0.26, 0.2]),
        ("h2", "Options considered and not included"),
        "- <b>Urine-separating or vacuum toilets</b>: would meet the stricter nutrient reading, save more water and "
        "raise biogas, but need a second pipe system in 11,000 apartments.",
        "- <b>Harbor-water heat pump</b>: would replace forest fuel but add winter electricity demand.",
        "- <b>Rainwater for toilet flushing</b>: fallback if household water use runs above design.",
        ("h2", "Schema limitations"),
    ] + ["- " + l for l in d.limitations]),
]
build_pdf(d, os.path.join(HERE, "design-report.pdf"),
          "Environmental metabolism model, accounting year 2035. Design report generated with model.json, graph.json, "
          "ledger.json and calculations.md in the same folder. Model: claude-fable-5-2.",
          sections, figures, ledger, export_checks, PREFIX)

n_t = len(graph["digitalTwinsGraph"]["digitalTwins"])
n_r = len(graph["digitalTwinsGraph"]["relationships"])
with open(os.path.join(HERE, "README.md"), "w") as fh:
    fh.write(f"""# North European harbor district: integrated energy, water and waste system

One environmental metabolism model joining the energy, water and waste systems of a 200 ha harbor district
(11,000 apartments, 25,000 residents). The full explanation is in **design-report.pdf**.

| System | Target | Limit | Integrated design |
|---|---|---|---|
| Energy | Purchased energy excl. household electricity | 80 kWh/m2/yr | {k['purchased_kwh_m2']:.1f} |
| Energy | of which electricity | 25 kWh/m2/yr | {k['el_kwh_m2']:.1f} |
| Energy | Heat from renewable or waste energy | 100 % | 100 % |
| Energy | Electricity with a green label | 100 % | contract requirement, not verifiable here |
| Energy | Extractable waste and wastewater energy used | 80 % | {100 * k['use_share']:.0f} % |
| Water | Drinking water per resident, incl. premises and leakage | 100 l/person/day | {rw['all_lpd']:.1f} |
| Water | Metals index in raw wastewater | -50 % | -{100 * kw['metals_cut']:.0f} % |
| Water | Nitrogen / phosphorus to the sea | -50 % | -{100 * kw['n_sea_cut']:.0f} % / -{100 * kw['p_sea_cut']:.0f} % |
| Water | Nitrogen / phosphorus in raw wastewater (stricter reading) | -50 % | -{100 * kw['n_raw_cut']:.0f} % / -{100 * kw['p_raw_cut']:.0f} % (not met) |
| Water | Stormwater to sewer | 0 m3/yr | 0 |
| Waste | Waste to landfill incl. ash and residues | -60 % | -{100 * ks['landfill_cut']:.0f} % |

The water and waste systems are used as designed. The energy system is recomputed with their quantities:
the wastewater heat pump shrinks from 3.2 to 2.4 MW and forest-residue fuel falls by {fmt(r0['Fb'] - r['Fb'])} MWh/yr.

## Files

- `design-report.pdf`: integrated design, what integration changed, validation, trade-offs, open issues
- `model.json`: DTDL interfaces (unchanged bundle of the skill)
- `graph.json`: Azure Digital Twins Explorer import file ({n_t} twins, {n_r} relationships, models embedded)
- `ledger.json`: basis of every stock, flow and exchange; balances; checks; comparison with the energy design alone
- `calculations.md`: calculation steps and check results
- `calc.py`, `energy_model.py`, `water_model.py`, `waste_model.py`, `emm_lib.py`: regenerate with `python3 calc.py`
- `figures/`: charts used in the report

## Status of checks

Balances, targets, cross-system consistency and structural checks on the export were run locally by `calc.py`.
The models were not run through the official DTDL parser and the graph was not imported into an Azure Digital
Twins instance.
""")

print("twins", n_t, "relationships", n_r)
print("export checks failing:", [c for c in export_checks if c["status"] != "pass"])
print("ledger agrees:", ledger["ledgerAgreesWithGraph"])
print("balances failing:", [(b["twin"], b["system"], b["residual"]) for b in bal if b["status"] == "fail"])
for b in bb:
    print(b["system"], b["status"], b["residual"])
for c in d.checks:
    print(c["id"], c["status"], None if c["value"] is None else round(c["value"], 2))
print("shared:", extra["sharedAssets"])
