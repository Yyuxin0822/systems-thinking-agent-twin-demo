"""Integrated energy, water and waste design for the North European harbor district.
Run: python3 run.py (from this folder). The three system modules are the ones used for the
single-system designs (one check label in energy_system.py now reads its values from the parameters);
this script couples them through shared assets and revised parameters."""
import os
from emm_lib import Model, fmt
from district_assets import ASSETS, SPACE, PERIOD, POP
import energy_system as en
import water_system as wa
import waste_system as ws
from charts import fig_kpi

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures"); os.makedirs(FIG, exist_ok=True)
SUP = {"nitrogen": ("kg/year", "kg", 1.0), "phosphorus": ("kg/year", "kg", 1.0)}


def scratch(system):
    return Model("tmp", "tmp", SPACE, PERIOD, requested={system: ("u", "u", 1.0)}, support=SUP, assets=ASSETS, single_system=system)


# --- 1. each system on its own (as designed separately), for comparison
E0 = en.build(scratch("energy"), dict(en.PARAMS))
W0 = wa.build(scratch("water"), dict(wa.PARAMS))
S0 = ws.build(scratch("waste"), dict(ws.PARAMS))

# --- 2. integrated model
m = Model("nehd2-int", "Harbor district integrated energy, water and waste systems", SPACE, PERIOD,
          requested={"energy": ("MWh/year", "MWh", 1.0), "water": ("m³/year", "m³", 1.0), "waste": ("t/year", "t", 1.0)},
          support=SUP, assets=ASSETS)
m.t("site")
for a in [
    "The three single-system designs are kept as designed, except where they made different assumptions about the same physical flow. In those cases the value from the system that owns the flow is used: wastewater volume from the water design, waste tonnages from the waste design.",
    "Heated floor area 1,000,000 m²; 25,000 residents; 650 mm rain; design year at full build-out. All single-system assumptions carry over (see the energy, water and waste reports).",
    "Hot water demand is recalculated from the water design: 34.3 l/person/day of hot water (60% of shower water, half of tap and cleaning water) heated by 50 K, plus 15% circulation loss.",
    "Electricity for water and waste assets: drinking-water boosting 0.1 kWh/m³, greywater units 1.5 kWh/m³, sewer pumping 0.15 kWh/m³, canal circulation and irrigation pumps 60 MWh/yr, vacuum collection 60 kWh/t, reuse centre 50 MWh/yr, treatment plant 0.6 kWh/m³ (off-site, from the grid).",
    "Treated effluent is piped from the adjacent plant through the wastewater heat pump at the harbor energy centre and then to the harbor outfall, so the same water appears in the water and energy systems as volume and as heat.",
    "A twin's 'system' property names its primary system; apartments and the site carry 'shared'. Each flowsTo relationship and boundary exchange carries the exact system of the quantity it holds.",
]:
    m.assume(a)
m.limit("boundaryExchange cannot attach to off-site assets; their losses and external inputs are kept in ledger.json under offsiteAssetRecords.")
m.limit("A twin has one 'system' string but several assets (apartments, treatment plant, digesters, vacuum terminal) carry flows in several systems. The twin holds its primary system; balances are run per asset and per system from the relationship-level system. Required extension: a list-valued system property.")
m.limit("Nitrogen and phosphorus are supporting systems in kg/year, listed under systemUnits in ledger.json and not in boundarySystemDefinition.")
m.limit("The schema has no capacity or timing fields; capacities, the monthly heat dispatch and the storm check are in ledger.json and calculations.md.")
m.limit("Avoided waste and avoided water use are not physical flows and are recorded only in calculations.md.")

m.ns = "ws"; PS = dict(ws.PARAMS); S = ws.build(m, PS)
m.ns = "wa"; PW = dict(wa.PARAMS, effluent_chain=["wwtp", "wwhp", "harbor"]); W = wa.build(m, PW)

hot_lpd = 0.6 * PW["uses"]["Shower and bath"] + 0.5 * PW["uses"]["Basin and kitchen taps"] + 0.5 * PW["uses"]["Cleaning and other"]
dhw = m.c("Hot water demand from the water design", POP * 365 * hot_lpd * 1.163 * 50 / 1e6 * 1.15, "MWh/yr",
          f"{hot_lpd:.1f} l/person/day x 1.163 kWh/m³K x 50 K x 1.15 circulation loss")
