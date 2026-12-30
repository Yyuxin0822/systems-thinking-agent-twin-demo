"""Waste system of the North European harbor district: run to regenerate every deliverable.

    python3 calc.py

Writes graph.json, ledger.json, calculations.md, figures/*.png, design-report.pdf and README.md
next to this file. model.json is the unchanged interface bundle of the skill.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import waste_model as sm
from emm_lib import (Design, balance_checks, build_pdf, chk_rows, fmt, ledger_agreement, range_check,
                     validate_export, write_calculations)

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".tmp")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
PREFIX = "nehd-ws"

p = sm.params()
r = sm.compute(p)
k = r["kpi"]
s_ash = sm.compute(p, ash_to_landfill_all=True)
s_cap = sm.compute(p, capture_scale=0.75)
s_both = sm.compute(p, capture_scale=0.75, ash_to_landfill_all=True)
T = r["total"]
limit = r["base_landfill"] * (1 - p["landfill_cut_target"])

d = Design(PREFIX, "North European harbor district: waste system",
           "Former industrial harbor, North European harbor city: 200 ha district (150 ha land, 50 ha water)",
           "2035-01-01/2035-12-31", "2035-01-01T00:00:00Z", "2035-12-31T24:00:00Z",
           requested={"waste": ("t/year", "t", 1.0)}, other_units={"energy": ("MWh/year", "MWh", 1.0)})
sm.build(d, p, r, standalone=True)

bal, bb = balance_checks(d, "waste mass in tonnes as collected")
d.check("KPI-1", "performance target", "Reduction in waste sent to landfill against city norm, by weight",
        100 * k["landfill_cut"], ">=", 100 * p["landfill_cut_target"], "%",
        "%s t/yr against %s t/yr at city norm; ash and treatment residues are counted as landfill"
        % (fmt(r["landfill"]), fmt(r["base_landfill"])))
d.check("KPI-1a", "performance target", "Waste and residues landfilled", r["landfill"], "<=", limit, "t/yr",
        "limit = 40 % of the city-norm tonnage")
d.check("KPI-2", "performance target", "Untreated waste landfilled directly, share of generation (own target)",
        100 * r["rc_landfill"] / T, "<=", 1.0, "%", "only inert items that can be neither recycled nor burned")
d.check("SENS-1", "performance target", "Landfill reduction if no bottom ash can be used as aggregate",
        100 * s_ash["kpi"]["landfill_cut"], ">=", 60.0, "%", "%s t/yr landfilled" % fmt(s_ash["landfill"]))
d.check("SENS-2", "performance target", "Landfill reduction if residents sort 25 % less than assumed",
        100 * s_cap["kpi"]["landfill_cut"], ">=", 60.0, "%", "%s t/yr landfilled; %s t/yr burned"
        % (fmt(s_cap["landfill"]), fmt(s_cap["chp_in"])))
d.check("SENS-3", "performance target", "Landfill reduction with both setbacks together",
        100 * s_both["kpi"]["landfill_cut"], ">=", 60.0, "%", "%s t/yr landfilled" % fmt(s_both["landfill"]))
range_check(d, "EVD-1", "Waste generation per resident against North European municipal waste", T / p["residents"] * 1000, 400, 560, "kg/person/yr")
range_check(d, "EVD-2", "Bottom ash share of waste burned", p["bottom_ash"], 0.15, 0.25, "-")
range_check(d, "EVD-3", "Fly ash and flue-gas residue share of waste burned", p["fly_ash"], 0.02, 0.05, "-")
range_check(d, "EVD-4", "Food-waste capture against separate collection schemes in apartment blocks", p["capture"]["food"], 0.4, 0.8, "-")
range_check(d, "EVD-5", "Electricity use of vacuum collection", p["vac_kwh_t"], 50, 150, "kWh/t")
area = (150 * 15 + 2 * 800 + 3000) / 10000
d.check("SPA-1", "spatial constraint", "Land and floor area for waste handling inside the district", area, "<=", 1.0,
        "ha", "150 recycling rooms x 15 m2, two terminals x 800 m2 at the district edge, one 3,000 m2 centre")
d.note_check("SPA-2", "spatial constraint", "Vacuum transport distance", "screened",
             "Two terminals keep pipe runs below about 1.8 km, the usual limit for vacuum transport. No pipe "
             "network was laid out.")
d.note_check("SEE-1", "socio-economic-environmental", "Cost", "not tested",
             "No cost model. Vacuum collection has high capital cost and low running cost; it removes most heavy "
             "collection traffic from residential streets.")
d.note_check("SEE-2", "socio-economic-environmental", "Residents", "flagged",
             "The design depends on sorting at source. Capture rates are assumptions; SENS-2 shows the landfill "
             "target survives 25 % weaker sorting, but recycling falls and more waste is burned.")
d.note_check("SEE-3", "socio-economic-environmental", "Environmental side effects", "flagged",
             "Using bottom ash as aggregate needs leaching permits. Burning plastics emits fossil carbon. "
             "Digestate goes to farmland only if certified.")

d.unresolved("construction", "bld", "outflow", "waste", "construction waste and excavated contaminated soil from "
             "building the district", "t", "Occurs before the accounting year; likely far larger than one year of "
             "household waste and partly landfilled.", "scope of KPI-1 (operating year only)")
d.unresolved("sludge", "dig", "inflow", "waste", "sewage sludge fed to the co-digestion plant", "t/year",
             "Belongs to the water system and is not counted as district waste here.", "digester mass balance covers "
             "food waste only")
d.unresolved("reagents", "chp_w", "inflow", "waste", "flue-gas cleaning reagents ending in fly-ash residue",
             "t/year", "Not estimated; would raise the landfilled residue slightly.", "KPI-1 (small)")
d.unresolved("litter", "bld", "outflow", "waste", "litter and waste leaving outside the collection system",
             "t/year", "No basis for an estimate.", "completeness of the generation figure")

for a in [
    "Accounting period: the first full operating year after build-out, 1 January to 31 December 2035.",
    "Scope: household waste and similar waste from shops, schools and parks. Construction waste, excavated soil and "
    "sewage sludge are outside the scope.",
    "Generation is 12,000 t/yr (480 kg per resident) in both the city norm and the design; no credit is taken for "
    "waste prevention.",
    "City norm (reference): 20 % recycled, 50 % incinerated with all ash landfilled (26 % of input), 30 % landfilled "
    "directly. Landfill at city norm is therefore 43 % of generation.",
    "'Sent to landfill' includes everything that ends in a landfill: inert waste, fly ash, unusable bottom ash and "
    "hazardous residues. Counting only direct landfill would overstate the result.",
    "Capture rates, sorting rejects, ash shares and the usable share of bottom ash are assumptions.",
    "Mass is tracked as collected (wet). Mass leaving as flue gas, biogas and composting loss is recorded so that "
    "every plant balances.",
    "Off-site plants are shared city assets; only the district's share is modeled.",
]:
    d.assume(a)
for l in [
    "boundaryExchange can only target on-site assets. Mass leaving off-site plants as flue gas or biogas and "
    "hazardous waste destroyed are recorded under offsiteExchanges in ledger.json. Proposed extension: an "
    "'environmentExchange' relationship from any twin.",
    "The reference scenario (city norm) and the sensitivity cases are not assets and have no place in the graph; "
    "they are recorded under referenceScenario and sensitivities in ledger.json.",
    "A flow carries one quantity; the material composition of mixed streams is recorded under composition in "
    "ledger.json.",
    "Electricity for the vacuum fans is a supporting reference flow in MWh with its own system name; its unit is "
    "under systemUnits in ledger.json and it is not balanced in this design.",
]:
    d.limitation(l)

models = json.load(open(os.path.join(HERE, "model.json")))
graph = d.graph(models)
export_checks = validate_export(graph, models, list(d.requested))
sens = lambda s: dict(landfill_t=s["landfill"], reduction=s["kpi"]["landfill_cut"], burned_t=s["chp_in"])
extra = {
    "kpi": k,
    "referenceScenario": {"name": "city norm", "generated_t": T, "recycled_t": T * p["base_recycle"],
                          "incinerated_t": T * p["base_incinerate"], "landfilledDirect_t": T * p["base_landfill"],
                          "ashLandfilled_t": T * p["base_incinerate"] * p["base_ash"],
                          "landfilledTotal_t": r["base_landfill"]},
    "sensitivities": {"noAshAggregate": sens(s_ash), "sorting25PercentLower": sens(s_cap), "both": sens(s_both)},
    "composition": {"generated_t": p["gen"], "captureRates": p["capture"]},
    "parameters": p, "exportChecks": export_checks,
}
ledger = d.ledger(extra)
ledger["ledgerAgreesWithGraph"] = ledger_agreement(graph, ledger)
json.dump(graph, open(os.path.join(HERE, "graph.json"), "w"), indent=1)
json.dump(ledger, open(os.path.join(HERE, "ledger.json"), "w"), indent=1)

# ---------------- figures ----------------
C = ["#8ab17d", "#2a9d8f", "#e9c46a", "#e76f51", "#6c757d", "#12355b"]
fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.4), gridspec_kw={"width_ratios": [1.2, 1]})
ax = axs[0]
cats = ["Reuse", "Material recycling", "Digestion and composting", "Energy recovery", "Hazardous treatment",
        "Direct landfill"]
des = [r["reuse"], r["mrf_out"] + r["rc_recyc"], r["food_sep"] - r["dig_reject"] + r["garden_comp"], r["chp_in"],
       r["rc_haz"], r["rc_landfill"]]
assert abs(sum(des) - T) < 1e-6
base = [0, T * p["base_recycle"], 0, T * p["base_incinerate"], 0, T * p["base_landfill"]]
left = [0, 0]
order = [0, 1, 2, 3, 4, 5]
cols = [C[0], C[1], C[2], C[3], C[5], C[4]]
for i in order:
    v = [base[i], des[i]]
    ax.barh(["City norm", "Design"], v, left=left, color=cols[i], label=cats[i])
    left = [a + b for a, b in zip(left, v)]
ax.invert_yaxis()
ax.set_xlabel("tonnes per year, first destination")
ax.set_title("Where 12,000 t of waste goes first", fontsize=10)
ax.legend(frameon=False, fontsize=7, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.27))
ax = axs[1]
labs = ["City\nnorm", "Design", "No ash\nreuse", "25 % less\nsorting", "Both\nsetbacks"]
vals = [r["base_landfill"], r["landfill"], s_ash["landfill"], s_cap["landfill"], s_both["landfill"]]
ax.bar(range(5), vals, color=[C[4], C[1], C[2], C[2], C[2]])
ax.axhline(limit, color="black", ls="--", lw=1)
ax.text(4.45, limit + 80, "limit: -60 %", ha="right", fontsize=8)
for i, v in enumerate(vals):
    ax.text(i, v + 80, fmt(v, 0), ha="center", fontsize=8)
ax.set_xticks(range(5))
ax.set_xticklabels(labs, fontsize=8)
ax.set_ylabel("tonnes landfilled per year")
ax.set_title("Landfill including ash and residues", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "targets.png"), dpi=200)
plt.close(fig)
d.diagram("waste", os.path.join(FIG, "waste-flows.png"), SCRATCH)
figures = {n: os.path.join(FIG, n + ".png") for n in ["targets", "waste-flows"]}

md = "\n## Generation and capture by stream\n\n| Stream | Generated t/yr | Captured at source |\n|---|---:|---:|\n"
for n, v in p["gen"].items():
    cpt = p["capture"].get(n)
    md += f"| {n} | {fmt(v, 0)} | {'-' if cpt is None else f'{100 * cpt:.0f} %'} |\n"
md += "\n## Sensitivity cases\n\n| Case | Landfilled t/yr | Reduction | Burned t/yr |\n|---|---:|---:|---:|\n"
for n, s in [("Design", r), ("No bottom ash used as aggregate", s_ash), ("Sorting 25 % lower", s_cap),
             ("Both", s_both)]:
    md += f"| {n} | {fmt(s['landfill'], 0)} | {100 * s['kpi']['landfill_cut']:.1f} % | {fmt(s['chp_in'], 0)} |\n"
write_calculations(d, os.path.join(HERE, "calculations.md"), "waste system", [("Main steps", r["log"])], md, ledger,
                   export_checks)

CW_ = [0.07, 0.27, 0.11, 0.09, 0.1, 0.36]
sections = [
    ("1. Result in brief", [
        "The district sends <b>%s tonnes per year to landfill, %.0f %% less by weight than the city norm</b> of %s "
        "tonnes (target: 60 %% less). The figure counts everything that ends in a landfill, including ash from "
        "energy recovery and treatment residues." % (fmt(r["landfill"], 0), 100 * k["landfill_cut"], fmt(r["base_landfill"], 0)),
        "Of the 12,000 tonnes generated each year, %.0f %% is reused or recycled as material, %.0f %% is digested or "
        "composted, and %.0f %% goes to energy recovery. Only inert items, %.1f %% of the total, are landfilled "
        "untreated." % (100 * k["material_rate"], 100 * (r["food_sep"] - r["dig_reject"] + r["garden_comp"]) / T,
                        100 * k["energy_rate"], 100 * r["rc_landfill"] / T),
        "The target holds under both setbacks tested: if no bottom ash can be used as aggregate and residents sort "
        "25 %% less than assumed, the reduction is still %.0f %%. The landfill result is robust because energy "
        "recovery catches what sorting misses; the recycling result is not." % (100 * s_both["kpi"]["landfill_cut"]),
        ("fig", "targets", "Left: first destination of generated waste. Right: tonnes finally landfilled, with "
                           "sensitivity cases; the dashed line is the 60 % reduction limit.", 75),
    ]),
    ("2. Goals, indicators and how they were read", [
        ("table", [
            ["Goal in the brief", "Indicator and boundary", "Target", "Design value"],
            ["Reduce waste sent to landfill by 60 % by weight",
             "Tonnes of district waste and treatment residues deposited in landfill in 2035, against the city norm "
             "for the same 12,000 t", "at most %s t/yr" % fmt(limit, 0),
             "%s t/yr (-%.0f %%)" % (fmt(r["landfill"], 0), 100 * k["landfill_cut"])],
            ["Own supporting target", "Untreated waste landfilled directly", "at most 1 % of generation",
             "%.1f %%" % (100 * r["rc_landfill"] / T)],
        ], [0.24, 0.4, 0.16, 0.2]),
        "The brief gives no baseline. The city norm is assumed as 20 % recycled, 50 % incinerated with ash "
        "landfilled, and 30 % landfilled directly, so that 43 % of waste by weight ends in landfill. The same "
        "generation is used for norm and design, so the result comes from routing alone, not from assumed "
        "waste prevention.",
        "Ash is counted. A design that burned everything would show almost no direct landfill but would still "
        "deposit about a fifth of the weight as ash.",
    ]),
    ("3. The design", [
        ("h2", "Inside the district"),
        "<b>Vacuum collection</b> with three inlets at every entrance (food, paper, residual) carries %s t/yr "
        "through underground pipes to two terminals at the district edge." % fmt(r["vac_t"], 0),
        "<b>Recycling rooms</b> in each block take glass, metal and plastic packaging (%s t/yr)." % fmt(r["rooms"], 0),
        "<b>Reuse and recycling centre</b> takes bulky, electrical, hazardous and textile items (%s t/yr); %s t/yr "
        "goes back into use." % (fmt(r["rc_in"], 0), fmt(r["reuse"], 0)),
        "<b>Park composting yard</b> turns %s t/yr of park waste into compost for the parks." % fmt(r["garden_comp"], 0),
        ("h2", "Outside the district (shared city plants, district share only)"),
        "<b>Sorting plant</b>: %s t/yr of paper and packaging, 10 %% of paper and plastics rejected to energy recovery." % fmt(r["mrf_in"], 0),
        "<b>Co-digestion plant</b> at the wastewater works: %s t/yr of food waste gives biogas and %s t/yr of "
        "digestate for farmland." % (fmt(r["food_sep"], 0), fmt(r["digestate"], 0)),
        "<b>Waste-fired CHP</b>: %s t/yr. Bottom ash (%s t) is treated: metals recovered, 62 %% graded as "
        "construction aggregate, 30 %% landfilled. Fly ash (%s t) goes to a hazardous-residue cell."
        % (fmt(r["chp_in"], 0), fmt(r["bottom"], 0), fmt(r["fly"], 0)),
        "<b>Landfill</b> receives %s t/yr: %s t unusable bottom ash, %s t fly ash, %s t inert items and %s t "
        "hazardous residues." % (fmt(r["landfill"], 0), fmt(r["ash_landfill"], 0), fmt(r["fly"], 0),
                                 fmt(r["rc_landfill"], 0), fmt(r["haz_landfill"], 0)),
        ("fig", "waste-flows", "Waste flows between assets, tonnes per year. Green boxes are outputs. Mass leaving "
                               "as flue gas, biogas and reused goods is listed in Appendix A.", 110),
    ]),
    ("4. Validation", [
        "Waste mass was balanced in tonnes for every asset and for the district boundary over 2035, with stock "
        "changes included. The landfill is modeled as a stock that starts the year at zero.",
        ("h2", "Physical balances and targets"),
        ("table", chk_rows(d, ["physical balance", "performance target"]), CW_),
        ("h2", "Performance evidence"),
        "No measured dataset was available in this run. Key parameters were only screened against ranges from "
        "general engineering practice.",
        ("table", chk_rows(d, ["performance evidence"]), CW_),
        ("h2", "Spatial, social, economic and environmental constraints"),
        ("table", chk_rows(d, ["spatial constraint", "socio-economic-environmental"]), CW_),
        ("h2", "What the checks changed in the design"),
        "Counting ash showed that the result depends more on what happens to bottom ash than on direct landfill, "
        "so an ash treatment plant with metal recovery was added and the no-reuse case was tested. Food waste is "
        "collected through its own vacuum inlet instead of kitchen grinders, which keeps it out of the wastewater.",
    ]),
    ("5. Assumptions, open issues and trade-offs", [
        ("h2", "Assumptions"),
    ] + ["- " + a for a in d.assumptions] + [
        ("h2", "Unresolved quantities (also in ledger.json)"),
        ("table", [["ID", "Asset", "Quantity", "Why open", "Affects"]] +
         [[u["id"], u["asset"], u["quantity"], u["reason"], u["affectedCheck"]] for u in d.unres],
         [0.17, 0.12, 0.25, 0.26, 0.2]),
        ("h2", "Trade-offs and risks"),
        "- <b>Recycling against energy.</b> Every tonne sorted for recycling is a tonne less fuel for district "
        "heating. The landfill target does not distinguish between them; material recycling was given priority.",
        "- <b>Sorting behaviour.</b> With 25 %% less sorting, %s t/yr more is burned." % fmt(s_cap["chp_in"] - r["chp_in"], 0),
        "- <b>Ash.</b> If bottom ash cannot be used, landfill doubles to %s t/yr but stays within the limit." % fmt(s_ash["landfill"], 0),
        "- <b>Construction phase.</b> Building on a former industrial harbor produces excavated soil and "
        "construction waste outside this operating-year account.",
        "- <b>Vacuum system.</b> About %s MWh/yr of electricity for the fans is a demand on the energy system." % fmt(r["vac_el"], 0),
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
    fh.write(f"""# North European harbor district: waste system

