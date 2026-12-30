"""Waste system design for the North European harbor district. Run: python3 run.py (from this folder)."""
import os
from emm_lib import Model, fmt
from district_assets import ASSETS, SPACE, PERIOD
import waste_system as ws
from charts import fig_kpi

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures"); os.makedirs(FIG, exist_ok=True)

m = Model("nehd2-ws", "Harbor district waste system", SPACE, PERIOD,
          requested={"waste": ("t/year", "t", 1.0)}, assets=ASSETS, single_system="waste",
          roles={"apts": "Input", "bchp": "Output"})
m.t("site")
for a in [
    "The prompt gives no baseline for 'waste sent to landfill'. The baseline is set as a city norm of 480 kg household waste per resident per year, routed 30% to recycling, 5% to biological treatment, 45% to incineration and 20% directly to landfill, with all incineration ash (21% of burned mass) landfilled. That gives 141 kg per resident per year. A 60% cut means at most 57 kg.",
    "Landfill is counted at the final sink, so incinerator ash and treatment residues count, wherever the landfill is.",
    "Scope is household waste from the 25,000 residents in one operating year, including bulky, electronic and hazardous waste. Construction, commercial and park waste are not quantified.",
    "Prevention measures (reuse centre, repair, packaging-free retail, food-waste guidance) cut generation by 10% to 432 kg per resident.",
    "Capture rates by fraction are design values that depend on resident behaviour.",
    "Stocks at the vacuum terminal, reuse store and waste bunker end the year at their opening level; the landfill stock counts only the district's deposits in the year.",
]:
    m.assume(a)
m.limit("boundaryExchange cannot attach to off-site assets; flue-gas mass from the waste-to-energy plant is kept in ledger.json under offsiteAssetRecords.")
m.limit("Avoided waste (prevention) is not a physical flow and has no place in the graph; it is recorded in calculations.md and in the assumptions.")
m.limit("The schema has no capacity field; container, store and plant capacities are in ledger.json.")

P = dict(ws.PARAMS)
R = ws.build(m, P)
m.export(HERE, os.path.join(HERE, "model.json"))
fig_kpi(m, os.path.join(FIG, "kpi.png"), "Waste KPIs against targets")
ws.fig_waste(P, R, os.path.join(FIG, "waste-destinations.png"))
m.diagram(os.path.join(FIG, "waste-flows.png"), title="Waste flows between assets, t/year")
m.calculations_md(os.path.join(HERE, "calculations.md"))

