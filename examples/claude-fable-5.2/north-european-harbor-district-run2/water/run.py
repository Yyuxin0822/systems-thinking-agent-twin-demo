"""Water system design for the North European harbor district. Run: python3 run.py (from this folder)."""
import os
from emm_lib import Model, fmt
from district_assets import ASSETS, SPACE, PERIOD
import water_system as wa
from charts import fig_kpi

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures"); os.makedirs(FIG, exist_ok=True)

m = Model("nehd2-wa", "Harbor district water system", SPACE, PERIOD,
          requested={"water": ("m³/year", "m³", 1.0)},
          support={"nitrogen": ("kg/year", "kg", 1.0), "phosphorus": ("kg/year", "kg", 1.0)},
          assets=ASSETS, single_system="water")
m.t("site")
for a in [
    "Drinking-water use is measured as water bought from the city waterworks per resident, including district network leakage, so the target cannot be met by shifting losses outside the meter.",
    "'Pollutants in wastewater reduced by 50%' is read as the load discharged to the receiving water per resident, compared with the city norm, for nitrogen and phosphorus. The city norm is assumed to be 70% nitrogen and 90% phosphorus removal on 4.4 kg N and 0.60 kg P per person per year. Metals and micropollutants are handled by source-control rules and judged qualitatively.",
    "'Returns rainwater to the natural water cycle' is read as: no rain enters the sewer or treatment plant; all of it evaporates, infiltrates or reaches the harbor after treatment. A self-set target adds that at least half stays on site through evapotranspiration and infiltration.",
    "Annual rainfall is 650 mm and open-water evaporation 500 mm, typical of a North European harbor city; no site record was given.",
    "Land use on the 150 ha of land: roofs 17 ha (9 green, 8 hard), streets and paving 38 ha, parks and courtyards 80 ha, permeable squares and quays 10 ha, canals and wetland ponds 5 ha.",
    "The district's wastewater is treated in a dedicated line at the adjacent city plant, so its removal performance can be set and measured separately from the rest of the city.",
    "Stocks (canal water, green-roof substrate water, greywater buffers) end the year at their opening level.",
]:
    m.assume(a)
m.limit("boundaryExchange cannot attach to off-site assets; nitrogen gas released at the treatment plant is kept in ledger.json under offsiteAssetRecords.")
m.limit("Nitrogen and phosphorus are carried as separate supporting systems in kg/year, with their own flowsTo links; they are listed under systemUnits in ledger.json, not in boundarySystemDefinition.")
m.limit("The schema has no field for storage capacity or storm-event timing; these are in ledger.json and calculations.md.")

P = dict(wa.PARAMS)
R = wa.build(m, P)
m.export(HERE, os.path.join(HERE, "model.json"))
fig_kpi(m, os.path.join(FIG, "kpi.png"), "Water KPIs against targets")
wa.fig_water(P, R, os.path.join(FIG, "water-balance.png"))
m.diagram(os.path.join(FIG, "water-flows.png"), systems=["water"], title="Water flows between assets, m³/year")
m.diagram(os.path.join(FIG, "nutrient-flows.png"), systems=["nitrogen", "phosphorus"], title="Nitrogen (purple) and phosphorus (pink) in wastewater, kg/year")
m.calculations_md(os.path.join(HERE, "calculations.md"))

