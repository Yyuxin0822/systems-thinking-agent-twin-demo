"""Water system of the North European harbor district: run to regenerate every deliverable.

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

import water_model as wm
from emm_lib import (Design, balance_checks, build_pdf, chk_rows, fmt, ledger_agreement, range_check,
                     validate_export, write_calculations)

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".tmp")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
PREFIX = "nehd-wt"

p = wm.params()
r = wm.compute(p)
k = r["kpi"]

d = Design(PREFIX, "North European harbor district: water system",
           "Former industrial harbor, North European harbor city: 200 ha district (150 ha land, 50 ha water)",
           "2035-01-01/2035-12-31", "2035-01-01T00:00:00Z", "2035-12-31T24:00:00Z",
           requested={"water": ("m3/year", "m3", 1.0)},
           other_units={"nitrogen": ("t/year", "t", 1.0), "phosphorus": ("t/year", "t", 1.0),
                        "metals": ("kg/year", "kg", 1.0)})
wm.build(d, p, r)

# ---------------- checks ----------------
bal, bb = balance_checks(d, "water in m3, nitrogen and phosphorus in t, metals in kg, each balanced separately")
d.check("KPI-1", "performance target", "Drinking water supplied per resident, incl. premises and network leakage",
        r["all_lpd"], "<=", p["target_lpd"], "l/person/day",
        "households alone use %.0f l/person/day; city norm 200" % r["hh_lpd"])
d.check("KPI-2", "performance target", "Cut in metals index (Cu, Zn, Pb, Ni, Cr, Cd, Hg) in raw wastewater",
        100 * k["metals_cut"], ">=", 50.0, "%", "%s kg/yr against %s kg/yr at city norm" % (fmt(r["m_des"]), fmt(r["m_norm"])))
d.check("KPI-3", "performance target", "Cut in nitrogen discharged to the sea after treatment",
        100 * k["n_sea_cut"], ">=", 50.0, "%", "%s t/yr against %s t/yr at city norm" % (fmt(r["n_eff"]), fmt(r["n_eff_norm"])))
d.check("KPI-4", "performance target", "Cut in phosphorus discharged to the sea after treatment",
        100 * k["p_sea_cut"], ">=", 50.0, "%", "%s t/yr against %s t/yr at city norm" % (fmt(r["p_eff"]), fmt(r["p_eff_norm"])))
d.check("KPI-5", "performance target", "Cut in nitrogen in raw wastewater (stricter reading of the goal)",
        100 * k["n_raw_cut"], ">=", 50.0, "%",
        "Not met. Nitrogen in sewage follows diet; halving it at source needs urine-separating or vacuum toilets.")
d.check("KPI-6", "performance target", "Cut in phosphorus in raw wastewater (stricter reading of the goal)",
        100 * k["p_raw_cut"], ">=", 50.0, "%",
        "Not met. Phosphate-free products give 25 %; the rest is of dietary origin.")
d.check("KPI-7", "performance target", "Stormwater sent to the sewer and treatment works", k["storm_to_sewer"], "==",
        0.0, "m3/yr", "separate sanitary sewers without stormwater connections")
back = (r["ret_et"] + r["ret_inf"] + r["ret_harbor"]) / r["rain_land"] * 100
d.check("KPI-8", "performance target", "Rain on land returned to air, ground or harbor within the year", back, ">=",
        99.0, "%", "evaporation and plants %.0f %%, infiltration %.0f %%, harbor %.0f %%; the remainder raised the "
        "canal water level" % (100 * k["et_share"], 100 * k["inf_share"], 100 * k["harbor_share"]))
d.check("KPI-9", "performance target", "Traffic-surface runoff treated before reaching the harbor (own target)",
        100 * p["treat_share"], ">=", 90.0, "%", "assumed capture of a 15 mm first-flush store; not verified with a "
        "rainfall series")
d.check("CAP-1", "physical balance", "First-flush volume against treatment storage", r["first_flush"], "<=",
        p["swt_cap_m3"], "m3", "15 mm on 40 ha at 85 % runoff")
hh10 = (r["hh_lpd"] * 1.1 + p["nonres_lpd"]) / (1 - p["leak_frac"])
d.check("SENS-1", "performance target", "Drinking water per resident if household use is 10 % above design", hh10,
        "<=", p["target_lpd"], "l/person/day",
        "Fails: the design has a margin of only %.1f l. Fallback: rainwater or canal water for toilet flushing in "
        "later building phases." % (p["target_lpd"] - r["all_lpd"]))
range_check(d, "EVD-1", "Household use against efficient North European households with metering", r["hh_lpd"], 85, 120, "l/person/day")
range_check(d, "EVD-2", "Annual rainfall against North European harbor cities", p["rain_mm"], 450, 800, "mm")
range_check(d, "EVD-3", "Annual green-roof retention against extensive roofs in cool climates", p["groof_et"], 0.4, 0.7, "-")
range_check(d, "EVD-4", "Nitrogen removal of the district line against advanced treatment works", 1 - p["n_eff"], 0.7, 0.9, "-")
range_check(d, "EVD-5", "Leakage of a new metered network", p["leak_frac"], 0.02, 0.10, "-")
range_check(d, "EVD-6", "Retention of particle-bound metals in settling basins with biofilters", p["swt_retention"], 0.5, 0.9, "-")
d.check("SPA-1", "spatial constraint", "Land taken by canals, ponds and stormwater treatment", 100 * 6.5 / 150, "<=",
        5.0, "% of land", "5 ha canals and ponds + 1.5 ha treatment")
d.check("SPA-2", "spatial constraint", "Green roofs plus rooftop solar panels against roof area", 10.0 + 4.0, "<=",
        20.0, "ha", "4 ha of panels is the roof share reserved in the energy design of this district")
d.note_check("SPA-3", "spatial constraint", "Infiltration on a former industrial site", "flagged",
             "Infiltration is counted only for parks and courtyards on clean fill. Where contaminated soil stays "
             "in place under a cap, surfaces must drain to the canals instead; the split needs the soil survey.")
d.note_check("SEE-1", "socio-economic-environmental", "Cost", "not tested", "No cost model was built.")
d.note_check("SEE-2", "socio-economic-environmental", "Residents", "screened",
             "The water target depends on behaviour as well as fittings: apartment metering with visible "
             "feedback, shared laundries with efficient machines. Canals and ponds add amenity and need safe edges.")
d.note_check("SEE-3", "socio-economic-environmental", "Receiving waters and soil", "flagged",
             "Biosolids go to farmland only if certified; the halved metal load is what makes this plausible, but "
             "it was not tested against limit values. Fallback: incineration with phosphorus recovery from ash.")

d.unresolved("tidal_exchange", "harbor", "outflow", "water", "gross water exchange between the harbor basin and "
             "the open sea", "m3/year", "Depends on tide, wind and through-flow; only the net outflow is modeled.",
             "harbor water quality; not needed for the water balance")
d.unresolved("groundwater", "parks", "outflow", "water", "groundwater stored under the district and its discharge "
             "to the harbor", "m3", "No hydrogeological data; infiltration is booked as leaving the boundary.",
             "split of KPI-8 between ground and harbor")
d.unresolved("metals_to_sea", "harbor", "outflow", "metals", "runoff metals exported from the basin to the open "
             "sea", "kg/year", "Unknown; all runoff metals reaching the basin are booked as accumulation.",
             "harbor metals stock (upper bound)")
d.unresolved("micropollutants", "bld", "outflow", "water", "pharmaceuticals, microplastics and household "
             "chemicals in wastewater", "kg/year", "Not quantified; the metals index stands in for hazardous "
             "substances.", "completeness of the pollutant target")

for a in [
    "Accounting period: the first full operating year after build-out, 1 January to 31 December 2035.",
    "Drinking water target: all drinking water supplied to the district, including schools, shops and network "
    "leakage, divided by 25,000 residents. This is stricter than household use alone.",
    "City norm (reference): 200 l/person/day; 13.5 g nitrogen and 2.0 g phosphorus per person per day in raw "
    "wastewater; 25 g metals index per person per year; treatment removing 60 % of nitrogen and 90 % of phosphorus; "
    "combined sewers carrying stormwater.",
    "Pollutants are read in two groups. Hazardous substances are represented by a metals index and measured in raw "
    "wastewater, where source control acts. Nutrients are measured where they become pollution, in the discharge to "
    "the sea. The stricter reading (nutrients halved in raw wastewater) is reported as not met.",
    "Rainwater is 'returned to the natural water cycle' when it evaporates, infiltrates through clean soil or "
    "reaches the harbor through planted canals, and none enters the sewer.",
    "Rainfall 550 mm per year; annual partition coefficients per surface type are assumptions, not simulated.",
    "The wastewater works is an existing city plant outside the district; only the district's share is modeled.",
    "Nutrients and metals in stormwater other than traffic metals are not modeled.",
]:
    d.assume(a)
for l in [
    "boundaryExchange can only target on-site assets. Nitrogen released to air at the off-site treatment works is "
    "recorded under offsiteExchanges in ledger.json. Proposed extension: an 'environmentExchange' relationship "
    "from any twin.",
    "Nitrogen, phosphorus and metals are separate substances and are carried as supporting systems with their own "
    "system names and flowsTo links; their units are under systemUnits in ledger.json.",
    "The reference scenario (city norm) is not a set of assets and has no place in the graph; it is recorded under "
    "referenceScenario in ledger.json.",
    "Storage capacities and event volumes (first flush) have no schema field; they are under capacities and checks "
    "in ledger.json.",
]:
    d.limitation(l)

# ---------------- export ----------------
models = json.load(open(os.path.join(HERE, "model.json")))
graph = d.graph(models)
export_checks = validate_export(graph, models, list(d.requested))
extra = {
    "kpi": k,
    "referenceScenario": {
        "name": "city norm", "drinkingWater_l_per_person_day": p["norm_lpd"], "supply_m3_per_year": r["norm_supply"],
        "nitrogenRawWastewater_t": r["n_norm"], "phosphorusRawWastewater_t": r["p_norm"],
        "metalsRawWastewater_kg": r["m_norm"], "nitrogenToSea_t": r["n_eff_norm"],
        "phosphorusToSea_t": r["p_eff_norm"]},
    "householdUse_l_per_person_day": {"design": dict(p["use_design"]), "cityNorm": dict(p["use_norm"])},
    "metalsSources_g_per_person_year": [dict(source=a, cityNorm=b, design=c) for a, b, c in p["metals"]],
    "parameters": {a: b for a, b in p.items()},
    "exportChecks": export_checks,
}
ledger = d.ledger(extra)
ledger["ledgerAgreesWithGraph"] = ledger_agreement(graph, ledger)
json.dump(graph, open(os.path.join(HERE, "graph.json"), "w"), indent=1)
json.dump(ledger, open(os.path.join(HERE, "ledger.json"), "w"), indent=1)

# ---------------- figures ----------------
C = ["#12355b", "#2a9d8f", "#e9c46a", "#e76f51", "#8ab17d", "#6c757d", "#7b9acc"]
fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.9), gridspec_kw={"width_ratios": [1.1, 1]})
ax = axs[0]
left = [0, 0]
for i, (name, _) in enumerate(p["use_design"]):
    v = [p["use_norm"][i][1], p["use_design"][i][1]]
    ax.barh(["City norm", "Design"], v, left=left, color=C[i], label=name)
    left = [a + b for a, b in zip(left, v)]
ax.axvline(100, color="black", ls="--", lw=1)
ax.text(102, 0.53, "target 100", fontsize=8)
ax.set_xlabel("litres per person per day (households)")
ax.set_title("Household drinking water by end use", fontsize=10)
ax.legend(frameon=False, fontsize=7, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.2))
ax.invert_yaxis()
ax = axs[1]
labs = ["Metals,\nraw", "Nitrogen,\nto sea", "Phosphorus,\nto sea", "Nitrogen,\nraw", "Phosphorus,\nraw"]
vals = [100 * k[x] for x in ["metals_cut", "n_sea_cut", "p_sea_cut", "n_raw_cut", "p_raw_cut"]]
ax.bar(range(5), vals, color=[C[1] if v >= 50 else C[3] for v in vals])
ax.axhline(50, color="black", ls="--", lw=1)
for i, v in enumerate(vals):
    ax.text(i, v + 2, f"{v:.0f} %", ha="center", fontsize=8)
ax.set_xticks(range(5))
ax.set_xticklabels(labs, fontsize=7.5)
ax.set_ylabel("reduction against city norm, %")
ax.set_ylim(0, 100)
ax.set_title("Pollutant reductions (target 50 %)", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "targets.png"), dpi=200)
plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 3.2))
surf = [("Green roofs", "groof", r["g_et"], 0, r["g_run"]), ("Other roofs", "croof", r["c_ev"], 0, r["rain"]["croof"] - r["c_ev"]),
        ("Streets and quays", "streets", r["s_ev"] - p["cistern_streets"] + r["swt_loss"], 0, r["swt_out"] + r["bypass"]),
        ("Courtyards", "yards", r["y_et"], r["y_inf"], r["y_run"]),
        ("Parks", "parks", r["pk_et"] - p["cistern_parks"], r["pk_inf"], r["pk_run"]),
        ("Canals and ponds", "canal", p["canal_evap"], 0, r["rain"]["canal"] - p["canal_evap"])]
names = [s[0] for s in surf]
a = [s[2] / 1000 for s in surf]
b = [s[3] / 1000 for s in surf]
c = [s[4] / 1000 for s in surf]
ax.barh(names, a, color=C[4], label="Evaporation and plants")
ax.barh(names, b, left=a, color=C[2], label="Infiltration")
ax.barh(names, c, left=[x + y for x, y in zip(a, b)], color=C[6], label="Runoff to canals, cisterns and harbor")
ax.invert_yaxis()
ax.set_xlabel("thousand m3 per year")
ax.set_title("Where the rain on each surface goes (550 mm per year)", fontsize=10)
ax.legend(frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "rain.png"), dpi=200)
plt.close(fig)
d.diagram("water", os.path.join(FIG, "water-flows.png"), SCRATCH)
d.diagram("metals", os.path.join(FIG, "metals-flows.png"), SCRATCH)
figures = {n: os.path.join(FIG, n + ".png") for n in ["targets", "rain", "water-flows", "metals-flows"]}

# ---------------- calculations.md ----------------
md = "\n## Household use by end use (l/person/day)\n\n| End use | City norm | Design |\n|---|---:|---:|\n"
for (n, a_), (_, b_) in zip(p["use_norm"], p["use_design"]):
    md += f"| {n} | {a_:.0f} | {b_:.0f} |\n"
md += f"| Total | {sum(v for _, v in p['use_norm']):.0f} | {r['hh_lpd']:.0f} |\n"
md += "\n## Metals index by source (g/person/year)\n\n| Source | City norm | Design |\n|---|---:|---:|\n"
for n, a_, b_ in p["metals"]:
    md += f"| {n} | {a_} | {b_} |\n"
md += f"| Total | {sum(a_ for _, a_, _ in p['metals'])} | {sum(b_ for _, _, b_ in p['metals'])} |\n"
write_calculations(d, os.path.join(HERE, "calculations.md"), "water system", [("Main steps", r["log"])], md, ledger,
                   export_checks)

# ---------------- report ----------------
CW_ = [0.07, 0.27, 0.11, 0.09, 0.1, 0.36]
sections = [
    ("1. Result in brief", [
        "The district is supplied with <b>%.1f litres of drinking water per resident per day</b>, counting schools, "
        "shops and network leakage, against a target of 100 and a city norm of 200. Households alone use %.0f "
        "litres." % (r["all_lpd"], r["hh_lpd"]),
        "<b>No rainwater enters the sewer.</b> Rain on the 150 ha of land returns to the natural cycle within the "
        "district: %.0f %% through evaporation and plants, %.0f %% by infiltration and %.0f %% to the harbor through "
        "planted canals, after treatment where it has run off traffic surfaces."
        % (100 * k["et_share"], 100 * k["inf_share"], 100 * k["harbor_share"]),
        "<b>Pollutants are halved under the reading explained in section 2, not under the strictest reading.</b> "
        "The metals index in raw wastewater falls by %.0f %%. Nitrogen and phosphorus reaching the sea fall by %.0f %% "
        "and %.0f %%. Nitrogen and phosphorus in raw wastewater fall by only %.0f %% and %.0f %%, because they "
        "follow diet; halving them at source would need separating toilets, which this design does not include."
        % (100 * k["metals_cut"], 100 * k["n_sea_cut"], 100 * k["p_sea_cut"], 100 * k["n_raw_cut"], 100 * k["p_raw_cut"]),
        "The water target has a margin of only %.1f litres. It fails if household use is 10 %% above design."
        % (p["target_lpd"] - r["all_lpd"]),
        ("fig", "targets", "Left: household use by end use against the city norm. Right: pollutant reductions; "
                           "raw = in raw wastewater; red bars miss the 50 % line.", 80),
    ]),
    ("2. Goals, indicators and how they were read", [
        ("table", [
            ["Goal in the brief", "Indicator and boundary", "Target", "Design value"],
            ["Halve drinking water use to 100 l/person/day (city norm 200)",
             "All drinking water supplied to the district / 25,000 residents, 2035", "100 l/person/day",
             "%.1f (households %.0f)" % (r["all_lpd"], r["hh_lpd"])],
            ["Reduce pollutants in wastewater by 50 %: hazardous substances",
             "Metals index (Cu, Zn, Pb, Ni, Cr, Cd, Hg) in raw wastewater against city norm", "-50 %",
             "-%.0f %%" % (100 * k["metals_cut"])],
            ["Reduce pollutants in wastewater by 50 %: nutrients",
             "Nitrogen and phosphorus discharged to the sea after treatment, against city norm", "-50 %",
             "N -%.0f %%, P -%.0f %%" % (100 * k["n_sea_cut"], 100 * k["p_sea_cut"])],
            ["Stricter reading, reported for transparency", "Nitrogen and phosphorus in raw wastewater", "-50 %",
             "N -%.0f %%, P -%.0f %% (not met)" % (100 * k["n_raw_cut"], 100 * k["p_raw_cut"])],
            ["Return rainwater to the natural water cycle", "Stormwater to sewer; share of land rain returned to "
             "air, ground or harbor", "0 m3 to sewer; 100 % returned", "0 m3; %.1f %% (rest stored in canals)" % back],
        ], [0.26, 0.36, 0.17, 0.21]),
        "The brief does not say which pollutants or where to measure them. Metals and persistent chemicals cannot "
        "be broken down by treatment, so they are tackled at source and measured in raw wastewater. Nutrients are "
        "removed and partly recycled at the works, so they are measured in what reaches the sea. Under the "
        "stricter reading the nutrient goal is not met, and the report says so.",
        "pagebreak",
    ]),
    ("3. The design", [
        ("h2", "Drinking water and wastewater"),
        "<b>Buildings.</b> Dual-flush toilets (4 and 2 litres), 6 to 8 litre-per-minute showers, efficient shared "
        "laundries and dishwashers, aerated taps, and a meter with visible feedback in every apartment. "
        "No copper pipes and no kitchen waste grinders.",
        "<b>Drinking water network.</b> Welded plastic pipes in metered zones; 3 %% leakage. Supply %s m3/yr against "
        "%s m3/yr at city norm." % (fmt(r["supply"]), fmt(r["norm_supply"])),
        "<b>Sanitary sewers</b> carry only wastewater, %s m3/yr, to the city treatment works outside the district. "
        "A district line there removes 85 %% of nitrogen and 97 %% of phosphorus. Biosolids carry %.1f t of "
        "phosphorus per year to farmland if they pass certification." % (fmt(r["ww"]), r["p_sl"]),
        ("h2", "Rainwater"),
        "<b>Green roofs</b> (10 ha) hold back half of their rain. <b>Other roofs</b> (10 ha) feed cisterns that "
        "supply irrigation and street cleaning, so these uses take no drinking water.",
        "<b>Streets and quays</b> (40 ha) drain to settling basins and planted biofilters sized for the first "
        "15 mm of each rain event. They hold back about 70 % of traffic metals.",
        "<b>Courtyards and parks</b> (85 ha) evaporate and infiltrate most of their rain; infiltration is allowed "
        "only through clean fill.",
        "<b>Canals and ponds</b> (5 ha) collect all remaining runoff and release %s m3/yr over weirs to the "
        "<b>harbor basin</b>." % fmt(r["canal_out"]),
        ("fig", "water-flows", "Water flows between assets, m3 per year. Blue boxes are inputs, green boxes outputs. "
                               "Rain, evaporation and infiltration are boundary exchanges listed in Appendix A.", 105),
        ("fig", "rain", "Annual fate of rain by surface type.", 68),
        ("fig", "metals-flows", "Metals index, kg per year: wastewater path (to biosolids and sea) and street-runoff "
                                "path (to sediment and harbor).", 60),
    ]),
    ("4. Validation", [
        "Water was balanced in m3 for every asset and for the district boundary over 2035, with stock changes "
        "included. Nitrogen, phosphorus and metals were each balanced separately in their own units.",
        ("h2", "Physical balances and targets"),
        ("table", chk_rows(d, ["physical balance", "performance target"]), CW_),
        ("h2", "Performance evidence"),
        "No simulation, rainfall series or measured dataset was available in this run. Key parameters were only "
        "screened against ranges from general engineering practice.",
        ("table", chk_rows(d, ["performance evidence"]), CW_),
        ("h2", "Spatial, social, economic and environmental constraints"),
        ("table", chk_rows(d, ["spatial constraint", "socio-economic-environmental"]), CW_),
        ("h2", "What the checks changed in the design"),
        "The first sizing, with 96 litres of household use and 5 % network leakage, came to about 105 litres per "
        "resident once premises and leakage were counted. Household use was tightened to 92 litres, leakage to "
        "3 %, and irrigation and street cleaning were moved to cisterns. Infiltration in parks was set at 25 % "
        "of rain instead of a typical 40 % because of the site's industrial soils, which increases canal flow. "
        "Kitchen waste grinders were excluded because they would add nutrients and solids to wastewater.",
    ]),
    ("5. Assumptions, open issues and trade-offs", [
        ("h2", "Assumptions"),
    ] + ["- " + a for a in d.assumptions] + [
        ("h2", "Unresolved quantities (also in ledger.json)"),
        ("table", [["ID", "Asset", "Quantity", "Why open", "Affects"]] +
         [[u["id"], u["asset"], u["quantity"], u["reason"], u["affectedCheck"]] for u in d.unres],
         [0.17, 0.12, 0.25, 0.26, 0.2]),
        ("h2", "Trade-offs and risks"),
        "- <b>Thin margin on water use.</b> Behaviour decides whether 92 litres per person holds. Rainwater for "
        "toilet flushing is the fallback but would take roof runoff away from canals and irrigation.",
        "- <b>Source separation.</b> Urine-separating or vacuum toilets would meet the stricter nutrient reading and "
        "save more water, but need a second pipe system and resident acceptance in 11,000 apartments.",
        "- <b>Less water, less wastewater heat.</b> Halving water use cuts wastewater volume and the heat that can "
        "be recovered from it, and lowers hot-water energy demand. An integrated design must recompute both.",
        "- <b>Roofs.</b> Green roofs and solar panels compete for the same 20 ha unless combined.",
        "- <b>Biosolids.</b> Recycling phosphorus to farmland depends on metal limits that were not tested.",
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
    fh.write(f"""# North European harbor district: water system

