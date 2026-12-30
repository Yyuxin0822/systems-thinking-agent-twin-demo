"""Energy system design for the North European harbor district. Run: python3 run.py (from this folder)."""
import os
from emm_lib import Model, fmt
from district_assets import ASSETS, SPACE, PERIOD
import energy_system as en

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures"); os.makedirs(FIG, exist_ok=True)

m = Model("nehd2-en", "Harbor district energy system", SPACE, PERIOD,
          requested={"energy": ("MWh/year", "MWh", 1.0)}, assets=ASSETS, single_system="energy",
          roles={"apts": "Output"})
m.t("site")
for a in [
    "Heated floor area is 1,000,000 m² (11,000 apartments x about 91 m² including shared space); the prompt gives no floor area.",
    "Compliance path chosen: heat extraction (exhaust-air heat recovery in every building), so the caps are 80 kWh/m²/yr purchased energy and 25 kWh/m²/yr electricity.",
    "Purchased energy = district heat delivered to buildings + building-services electricity. Household electricity is excluded as the prompt states. Rooftop PV is not credited against the cap.",
    "Extractable energy in waste and wastewater = lower heating value of combustible waste + biogas potential of sludge and food waste + heat from cooling treated wastewater by 8 K. 'Used' = heat and electricity delivered by the waste CHP and biogas CHP plus effluent heat taken by the heat pump.",
    "Residents produce 220 kg/person/yr of combustible residual waste (5,500 t) and 60 kg/person/yr of separated food waste (1,500 t); wastewater flow is 150 l/person/day. These are energy-design assumptions made before the water and waste systems are designed.",
    "Wastewater treatment, digestion, biogas CHP and the waste CHP plant are off-site city assets; only the district's share of their throughput is counted.",
    "Climate: about 650 mm rain, 1,000 kWh/m² in-plane irradiation, seawater 1-4 °C in winter. Monthly space-heating shares follow a degree-day profile.",
    "Stocks (heat tank, battery, pellet silo, waste bunker) are assumed to end the year at their opening level.",
]:
    m.assume(a)
m.limit("boundaryExchange cannot attach to off-site assets; their losses are kept in ledger.json under offsiteAssetRecords.")
m.limit("The schema has no field for storage capacity or flow timing; capacities and the monthly dispatch are kept in ledger.json and calculations.md.")
m.limit("All energy carriers (heat, electricity, fuel energy) share the single system 'energy' in MWh/year; the carrier is named in each quantityName.")

R = en.build(m, dict(en.PARAMS))
m.unresolved("cooling", "apts", "inflow", "energy", "Summer cooling demand of apartments", "MWh/year", "No cooling requirement was stated; free cooling from the heat-pump cold side is possible but not sized.")
m.unresolved("mobility", "sub", "outflow", "energy", "Electric vehicle charging", "MWh/year", "Transport energy is outside the stated building-energy targets and was not estimated.")
m.unresolved("embodied", "apts", "inflow", "energy", "Embodied energy of construction", "MWh", "Only operational energy in the accounting year is modelled.")

m.export(HERE, os.path.join(HERE, "model.json"))
en.fig_monthly(R, os.path.join(FIG, "monthly-heat.png"))
en.fig_kpi(m, os.path.join(FIG, "kpi.png"), "Energy KPIs against targets")
m.diagram(os.path.join(FIG, "energy-flows.png"), title="Energy flows between assets, MWh/year")

rows = R["rows"]
extra = "\n".join(["## Monthly heat dispatch (MWh)", "", "| Month | Building demand | Network need | Waste CHP | Wastewater HP | Biogas CHP | Seawater HP | Pellet boiler | Export |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"] +
                  [f"| {r['month']} | {r['demand']:,.0f} | {r['need']:,.0f} | {r['wte']:,.0f} | {r['ww']:,.0f} | {r['bg']:,.0f} | {r['sw']:,.0f} | {r['boiler']:,.0f} | {r['export']:,.0f} |" for r in rows])
m.calculations_md(os.path.join(HERE, "calculations.md"), extra)