sections = [
    ("1. Result in brief", [
        f"The design meets the three water goals in the model. The district buys {R['supply']/25000/365*1000:.0f} litres of drinking water per resident per day, against the target of 100 and a city norm of 200. Nitrogen and phosphorus discharged with treated wastewater are {R['n'][0]/R['n'][1]:.0%} and {R['p'][0]/R['p'][1]:.0%} of the city norm per resident (target 50% or less). No rain enters the sewer: {(R['et']+R['inf'])/R['land']:.0%} of the rain on land evaporates or infiltrates on site and the rest reaches the harbor through planted filters and canals.",
        "The drinking-water margin is thin, about 2%. It rests on efficient fixtures performing as assumed and on greywater recycling in half of the apartments.",
        ("kpi",),
        ("img", "kpi", "Figure 1. Modelled KPI values relative to their targets."),
    ]),
    ("2. Goals, interpretation and success criteria", [
        "Halve drinking water use. Success: water bought from the waterworks, divided by 25,000 residents and 365 days, is at most 100 litres, with network leakage included.",
        "Halve pollutants in wastewater. The prompt does not name the pollutants or where to measure. Household nitrogen cannot be halved at source without changing toilets, so the test is placed at the outfall: kilograms of nitrogen and phosphorus discharged per resident, against the city norm. Metals and micropollutants have no baseline and are covered by material and product rules, assessed qualitatively.",
        "Return rainwater to the natural cycle. Success: zero rain to the sewer; all street runoff filtered before open water; at least half of the rain on land retained by evapotranspiration and infiltration; a 50 mm, 24-hour storm held on site.",
    ]),
    ("3. Design", [
        f"Drinking water. Efficient fixtures and individual metering bring household demand to {R['total']:.0f} litres per person per day. In half of the apartments, block-scale membrane units treat shower and basin water for toilet flushing, replacing 9 litres per person per day on district average. A new network with 3% leakage delivers the remaining {R['tap_lpd']:.0f} litres.",
        f"Wastewater. A separate sanitary sewer carries {fmt(R['to_wwtp'])} m³ per year to a dedicated membrane-bioreactor line at the adjacent city plant, with sidestream nitrogen removal and chemical phosphorus polishing (86% nitrogen, 96% phosphorus removal). Phosphate-free products lower the incoming phosphorus load. Sludge goes to digestion and the digestate, carrying {fmt(13200)} kg of phosphorus, returns to farmland.",
        f"Rainwater. Green roofs on 9 ha hold and evaporate half of their rain. Roof water runs to courtyard rain gardens; street water runs to bioswales and filter basins; parks and permeable quays soak up most of what falls on them. Overflow collects in 5 ha of canals and wetland ponds, which irrigate the parks and discharge {fmt(R['to_harbor'])} m³ per year of filtered water to the harbor basin.",
        ("img", "balance", "Figure 2. Left: household water per resident. Right: where the rain falling on land goes."),
        ("img", "flows", "Figure 3. Water flows between assets (m³/year). Rain, evaporation and infiltration are boundary exchanges and are listed in Appendix D rather than drawn."),
        ("img", "nutrients", "Figure 4. Nitrogen and phosphorus carried by wastewater (kg/year)."),
    ]),
    ("4. Validation findings", [
        "Physical balance. Water, nitrogen and phosphorus each close at every asset and across the district boundary, recomputed from the exported files (Appendix F). Water volumes are never balanced against nutrient masses.",
        f"Storm capacity. A 50 mm, 24-hour storm produces {fmt(R['storm'])} m³ of runoff against {fmt(R['store'])} m³ of detention in canals, rain gardens and swales. The margin is about 5%; larger storms spill by weir to the harbor, which is acceptable for flood safety but bypasses treatment.",
        "Space. Rain gardens, swales and canals take 8.7 ha, under 6% of the land.",
        "Not tested. Fixture demand, treatment removal rates and infiltration rates are taken from typical published ranges, not from simulation or site data. Soil contamination on a former industrial harbor may rule out infiltration in places.",
    ]),
    ("5. Social, economic and environmental constraints and trade-offs", [
        "Greywater recycling against simplicity. Recycling adds dual plumbing, treatment units to maintain and a small hygiene risk, and it is the reason the target is met with any margin. It is limited to half of the apartments so that operation can be proven before wider roll-out. Rainwater is deliberately not used for toilets, because that would send clean rain to the sewer, against the third goal.",
        "Infiltration against contaminated ground. Infiltrating through polluted fill could mobilise contaminants into groundwater and the harbor. Infiltration is therefore assumed only on remediated or capped soils, with lined, underdrained cells elsewhere; this could shift part of the infiltrated volume to treated discharge without breaking the rainwater goal.",
        "Less water, less wastewater. Lower flows mean more concentrated sewage, slower sewer velocities and less heat for wastewater heat recovery. Sewer gradients and flushing must be designed for the lower flow.",
        "Open water as amenity. Canals and ponds give residents visible, usable water and cooler summer microclimate, at the cost of 5 ha of land, safety design at edges, and upkeep paid from service charges.",
        "A dedicated treatment line costs more than sending sewage to the shared city process, but it lets the district be held to its own discharge figure.",
    ]),
    ("6. Unresolved issues", [
        "Tidal exchange and volume of the harbor basin, metal and micropollutant loads, and pollutant loads in treated stormwater are not quantified (Appendix H). Import into Azure Digital Twins was not attempted; only local file checks were run.",
    ]),
]
figs = {"kpi": os.path.join(FIG, "kpi.png"), "flows": os.path.join(FIG, "water-flows.png"),
        "balance": os.path.join(FIG, "water-balance.png"), "nutrients": os.path.join(FIG, "nutrient-flows.png")}
m.report_pdf(os.path.join(HERE, "design-report.pdf"), sections, figs)
m.readme(os.path.join(HERE, "README.md"),
         f"Water system for a 200 ha harbor district (25,000 residents): {R['supply']/25000/365*1000:.0f} l/person/day drinking water (target 100), nitrogen and phosphorus discharge at {R['n'][0]/R['n'][1]:.0%} and {R['p'][0]/R['p'][1]:.0%} of the city norm, and no rain to the sewer.",
         [("design-report.pdf", "design explanation, assumptions, validation findings, unresolved issues, full tables"),
          ("model.json", "DTDL interface definitions (agreed model, unchanged)"),
          ("graph.json", "twins and relationships for Azure Digital Twins Explorer, with populated stocks and flows"),
          ("ledger.json", "capacities, bases, off-site asset records, unresolved quantities, KPIs, balances, checks"),
          ("calculations.md", "calculation log and balances"),
          ("run.py, water_system.py, district_assets.py, emm_lib.py, charts.py", "code that produced every file; `python3 run.py` regenerates them"),
          ("figures/", "KPI chart, water balance, flow diagrams")])
for k in m.kpis:
    print(f"  {k['name']}: {k['value']:.1f} {k['op']} {k['target']} {'OK' if k['passed'] else 'FAIL'}")
print([(c["name"][:50], c["status"], c["detail"][:80]) for c in m.checks if c["status"] != "pass"])
print({k: (round(v) if isinstance(v, float) else v) for k, v in R.items()})