sections = [
    ("1. Result in brief", [
        f"The design cuts landfilled waste to {R['lf_pp']:.0f} kg per resident per year, {R['lf_pp']/R['norm_lf']:.0%} of the assumed city norm of {R['norm_lf']:.0f} kg, against a goal of 40% or less (a 60% cut by weight). The district sends {fmt(R['landfill'])} tonnes a year to landfill, almost all of it incinerator ash and treatment residue.",
        f"The result depends on the baseline, which the prompt does not give. Against a much stricter baseline ({R['low']:.0f} kg per resident) the goal is still met. It also depends on sorted bottom ash being accepted as construction aggregate; without that outlet the landfill figure roughly triples but stays under the limit.",
        f"{R['recovered']/R['gen']:.0%} of generated waste is reused, recycled or digested. That passes the self-set 50% floor narrowly and is low for a district opening in the 2030s; raising it is the main open design task.",
        ("kpi",),
        ("img", "kpi", "Figure 1. Modelled KPI values relative to their targets."),
    ]),
    ("2. Goals, interpretation and success criteria", [
        "Reduce landfill by 60% by weight. Success: kilograms landfilled per resident per year, including ash and residues from treatment, are at most 40% of the city norm. Because the norm is an assumption, the result is also tested against a stricter baseline.",
        "A second, self-set criterion guards against meeting the goal only by burning more: at least half of generated waste must be reused, recycled or digested.",
    ]),
    ("3. Design", [
        f"Prevention and reuse. A district reuse and recycling centre takes all bulky items; a fifth is repaired or resold to residents. Together with other prevention measures, generation falls from 480 to 432 kg per resident ({fmt(R['gen'])} tonnes a year).",
        f"Collection. A stationary vacuum network with three inlets per building entrance (residual, food, paper) moves {fmt(R['vac_t'])} tonnes a year underground to a terminal at the district edge, removing collection trucks from residential streets. Block recycling rooms take plastic, glass, metal and textiles. Electronics and hazardous waste go to the centre.",
        f"Treatment. Food waste ({fmt(R['food'])} t) is digested to biogas and farm digestate. Paper and sorted recyclables go through a regional material recovery facility to recycling industries. Residual waste, combustible bulky waste and sorting rejects ({fmt(R['wte_in'])} t) go to the city waste-to-energy plant. Metals are recovered from its bottom ash and the sorted ash is used as aggregate; only ash fines and fly ash are landfilled.",
        ("img", "dest", "Figure 2. Final destination of household waste per resident, city norm against the design."),
        ("img", "flows", "Figure 3. Waste flows between assets (t/year). Dashed boxes are off-site."),
    ]),
    ("4. Validation findings", [
        "Mass balance. Tonnes in equal tonnes out plus stock change at every asset and across the district boundary, recomputed from the exported files (Appendix F). The landfill stock rises by exactly the sum of the four flows into it.",
        "Capacity and space. The vacuum system's 35 t/day capacity covers a peak day of about 31 t. Waste facilities take 0.7 ha.",
        "Sensitivity. See Appendix G for the stricter-baseline test and the loss of the bottom-ash outlet.",
        "Not tested. Capture rates are behavioural and unmeasured. Acceptance of ash aggregate depends on regulation and local demand.",
    ]),
    ("5. Social, economic and environmental constraints and trade-offs", [
        "Vacuum collection gives clean, quiet, truck-free streets and makes sorting easy for people with limited mobility, but it is costly to build, uses electricity and takes only three fractions. Glass, metal, plastic and textiles still need rooms that residents must walk to.",
        "Energy recovery against recycling. Burning residual waste keeps it out of landfill and supplies district heat, yet each tonne moved up to recycling lowers that heat. The landfill goal can be met by incineration alone, which is why the recycling floor was added.",
        "Residents carry the system. Sorting quality depends on clear inlets, feedback on contamination and fair charging; a weight-based fee on residual waste is assumed. Without sustained engagement, capture rates and therefore the recycling share will fall, although the landfill goal would still hold.",
        "Ash use moves a small contaminant risk from a landfill to construction sites; it needs leaching tests and tracked use.",
    ]),
    ("6. Unresolved issues", [
        "Construction, commercial and park waste are not quantified (Appendix H). The recycling share is below current European municipal targets for the 2030s. Import into Azure Digital Twins was not attempted; only local file checks were run.",
    ]),
]
figs = {"kpi": os.path.join(FIG, "kpi.png"), "flows": os.path.join(FIG, "waste-flows.png"), "dest": os.path.join(FIG, "waste-destinations.png")}
m.report_pdf(os.path.join(HERE, "design-report.pdf"), sections, figs)
m.readme(os.path.join(HERE, "README.md"),
         f"Waste system for a 200 ha harbor district (25,000 residents): {R['lf_pp']:.0f} kg/person/yr landfilled, {R['lf_pp']/R['norm_lf']:.0%} of an assumed city norm of {R['norm_lf']:.0f} kg (goal: 40% or less).",
         [("design-report.pdf", "design explanation, assumptions, validation findings, unresolved issues, full tables"),
          ("model.json", "DTDL interface definitions (agreed model, unchanged)"),
          ("graph.json", "twins and relationships for Azure Digital Twins Explorer, with populated stocks and flows"),
          ("ledger.json", "capacities, bases, off-site asset records, unresolved quantities, KPIs, balances, checks"),
          ("calculations.md", "calculation log and balances"),
          ("run.py, waste_system.py, district_assets.py, emm_lib.py, charts.py", "code that produced every file; `python3 run.py` regenerates them"),
          ("figures/", "KPI chart, destinations chart, flow diagram")])
for k in m.kpis:
    print(f"  {k['name']}: {k['value']:.1f} {k['op']} {k['target']} {'OK' if k['passed'] else 'FAIL'}")
print([(c["name"][:50], c["status"], c["detail"][:140]) for c in m.checks if c["kind"] != "export"])
print({k: (round(v, 1) if isinstance(v, float) else v) for k, v in R.items()})