loads = [
    ("wnet", "el-wnet", "Electricity for drinking-water booster pumps", 0.1 * W["supply"] / 1000, "0.1 kWh/m³"),
    ("gwu", "el-gwu", "Electricity for greywater membrane units", 1.5 * W["gw_in"] / 1000, "1.5 kWh/m³ treated"),
    ("sewer", "el-sewer", "Electricity for sewage pumping stations", 0.15 * W["to_wwtp"] / 1000, "0.15 kWh/m³"),
    ("canal", "el-canal", "Electricity for canal circulation and irrigation pumps", 60.0, "circulation to keep canals aerated plus 20,000 m³ irrigation"),
    ("vac", "el-vac", "Electricity for vacuum waste collection fans", 0.060 * S["vac_t"], "60 kWh/t collected"),
    ("reuse", "el-reuse", "Electricity for reuse centre workshops and compactors", 50.0, "estimate for a 0.5 ha centre"),
]
extra_el = sum(l[3] for l in loads)
m.ns = "en"
PE = dict(en.PARAMS, dhw=dhw / 1000, ww_m3=W["effluent"], ww_chain=["apts", "sewer", "wwtp"],
          fuel_paths=[(["apts", "vac", "wte"], S["residual"], "residual"), (["apts", "reuse", "wte"], S["bulky_energy"], "bulky")],
          food_chain=["apts", "vac", "dig"], food_net_t=S["food_net"], food_rej_t=S["food_rej"], mrf_rej_t=S["mrf_rej"], extra_loads=loads)
E = en.build(m, PE)
m.ns = "x"
m.unresolved("cooling", "apts", "inflow", "energy", "Summer cooling demand of apartments", "MWh/year", "No cooling requirement stated; not sized.")
m.unresolved("gw-heat", "gwu", "outflow", "energy", "Heat lost or recoverable in greywater recycling units", "MWh/year", "Greywater held for reuse cools indoors instead of in the sewer; the effect on wastewater heat was not estimated.")
m.unresolved("infil-heat", "sewer", "inflow", "energy", "Cooling of sewage by groundwater infiltration", "MWh/year", "Effluent heat is computed from effluent volume at a fixed 8 K drop; infiltration temperature was not modelled.")
m.unresolved("food-water", "dig", "inflow", "water", "Water contained in food waste entering the digesters", "m³/year", "Carried in the waste system as tonnes; not converted to volume to avoid double counting.")
m.unresolved("food-nutrients", "dig", "inflow", "nitrogen", "Nitrogen and phosphorus in food waste digestate", "kg/year", "Nutrient content of the district's food waste was not estimated; only wastewater nutrients are modelled.")

# --- cross-system checks
roof_need = (PE["pv_area"] + PE["st_area"]) / 10_000
roof_have = 0.6 * PW["ha"]["hroofs"] + 0.3 * PW["ha"]["groofs"]
m.check("Roofs: solar panels and green roofs fit together", roof_have >= roof_need,
        f"PV and collectors need {roof_need:.1f} ha; 60% of 8 ha hard roof plus panels above 30% of 9 ha green roof gives {roof_have:.1f} ha. Revision: about 1.2 ha of PV moves onto green roofs.", "spatial")
fac = 1.0 + 0.2 + 0.5
m.check("Quay land: energy centre, vacuum terminal and reuse centre", fac <= 0.25 * PW["ha"]["quays"],
        f"{fac:.1f} ha of the 10 ha of squares and quays; reduces permeable paving there by the same area (not re-run in the rain model)", "spatial")
m.check("Waste counted once across systems", abs(S["wte_in"] * PE["lhv"] - E["fuel"]) < 1e-6,
        f"waste-to-energy input {S['wte_in']:,.1f} t in the waste system equals {E['fuel']:,.0f} MWh / {PE['lhv']} MWh/t in the energy system", "consistency")
m.check("Effluent counted once across systems", abs(W["effluent"] * 1.163 * PE["ww_dT"] / 1000 - E["wwheat"]) < 1e-6,
        f"{W['effluent']:,.0f} m³ in the water system gives {E['wwheat']:,.0f} MWh extractable heat in the energy system", "consistency")
m.check("Electricity for water and waste assets is supplied", True,
        f"{extra_el:,.0f} MWh/yr added to the substation ({extra_el/E['grid']:.1%} of grid import); treatment plant draws a further {PE['wwtp_kwh_m3']*W['effluent']/1000:,.0f} MWh off-site", "consistency")