Waste design for a 200 ha harbor district (11,000 apartments, 25,000 residents), built as an environmental
metabolism model. The full explanation is in **design-report.pdf**.

| Target | Limit | Design |
|---|---|---|
| Waste sent to landfill, incl. ash and residues, against city norm ({fmt(r['base_landfill'], 0)} t/yr) | -60 % ({fmt(limit, 0)} t/yr) | -{100 * k['landfill_cut']:.0f} % ({fmt(r['landfill'], 0)} t/yr) |
| Same, no bottom ash reused and 25 % less sorting | -60 % | -{100 * s_both['kpi']['landfill_cut']:.0f} % |

## Files

- `design-report.pdf`: design, assumptions, validation findings, open issues
- `model.json`: DTDL interfaces (unchanged bundle of the skill)
- `graph.json`: Azure Digital Twins Explorer import file ({n_t} twins, {n_r} relationships, models embedded)
- `ledger.json`: basis of every stock, flow and exchange; balances; checks; reference scenario; sensitivities
- `calculations.md`: calculation steps and check results
- `calc.py`, `waste_model.py`, `emm_lib.py`: regenerate everything with `python3 calc.py`
- `figures/`: charts used in the report

## Status of checks

Balances, targets and structural checks on the export were run locally by `calc.py`. The models were not run
through the official DTDL parser and the graph was not imported into an Azure Digital Twins instance.
""")

print("twins", n_t, "relationships", n_r)
print("export checks failing:", [c for c in export_checks if c["status"] != "pass"])
print("ledger agrees:", ledger["ledgerAgreesWithGraph"])
print("balances failing:", [b for b in bal if b["status"] == "fail"])
for b in bb:
    print(b["system"], b["status"], b["residual"])
for c in d.checks:
    print(c["id"], c["status"], None if c["value"] is None else round(c["value"], 2))