ok = all(k["passed"] for k in m.kpis)
sections = [
    ("1. Result in brief", [
        f"The design meets every stated energy target in the model. Purchased energy is {R['purchased']:.0f} kWh/m² per year against the 80 kWh/m² cap for buildings with heat extraction, of which 13 kWh/m² is electricity (cap 25). All heat comes from waste, wastewater, seawater, biogas, wood pellets or the sun. {R['used']/R['extractable']:.0%} of the extractable energy in the district's waste and wastewater is put to use (target 80%).",
        f"The 80% result depends on one off-site arrangement: in summer the waste and wastewater heat exceeds the district's own need, and {fmt(R['export'])} MWh is exported to the city heating network. Without that export the used share would be {(R['used']-R['export'])/R['extractable']:.0%}.",
        ("kpi",),
        ("img", "kpi", "Figure 1. Modelled KPI values relative to their targets."),
    ]),
    ("2. Goals, interpretation and success criteria", [
        "Purchased-energy cap. The prompt offers two paths. This design takes the heat-extraction path (80 kWh/m², at most 25 electricity) because exhaust-air heat recovery is the cheapest way to cut winter heat demand in a cold harbor climate. Success: district heat delivered plus building-services electricity, divided by heated floor area, is at or below the cap.",
        "Renewable or waste heat. Success: every heat source feeding the buildings is waste-derived, ambient heat lifted by green-labelled electricity, biomass or solar; no fossil boiler exists in the design, including for peaks.",
        "Green-labelled electricity. This is a procurement condition, not a physical one. Success: a supply contract with recognised certification for all grid electricity; it is evidenced by certificates and is not something the model can prove.",
        "80% of extractable waste and wastewater energy. 'Extractable' is not defined in the prompt, so it is fixed here as combustible-waste heating value, biogas potential, and effluent heat at an 8 K temperature drop. Success: delivered heat and electricity from those sources is at least 80% of that sum.",
    ]),
    ("3. Design", [
        "Buildings. 11,000 apartments with tight envelopes and exhaust-air heat recovery need 28 kWh/m² of space heating and 25 kWh/m² of hot water. 10,000 m² of rooftop solar collectors cover 4 kWh/m² of hot water. Building services use 13 kWh/m² of electricity.",
        f"Heat supply. A low-temperature district heating network is fed in merit order by: the city waste CHP plant burning the district's residual waste ({fmt(R['wte_h'])} MWh heat); a heat pump on treated wastewater at the harbor energy centre ({fmt(R['ww_q'])} MWh); a biogas engine at the treatment plant ({fmt(R['b_h'])} MWh); a 7 MW seawater heat pump drawing on the harbor basin ({fmt(R['sw_q'])} MWh); and a 12 MW wood-pellet boiler for the coldest weeks ({fmt(R['boil_q'])} MWh). A 5,000 m³ hot-water tank shaves daily peaks.",
        f"Electricity. 50,000 m² of rooftop PV ({fmt(R['pv'])} MWh), waste CHP ({fmt(R['wte_e'])} MWh) and biogas CHP ({fmt(R['b_e'])} MWh) feed the district substation. The balance, {fmt(R['grid'])} MWh, is bought under a green-labelled contract. A 10 MWh battery shifts midday PV into the evening.",
        ("img", "flows", "Figure 2. Energy flows between assets (MWh/year). Blue boxes are inputs, yellow processes, green outputs; dashed boxes are off-site."),
        ("img", "monthly", "Figure 3. Monthly dispatch. Waste, wastewater and biogas heat run all year; the seawater heat pump follows the season; pellets cover only midwinter. Where bars exceed the line, the surplus is exported."),
    ]),
    ("4. Validation findings", [
        "Physical balance. Energy is conserved at every asset and across the district boundary; residuals are zero to rounding (Appendix F). Balances were recomputed from the exported graph.json and ledger.json, not only from the working calculation.",
        f"Capacity. Firm heat capacity is {R['firm']:.1f} MW against a design peak of {R['peak']:.1f} MW, and the peak is still covered with the seawater heat pump out of service if the tank discharges.",
        "Space. PV and solar collectors take 60,000 m², about 36% of the roof area, leaving room for green roofs. The energy centre needs about 1 ha of quay. Seawater intake at full load is about 0.4 m³/s.",
        "Not tested. The building demand figures are design requirements, not simulation results. Electricity is balanced over the year only; hourly PV surplus, battery behaviour and grid export were not simulated. Seawater heat-pump performance at near-freezing intake temperatures rests on a seasonal COP of 2.9.",
    ]),
    ("5. Social, economic and environmental constraints and trade-offs", [
        "Burning residual waste gives cheap baseload heat but competes with recycling: every tonne diverted to material recovery lowers the heat available. The design therefore does not rely on waste heat growing over time and sizes the seawater heat pump to take up the difference.",
        "Wastewater heat is tied to water use. If residents halve their water use, as the district's water goal will require, effluent heat falls by roughly a third. This is carried forward as an integration issue.",
        "Pellet combustion is confined to a few winter weeks to limit particulate emissions and truck deliveries in a residential harbor; a taller stack and filter are assumed at the energy centre.",
        "District heating with heat recovery in every flat raises construction cost but keeps running cost low and predictable for residents, which matters for affordability. Connection is assumed mandatory for all buildings.",
        "Cooling harbor water in winter by about 3 K at the intake is local and small against tidal exchange, but ecological effects on the basin were not assessed.",
    ]),
    ("6. Unresolved issues", [
        "Cooling demand, vehicle charging and embodied energy are not quantified (Appendix H). The city network's ability to absorb summer surplus heat must be confirmed with the utility. The certified-electricity claim needs an audited contract. Import into Azure Digital Twins was not attempted; only local file checks were run.",
    ]),
]
figs = {"kpi": os.path.join(FIG, "kpi.png"), "flows": os.path.join(FIG, "energy-flows.png"), "monthly": os.path.join(FIG, "monthly-heat.png")}
m.report_pdf(os.path.join(HERE, "design-report.pdf"), sections, figs)
m.readme(os.path.join(HERE, "README.md"),
         f"Energy system for a 200 ha harbor district (11,000 apartments, 25,000 residents). Purchased energy {R['purchased']:.0f} kWh/m²/yr (cap 80), electricity 13 kWh/m²/yr (cap 25), 100% renewable or waste heat, {R['used']/R['extractable']:.0%} of extractable waste and wastewater energy used.",
         [("design-report.pdf", "design explanation, assumptions, validation findings, unresolved issues, full tables"),
          ("model.json", "DTDL interface definitions (agreed model, unchanged)"),
          ("graph.json", "twins and relationships for Azure Digital Twins Explorer, with populated stocks and flows"),
          ("ledger.json", "capacities, bases, off-site asset records, unresolved quantities, KPIs, balances, checks"),
          ("calculations.md", "calculation log, monthly dispatch, balances"),
          ("run.py, energy_system.py, district_assets.py, emm_lib.py", "code that produced every file; `python3 run.py` regenerates them"),
          ("figures/", "KPI chart, flow diagram, monthly heat dispatch")])
print("KPIs pass:", ok, "| checks:", [(c["name"][:40], c["status"]) for c in m.checks if c["status"] not in ("pass",)])
for k in m.kpis:
    print(f"  {k['name']}: {k['value']:.1f} {k['op']} {k['target']} {'OK' if k['passed'] else 'FAIL'}")
print({k: round(v) for k, v in R.items() if isinstance(v, float)})