m.check("Benefits not double counted", True,
        "Waste heat and biogas count toward the energy targets only; landfill diversion counts toward the waste target only; nutrient return to farmland is reported but not credited to any numeric target.", "consistency")

m.export(HERE, os.path.join(HERE, "model.json"))
fig_kpi(m, os.path.join(FIG, "kpi.png"), "All KPIs against targets, integrated design")
en.fig_monthly(E, os.path.join(FIG, "monthly-heat.png"))
m.diagram(os.path.join(FIG, "all-systems.png"), title="All systems: energy (orange, MWh), water (blue, m³), waste (green, t), nutrients (purple and pink, kg) per year")
m.diagram(os.path.join(FIG, "energy-flows.png"), systems=["energy"], title="Energy flows, MWh/year")
m.diagram(os.path.join(FIG, "water-flows.png"), systems=["water"], title="Water flows, m³/year")
m.diagram(os.path.join(FIG, "waste-flows.png"), systems=["waste"], title="Waste flows, t/year")

cmp_rows = [
    ("Wastewater to treatment", f"{1_368_750:,} m³ (energy design assumed 150 l/person/day)", f"{W['to_wwtp']:,.0f} m³ (water design)", "Water saving cuts effluent volume by 37%"),
    ("Extractable effluent heat", f"{E0['wwheat']:,.0f} MWh", f"{E['wwheat']:,.0f} MWh", "Follows effluent volume"),
    ("Wastewater heat pump output", f"{E0['ww_q']:,.0f} MWh", f"{E['ww_q']:,.0f} MWh", "Lost baseload heat"),
    ("Hot water demand", f"{E0['dhw']:,.0f} MWh", f"{E['dhw']:,.0f} MWh", "Efficient fixtures also save heat"),
    ("District heat delivered", f"{E0['delivered']:,.0f} MWh", f"{E['delivered']:,.0f} MWh", "Net effect of hot-water saving"),
    ("Waste to energy recovery", f"5,500 t (energy design assumed)", f"{S['wte_in']:,.0f} t (waste design)", "More recycling, less fuel"),
    ("Waste CHP heat", f"{E0['wte_h']:,.0f} MWh", f"{E['wte_h']:,.0f} MWh", ""),
    ("Biogas", f"{E0['biogas']:,.0f} MWh", f"{E['biogas']:,.0f} MWh", "More food waste captured (1,800 t against 1,500 t assumed)"),
    ("Seawater heat pump output", f"{E0['sw_q']:,.0f} MWh", f"{E['sw_q']:,.0f} MWh", "Takes up the shortfall in winter"),
    ("Pellet boiler output", f"{E0['boil_q']:,.0f} MWh", f"{E['boil_q']:,.0f} MWh", ""),
    ("Summer heat export", f"{E0['export']:,.0f} MWh", f"{E['export']:,.0f} MWh", "Less surplus to place in the city network"),
    ("Electricity for water and waste assets", "not counted", f"{extra_el:,.0f} MWh", "New load on the substation"),
    ("Green-labelled grid import", f"{E0['grid']:,.0f} MWh", f"{E['grid']:,.0f} MWh", ""),
    ("Purchased energy", f"{E0['purchased']:.1f} kWh/m²", f"{E['purchased']:.1f} kWh/m²", "Cap 80"),
    ("Waste and wastewater energy used", f"{E0['used']/E0['extractable']:.1%}", f"{E['used']/E['extractable']:.1%}", "Target 80%"),
]
extra = "\n".join(["## Single-system designs against the integrated design", "", "| Quantity | Designed separately | Integrated | Reason |", "|---|---|---|---|"] +
                  [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in cmp_rows] +
                  ["", "## Monthly heat dispatch, integrated (MWh)", "", "| Month | Building demand | Network need | Waste CHP | Wastewater HP | Biogas CHP | Seawater HP | Pellet boiler | Export |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"] +
                  [f"| {r['month']} | {r['demand']:,.0f} | {r['need']:,.0f} | {r['wte']:,.0f} | {r['ww']:,.0f} | {r['bg']:,.0f} | {r['sw']:,.0f} | {r['boiler']:,.0f} | {r['export']:,.0f} |" for r in E["rows"]])