Water design for a 200 ha harbor district (11,000 apartments, 25,000 residents), built as an environmental
metabolism model. The full explanation is in **design-report.pdf**.

| Target | Limit | Design |
|---|---|---|
| Drinking water per resident, incl. premises and leakage | 100 l/person/day | {r['all_lpd']:.1f} |
| Metals index in raw wastewater | -50 % | -{100 * k['metals_cut']:.0f} % |
| Nitrogen / phosphorus discharged to the sea | -50 % | -{100 * k['n_sea_cut']:.0f} % / -{100 * k['p_sea_cut']:.0f} % |
| Nitrogen / phosphorus in raw wastewater (stricter reading) | -50 % | -{100 * k['n_raw_cut']:.0f} % / -{100 * k['p_raw_cut']:.0f} % (not met) |
| Stormwater to sewer | 0 m3/yr | 0 |

## Files

- `design-report.pdf`: design, assumptions, validation findings, open issues
- `model.json`: DTDL interfaces (unchanged bundle of the skill)
- `graph.json`: Azure Digital Twins Explorer import file ({n_t} twins, {n_r} relationships, models embedded)
- `ledger.json`: basis of every stock, flow and exchange; balances; checks; reference scenario; unresolved items
- `calculations.md`: calculation steps and check results
- `calc.py`, `water_model.py`, `emm_lib.py`: regenerate everything with `python3 calc.py`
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