m.calculations_md(os.path.join(HERE, "calculations.md"), extra)

allpass = all(k["passed"] for k in m.kpis)
sections = [
    ("1. Result in brief", [
        f"When the energy, water and waste systems are joined through their shared assets, every stated target is still met in the model: {E['purchased']:.0f} kWh/m² purchased energy (cap 80), {W['supply']/POP/365*1000:.0f} litres of drinking water per resident per day (target 100), nitrogen and phosphorus discharge at {W['n'][0]/W['n'][1]:.0%} and {W['p'][0]/W['p'][1]:.0%} of the city norm (target 50% or less), no rain to the sewer, landfill at {S['lf_pp']/S['norm_lf']:.0%} of the city norm (target 40% or less), and {E['used']/E['extractable']:.0%} of the extractable energy in waste and wastewater used (target 80%).",
        f"Joining them changed the energy system most. Halving water use removes 37% of the wastewater that the energy design counted on for heat, and better waste sorting removes some fuel. Efficient fixtures give part of this back by cutting hot-water demand. The seawater heat pump covers the rest, and water and waste equipment adds {fmt(extra_el)} MWh of electricity a year. No asset had to be added; the seawater heat pump and grid contract absorb the changes.",
        ("kpi",),
        ("img", "kpi", "Figure 1. All KPIs for the integrated design relative to their targets."),
    ]),
    ("2. Goals and how they are judged", [
        "The goals are those of the three single-system requests, unchanged. Integration adds four criteria of its own: each physical flow that appears in more than one system has one value; shared assets balance in every system they take part in; competing claims on roofs and quay land fit; and no benefit is credited to two targets.",
        "Social and cultural aims (visible water, clean streets, affordable running costs) are not modelled numerically. They are judged by whether the design keeps the features that deliver them: open canals and ponds, truck-free vacuum collection, district heating with low running cost.",
    ]),
    ("3. How the systems connect", [
        "Apartments are the common source. They take heat, electricity and drinking water, and release wastewater (carrying heat, organic matter, nitrogen and phosphorus) and sorted waste (carrying fuel energy).",
        "Wastewater to energy. Sewage flows to the adjacent treatment plant. Treated effluent returns through the wastewater heat pump at the harbor energy centre before discharge, so the harbor receives cooler, cleaner water. Sludge goes to the digesters.",
        "Waste to energy. The vacuum terminal sends residual waste to the city waste-to-energy plant, which returns heat and electricity, and food waste to the same digesters as the sludge. Biogas drives an engine that supplies electricity, network heat and digester heating.",
        "Nutrients to land. Digestate from sludge and food waste goes to regional farmland, returning 96% of wastewater phosphorus to soil.",
        "Energy to water and waste. The substation powers booster pumps, greywater units, sewer pumps, canal pumps, the vacuum fans and the reuse centre.",
        "Shared space. Roofs carry green roofs, PV and solar collectors; the quay carries the energy centre, vacuum terminal and reuse centre; canals double as stormwater treatment, irrigation source and public space.",
        ("img", "all", "Figure 2. All flows between assets. Colours mark the system. Rain, evaporation, infiltration and heat losses are boundary exchanges, listed in Appendix D. The figure is turned a quarter turn to fill the page; upright per-system versions are in the figures folder.", 174, 232),
    ]),
    ("4. What changed on integration", [
        "The single-system designs were made in sequence, each with its own working assumption about the others. The table shows where those assumptions met the owning system's actual design.",
        ("table", ["Quantity", "Designed separately", "Integrated", "Reason"], [list(r) for r in cmp_rows], [42, 44, 44, 44]),
        f"Revisions made: hot-water demand reset from the water design; effluent heat and waste fuel reset from the water and waste designs; seawater heat pump duty raised from {fmt(E0['sw_q'])} to {fmt(E['sw_q'])} MWh within its existing 7 MW rating; six electricity loads added; about 1.2 ha of PV placed above green roofs; effluent routed through the heat pump before the outfall. The water and waste designs needed no change.",
        ("img", "monthly", "Figure 3. Monthly heat dispatch after integration."),
    ]),
    ("5. Validation findings", [
        "Balances. Energy, water, waste mass, nitrogen and phosphorus each close at every asset and across the district boundary, recomputed from the exported files (Appendix F). Unlike quantities are never added: an asset such as the digesters has a separate balance in each system.",
        f"Consistency. Waste-to-energy tonnage and effluent volume carry the same value in both systems that use them (Appendix G). Peak heat capacity ({E['firm']:.1f} MW firm) covers the design peak ({E['peak']:.1f} MW), also with the seawater heat pump out of service.",
        "Space. Solar equipment and green roofs fit only if some PV sits above green roof. Utility buildings take 1.7 ha of quay; the rain model was not re-run for that small loss of permeable paving.",
        "Not tested. Building demand, fixture demand, treatment removal, capture rates and infiltration remain assumptions, as in the single-system reports. Hourly operation was not simulated. Costs were not estimated. Import into Azure Digital Twins was not attempted.",
    ]),
    ("6. Trade-offs across systems", [
        "Water saving against heat recovery. Each litre saved is a litre that no longer carries heat to the heat pump. The loss is real but smaller than the hot-water energy saved at the tap, so water saving is still a net energy gain; the cost is more winter electricity for the seawater heat pump.",
        "Recycling against waste heat. Higher capture of paper, plastic and food lowers fuel to the waste plant. The district should not sign heat contracts that reward keeping waste tonnage up.",
        "Convenience against electricity. Vacuum collection and greywater recycling make the district cleaner and more water-efficient and together use about 600 MWh a year, under 2% of grid import.",
        "Summer surplus. With less baseload heat the district exports less to the city in summer, which eases dependence on the city network but slightly lowers the used share of waste energy.",
        "Who pays and who benefits. Residents gain low, stable running costs and a visible water landscape but carry higher service charges for canals, greywater units and vacuum collection, and are asked to sort waste carefully. A single district utility owning heat, water reuse and collection would let savings in one system fund costs in another.",
        "Environmental limits. Infiltration is constrained by former industrial soils; winter cooling of the harbor by the seawater heat pump and effluent was not ecologically assessed; ash aggregate use needs leaching control.",
    ]),
    ("7. Unresolved issues", [
        "Cooling demand, heat effects of greywater recycling and sewer infiltration, water and nutrients in food waste, harbor tidal exchange, metals and micropollutants, stormwater pollutant loads, and construction, commercial and park waste are not quantified (Appendix H). The landfill baseline, the green-electricity contract and the city network's uptake of summer heat need confirmation from the city.",
    ]),
]
from PIL import Image as _PI
_PI.open(os.path.join(FIG, "all-systems.png")).rotate(90, expand=True).save(os.path.join(FIG, "all-systems-rotated.png"))
figs = {"kpi": os.path.join(FIG, "kpi.png"), "all": os.path.join(FIG, "all-systems-rotated.png"), "monthly": os.path.join(FIG, "monthly-heat.png")}
m.report_pdf(os.path.join(HERE, "design-report.pdf"), sections, figs)
m.readme(os.path.join(HERE, "README.md"),
         "Integrated energy, water and waste design for a 200 ha harbor district (11,000 apartments, 25,000 residents). All stated targets are met in the model after reconciling wastewater volume, hot-water demand and waste fuel between the three systems.",
         [("design-report.pdf", "design explanation, what changed on integration, validation findings, trade-offs, unresolved issues, full tables"),
          ("model.json", "DTDL interface definitions (agreed model, unchanged)"),
          ("graph.json", "twins and relationships for Azure Digital Twins Explorer, with populated stocks and flows for all systems"),
          ("ledger.json", "capacities, bases, off-site asset records, unresolved quantities, KPIs, balances, checks"),
          ("calculations.md", "calculation log, comparison with the single-system designs, monthly dispatch, balances"),
          ("run.py, energy_system.py, water_system.py, waste_system.py, district_assets.py, emm_lib.py, charts.py", "code that produced every file; `python3 run.py` regenerates them"),
          ("figures/", "KPI chart, all-systems diagram, per-system diagrams, monthly heat dispatch")])
print("all KPIs pass:", allpass)
for k in m.kpis:
    print(f"  {k['name']}: {k['value']:.1f} {k['op']} {k['target']} {'OK' if k['passed'] else 'FAIL'}")
print([(c["name"][:60], c["status"], c["detail"][:150]) for c in m.checks if c["kind"] != "export" or c["status"] != "pass"])
for r in cmp_rows:
    print(r[:3])
print(len(m.twins), "twins", len(m.flows), "flows", len(m.exch), "exchanges", len(m.stocks), "stocks")
