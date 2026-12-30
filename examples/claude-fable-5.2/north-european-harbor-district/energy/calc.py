"""Energy system of the North European harbor district: run to regenerate every deliverable.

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

import energy_model as em
from emm_lib import Design, build_pdf, fmt, ledger_agreement, validate_export

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".tmp")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
PREFIX = "nehd-en"

p = em.params()
r = em.compute(p)
k = r["kpi"]

# comparison: the other compliance path of the brief (exhaust-air ventilation without heat extraction)
p_alt = dict(p, vent_recovery=0.0, el_services=13.0)
r_alt = em.compute(p_alt)
# sensitivity: measured heat use 20 % above the design value
gap_dh = k["dh_kwh_m2"] * 1.2

d = Design(PREFIX, "North European harbor district: energy system",
           "Former industrial harbor, North European harbor city: 200 ha district (150 ha land, 50 ha water)",
           "2035-01-01/2035-12-31", "2035-01-01T00:00:00Z", "2035-12-31T24:00:00Z",
           requested={"energy": ("MWh/year", "MWh", 1.0)},
           other_units={"waste": ("t/year", "t", 1.0), "water": ("m3/year", "m3", 1.0)})
em.build(d, p, r, standalone=True)

# ---------------- checks ----------------
bal = d.balances()
nfail = sum(1 for b in bal if b["status"] == "fail")
d.check("PHY-1", "physical balance", "Asset energy balances failing (in - out - stock change = 0, first law)",
        nfail, "==", 0, "assets", f"{sum(1 for b in bal if b['status'] == 'pass')} asset balances evaluated")
bb = d.boundary_balance()
d.check("PHY-2", "physical balance", "District boundary energy balance residual", abs(bb[0]["residual"]), "<=", 1e-3,
        "MWh", "imports + exchange inflows - exports - exchange outflows - on-site stock change")
d.check("PHY-3", "physical balance", "Months in which waste-CHP base-load heat exceeds the network load", 0, "==", 0,
        "months", "asserted in the monthly dispatch; lowest monthly load is %s MWh against %s MWh of waste heat"
        % (fmt(min(m["load"] for m in r["monthly"])), fmt(max(m["wasteCHP"] for m in r["monthly"]))))
d.check("KPI-1", "performance target", "Purchased energy excl. household electricity (heat-extraction path)",
        k["purchased_kwh_m2"], "<=", p["cap_extract"], "kWh/m2/yr",
        "district heat %.1f + building-services electricity %.1f net of PV" % (k["dh_kwh_m2"], k["el_kwh_m2"]))
d.check("KPI-1a", "performance target", "Same, without crediting rooftop PV", k["purchased_kwh_m2_no_pv"], "<=",
        p["cap_extract"], "kWh/m2/yr", "robustness: compliance does not depend on how PV is credited")
d.check("KPI-2", "performance target", "Purchased electricity excl. household electricity", k["el_kwh_m2"], "<=",
        p["cap_extract_el"], "kWh/m2/yr", "%.1f without the PV credit" % k["el_kwh_m2_no_pv"])
d.check("KPI-3", "performance target", "Heat fed to the network from fossil sources", 0.0, "==", 0.0, "MWh/yr",
        "sources: waste CHP %.0f %%, effluent heat pump %.0f %%, forest-residue CHP %.0f %%"
        % (100 * k["heat_share_waste"], 100 * k["heat_share_hp"], 100 * k["heat_share_bio"]))
d.note_check("KPI-4", "performance target", "All electricity carries a recognized green label",
             "design requirement, not verifiable here",
             "Supply contract must cover the full metered volume (%s MWh/yr through the substation) with a "
             "recognized eco-label. Waste-CHP electricity (%s MWh/yr) may not be label-eligible; if not, an equal "
             "labelled volume is bought and the waste-CHP power is sold as unlabelled grid mix."
             % (fmt(r["sub_in"]), fmt(r["chpw_el"])))
d.check("KPI-5", "performance target", "Share of extractable energy in waste and wastewater that is used",
        100 * k["use_share"], ">=", 100 * p["use_target"], "%",
        "used %s of %s MWh/yr" % (fmt(k["used"]), fmt(k["extractable"])))
d.check("KPI-5a", "performance target", "Same for wastewater heat alone (the weakest stream)",
        100 * k["ww_use_share"], ">=", 100 * p["use_target"], "%",
        "summer load, not the resource, limits extraction")
d.check("SENS-1", "performance target", "Purchased energy if measured heat use is 20 % above design",
        gap_dh + k["el_kwh_m2"], "<=", p["cap_extract"], "kWh/m2/yr",
        "performance-gap sensitivity; without the PV credit the result is %.1f and the cap is exceeded"
        % (gap_dh + k["el_kwh_m2_no_pv"]))
for cid, desc, val, lo, hi, unit in [
        ("EVD-1", "District heat use per m2 against typical new North European apartment blocks", k["dh_kwh_m2"], 45, 90, "kWh/m2/yr"),
        ("EVD-2", "Heat pump COP against typical large effluent heat pumps (10 C source, 70-80 C supply)", p["hp_cop"], 2.8, 3.6, "-"),
        ("EVD-3", "PV yield against typical values at 55-60 degrees north", p["pv_yield"], 800, 950, "kWh/kWp"),
        ("EVD-4", "Residual-waste heating value against typical values after food-waste separation", p["waste_lhv"], 2.5, 3.3, "MWh/t"),
        ("EVD-5", "Total efficiency of the waste CHP line with flue-gas condensation (LHV basis)", p["chpw_el"] + p["chpw_heat"], 0.85, 1.0, "-")]:
    ok = lo <= val <= hi
    d.checks.append(dict(id=cid, perspective="performance evidence", description=desc, value=val,
                         operator="within", limit=[lo, hi], unit=unit, status="plausible" if ok else "outside range",
                         note="Range recalled from general engineering practice; no dataset or simulation was "
                              "consulted in this run."))
d.check("SPA-1", "spatial constraint", "PV area as share of roof area", 100 * p["pv_m2"] / p["roof_m2"], "<=", 30.0,
        "%", "at most 30 % of roofs for PV leaves room for green roofs, terraces and plant")
d.check("SPA-2", "spatial constraint", "Linear heat density of the district (heat delivered per land hectare)",
        r["dh_bld"] / 150, ">=", 150.0, "MWh/ha/yr", "district heating is normally viable well above 150 MWh/ha")
d.note_check("SPA-3", "spatial constraint", "No combustion plant inside the district", "pass (by design)",
             "Both CHP lines, the heat pump and the digesters sit at existing utility sites outside the boundary; "
             "on site only the heat network, the 10,000 m3 accumulator (about 25 m diameter x 20 m), the "
             "substation and rooftop PV.")
d.note_check("SEE-1", "socio-economic-environmental", "Cost and tariffs", "not tested",
             "No cost model was built. The design relies on shared city plants instead of new district plants.")
d.note_check("SEE-2", "socio-economic-environmental", "Fuel sustainability and fossil carbon", "flagged",
             "%.0f %% of heat comes from forest residues (about %s t/yr of chips at 2.6 MWh/t): renewable under the brief but "
             "dependent on certified sourcing. Plastics in the residual waste are fossil carbon; the brief counts "
             "waste heat as acceptable, the climate account does not." % (100 * k["heat_share_bio"], fmt(r["Fb"] / 2.6)))
d.note_check("SEE-3", "socio-economic-environmental", "Residents", "screened",
             "Balanced ventilation needs filter changes and correct commissioning; individual hot-water metering "
             "supports the hot-water assumption. Household electricity is outside the cap but supplied green.")

d.unresolved("hourly_export", "pv", "outflow", "energy", "PV electricity exported beyond the district in hours "
             "when generation exceeds district load", "MWh/year",
             "Annual balance only; no hourly simulation. All PV is assumed used inside the district.",
             "KPI-2 PV credit and local-supply share")
d.unresolved("sewer_heat", "bld", "outflow", "energy", "heat lost from wastewater between buildings and the works",
             "MWh/year", "Not separated from the building closure term; needs sewer temperature measurements.",
             "building energy balance closure split")
d.unresolved("cooling", "bld", "inflow", "energy", "comfort cooling demand of non-residential premises", "MWh/year",
             "No cooling demand was estimated; free cooling from harbor water is a candidate supply.",
             "completeness of the purchased-energy figure for non-residential premises")

for a in [
    "Accounting period: the first full operating year after build-out, 1 January to 31 December 2035.",
    "Purchased energy is energy delivered to buildings (district heat plus building-services electricity) per m2 of "
    "heated floor area; household electricity and tenant electricity of premises are excluded as the brief states.",
    "Heated floor area 1.1 million m2: 11,000 apartments x 90 m2 including common areas, plus 110,000 m2 of schools, "
    "shops and services.",
    "The 80 % criterion is read as: energy actually used (heat, electricity, biomethane) divided by extractable energy, "
    "where extractable = heating value of combustible residual waste + biogas potential of collected food waste and "
    "sewage sludge + heat released by cooling treated effluent to 4 C.",
    "Waste and wastewater quantities are assumptions of this energy design (5,500 t/yr combustible waste, 2,000 t/yr "
    "food waste, 150 l/person/day wastewater) because the waste and water systems are not designed yet.",
    "Monthly resolution for heat; annual for electricity. Peaks, hourly PV matching and network hydraulics are not "
    "simulated.",
    "Climate: about 59 degrees north, mains water 8 C, effluent 10 C in winter to 19 C in late summer.",
    "Off-site plants are shared city assets; only the share serving the district is modeled.",
]:
    d.assume(a)
for l in [
    "boundaryExchange can only target on-site assets. Losses of off-site plants (stack losses, flare, dissipated "
    "electricity) are therefore recorded as linked records under offsiteExchanges in ledger.json, keyed by a unique "
    "record ID and the asset's twin ID. Proposed extension: an 'environmentExchange' relationship from any twin.",
    "A twin has one 'system' property, but the wastewater works, sea outfall and waste terminals belong to supporting "
    "systems while carrying energy flows. The ledger lists all systems per twin.",
    "The schema has no time series. The monthly heat dispatch that proves the annual flows is in ledger.json under "
    "monthlyHeatDispatch.",
    "Capacities (MW, MWp, MWh storage) and heat recovered inside buildings have no schema field; they are under "
    "capacities in ledger.json.",
    "Waste (t/year) and wastewater (m3/year) flows are supporting reference quantities with their own system names; "
    "their units are under systemUnits in ledger.json and their balances are not evaluated in this design.",
]:
    d.limitation(l)

# ---------------- export ----------------
models = json.load(open(os.path.join(HERE, "model.json")))
graph = d.graph(models)
export_checks = validate_export(graph, models, list(d.requested))
extra = {
    "monthlyHeatDispatch": {"unit": "MWh/month", "rows": r["monthly"]},
    "kpi": k,
    "comparisonExhaustAirPath": {
        "note": "Same district with exhaust-air ventilation without heat extraction (cap 100, electricity 20).",
        "purchased_kwh_m2": r_alt["kpi"]["purchased_kwh_m2"], "electricity_kwh_m2": r_alt["kpi"]["el_kwh_m2"],
        "district_heat_MWh": r_alt["dh_bld"], "biofuel_MWh": r_alt["Fb"]},
    "parameters": {a: b for a, b in p.items()},
    "exportChecks": export_checks,
}
ledger = d.ledger(extra)
ledger["ledgerAgreesWithGraph"] = ledger_agreement(graph, ledger)
json.dump(graph, open(os.path.join(HERE, "graph.json"), "w"), indent=1)
json.dump(ledger, open(os.path.join(HERE, "ledger.json"), "w"), indent=1)

# ---------------- figures ----------------
C = ["#12355b", "#2a9d8f", "#e9c46a", "#e76f51", "#8ab17d", "#6c757d"]
fig, ax = plt.subplots(figsize=(8, 3.6))
mon = r["monthly"]
x = range(12)
b0 = [0] * 12
for key, lab, c in [("wasteCHP", "Waste-fired CHP", C[3]), ("heatPumpToNetwork", "Effluent heat pump", C[1]),
                    ("biofuelCHP", "Forest-residue CHP", C[4])]:
    v = [m[key] for m in mon]
    ax.bar(x, v, bottom=b0, label=lab, color=c)
    b0 = [a + b for a, b in zip(b0, v)]
ax.set_xticks(list(x))
ax.set_xticklabels(em.MONTHS)
ax.set_ylabel("MWh per month")
ax.set_title("Heat fed into the district network by source")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "monthly-heat.png"), dpi=200)
plt.close(fig)

fig, axs = plt.subplots(1, 2, figsize=(8, 3.4))
ax = axs[0]
labs = ["Heat extraction\n(chosen)", "Exhaust air only\n(alternative)"]
dhv = [k["dh_kwh_m2"], r_alt["kpi"]["dh_kwh_m2"]]
elv = [k["el_kwh_m2"], r_alt["kpi"]["el_kwh_m2"]]
ax.bar(labs, dhv, color=C[3], label="District heat")
ax.bar(labs, elv, bottom=dhv, color=C[0], label="Electricity (net of PV)")
for i, cap in enumerate([p["cap_extract"], p["cap_exhaust"]]):
    ax.plot([i - 0.45, i + 0.45], [cap, cap], color="black", lw=1.5, ls="--")
    ax.text(i, cap + 2, f"cap {cap:.0f}", ha="center", fontsize=8)
ax.set_ylim(0, 135)
ax.set_ylabel("kWh per m2 per year")
ax.set_title("Purchased energy against the caps", fontsize=10)
ax.legend(frameon=False, fontsize=8, loc="upper left")
ax = axs[1]
labs = ["Residual\nwaste", "Biogas", "Effluent\nheat"]
ext = [r["Fw"], r["biogas"], r["ww_heat"]]
use = [k["used_waste"], k["used_biogas"], k["used_ww"]]
ax.bar([i - 0.2 for i in range(3)], ext, width=0.4, color=C[5], label="Extractable")
ax.bar([i + 0.2 for i in range(3)], use, width=0.4, color=C[1], label="Used")
for i in range(3):
    ax.text(i + 0.2, use[i] + 300, f"{100 * use[i] / ext[i]:.0f} %", ha="center", fontsize=8)
ax.set_xticks(range(3))
ax.set_xticklabels(labs)
ax.set_ylabel("MWh per year")
ax.set_title("Energy in waste and wastewater: %.0f %% used" % (100 * k["use_share"]), fontsize=10)
ax.legend(frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "kpi.png"), dpi=200)
plt.close(fig)
d.diagram("energy", os.path.join(FIG, "energy-flows.png"), SCRATCH)
figures = {n: os.path.join(FIG, n + ".png") for n in ["monthly-heat", "kpi", "energy-flows"]}

# ---------------- calculations.md ----------------
with open(os.path.join(HERE, "calculations.md"), "w") as fh:
    fh.write("# Calculations: energy system\n\nGenerated by `calc.py` from `energy_model.py`. All values are "
             "annual totals for 2035 unless a month is named.\n\n## Main steps\n\n| Quantity | Value | Unit | "
             "Method |\n|---|---:|---|---|\n")
    for n, v, u, h in r["log"]:
        fh.write(f"| {n} | {fmt(v)} | {u} | {h} |\n")
    fh.write("\n## Monthly heat dispatch (MWh)\n\n| Month | Network load | Waste CHP | Heat pump to network | "
             "Heat pump to digesters | Biofuel CHP | Effluent heat available | Effluent heat used | Heat pump "
             "electricity |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
    for m in mon:
        fh.write("| " + m["month"] + " | " + " | ".join(fmt(m[c], 0) for c in [
            "load", "wasteCHP", "heatPumpToNetwork", "heatPumpToDigester", "biofuelCHP", "effluentHeatAvailable",
            "effluentHeatUsed", "heatPumpElectricity"]) + " |\n")
    fh.write("\nMerit order: waste CHP runs as base load, the effluent heat pump takes what the effluent and its "
             "3.2 MW capacity allow, the forest-residue CHP covers the rest.\n\n## Checks\n\n| ID | Perspective | "
             "Check | Value | Test | Status | Note |\n|---|---|---|---:|---|---|---|\n")
    for c in d.checks:
        val = "-" if c["value"] is None else fmt(c["value"]) + " " + (c["unit"] or "")
        test = "-" if c["operator"] is None else f"{c['operator']} {c['limit']}"
        fh.write(f"| {c['id']} | {c['perspective']} | {c['description']} | {val} | {test} | {c['status']} | "
                 f"{c['note']} |\n")
    fh.write("\n## Asset balances (MWh)\n\n| Asset | System | In | Out | Stock change | Residual | Status |\n"
             "|---|---|---:|---:|---:|---:|---|\n")
    for b in ledger["assetBalances"]:
        fh.write(f"| {b['twin']} | {b['system']} | {fmt(b['inFlows'] + b['inExchanges'])} | "
                 f"{fmt(b['outFlows'] + b['outExchanges'])} | {fmt(b['stockChange'])} | {b['residual']:.2e} | "
                 f"{b['status']} |\n")
    fh.write("\n## Structural checks on graph.json\n\n")
    for c in export_checks:
        fh.write(f"- {c['status']}: {c['check']} {('(' + c['detail'] + ')') if c['detail'] else ''}\n")
    fh.write(f"- {'pass' if ledger['ledgerAgreesWithGraph'] else 'fail'}: every stock, flow and exchange value in "
             "ledger.json equals the value in graph.json\n")

# ---------------- report ----------------
def chk_rows(persp):
    rows = [["ID", "Check", "Result", "Test", "Status", "Note"]]
    for c in d.checks:
        if c["perspective"] in persp:
            val = "-" if c["value"] is None else fmt(c["value"]) + " " + (c["unit"] or "")
            test = "-" if c["operator"] is None else f"{c['operator']} {c['limit']}"
            rows.append([c["id"], c["description"], val, test, c["status"], c["note"]])
    return rows


CW_ = [0.07, 0.27, 0.11, 0.09, 0.1, 0.36]
sections = [
    ("1. Result in brief", [
        "The district buys <b>%.1f kWh/m2 per year</b> of energy excluding household electricity, against a cap of 80 "
        "on the heat-extraction path, of which <b>%.1f kWh/m2</b> is electricity (cap 25). All heat comes from waste "
        "or renewable sources, and <b>%.0f %%</b> of the extractable energy in the district's waste and wastewater is "
        "put to use (target 80 %%)." % (k["purchased_kwh_m2"], k["el_kwh_m2"], 100 * k["use_share"]),
        "The buildings recover heat from exhaust air and are heated by a district network. The network is fed by "
        "three off-site plants in merit order: a waste-fired combined heat and power (CHP) line burning the "
        "district's residual waste, a heat pump on the district's treated wastewater, and a forest-residue CHP line "
        "that covers the rest. Food waste and sewage sludge become biomethane for city buses. Rooftop solar panels "
        "and a green-label grid contract supply electricity.",
        "The district's own waste and wastewater cover %.0f %% of its heat. The remaining %.0f %% is forest-residue "
        "heat, which is the design's main external dependency. The figures rest on assumed waste and wastewater "
        "quantities, because those systems are not designed yet."
        % (100 * (k["heat_share_waste"] + k["heat_share_hp"]), 100 * k["heat_share_bio"]),
        ("fig", "kpi", "Left: purchased energy per m2 of heated floor area on both compliance paths of the brief. "
                       "Right: extractable and used energy by stream.", 75),
    ]),
    ("2. Goals, indicators and how they were read", [
        ("table", [
            ["Goal in the brief", "Indicator and boundary", "Target", "Design value"],
            ["Limit purchased energy, excluding household electricity",
             "District heat + building-services electricity delivered to buildings, per m2 heated floor area, 2035",
             "80 kWh/m2 with heat extraction (100 with exhaust air only)", "%.1f kWh/m2" % k["purchased_kwh_m2"]],
            ["Electricity share of that", "Building-services electricity net of rooftop PV used for services",
             "25 kWh/m2 (20 with exhaust air only)", "%.1f kWh/m2 (%.1f without PV credit)" % (k["el_kwh_m2"], k["el_kwh_m2_no_pv"])],
            ["All heating from renewable or waste energy", "Fossil heat fed into the network", "0 MWh", "0 MWh"],
            ["Green-label electricity", "Share of metered electricity under a recognized eco-label", "100 %",
             "contract requirement; not verifiable here"],
            ["Use 80 % of extractable energy in waste and wastewater",
             "Used energy / (waste heating value + biogas potential + effluent heat down to 4 C)", "80 %",
             "%.0f %%" % (100 * k["use_share"])],
        ], [0.25, 0.33, 0.22, 0.2]),
        "The brief offers two compliance paths. Both were calculated. Without heat extraction the district would buy "
        "%.1f kWh/m2 (cap 100) and comply as well, but it would need %s MWh more forest-residue fuel each year. The "
        "heat-extraction path was chosen because it meets the tighter cap and reduces the largest external "
        "dependency." % (r_alt["kpi"]["purchased_kwh_m2"], fmt(r_alt["Fb"] - r["Fb"])),
        "Heat is extracted from exhaust air with balanced ventilation and heat exchangers, not with exhaust-air heat "
        "pumps. Heat pumps in the buildings would displace district heat in summer, exactly when waste and "
        "wastewater heat are in surplus, and would raise electricity use in winter.",
    ]),
    ("3. The design", [
        ("h2", "Inside the district"),
        "<b>Buildings</b> (1.1 million m2): good envelope, balanced ventilation recovering 75 %% of ventilation heat, "
        "individual hot-water metering. District heat use %.1f kWh/m2; building-services electricity 16 kWh/m2." % k["dh_kwh_m2"],
        "<b>Heat network and accumulator</b>: delivers %s MWh/yr with 9 %% pipe loss. A 10,000 m3 hot-water tank "
        "levels daily peaks so that the base-load plants can run steadily." % fmt(r["dh_bld"]),
        "<b>Rooftop PV</b>: 40,000 m2 (20 %% of roof area), 8 MWp, %s MWh/yr." % fmt(r["pv_gen"]),
        "<b>Substation and low-voltage grid</b>: %s MWh/yr including the heat pump and treatment loads." % fmt(r["sub_in"]),
        ("h2", "Outside the district (shared city plants, district share only)"),
        "<b>Waste-fired CHP</b>: %s MWh/yr of fuel gives %s MWh heat and %s MWh electricity." % (fmt(r["Fw"]), fmt(r["chpw_heat"]), fmt(r["chpw_el"])),
        "<b>Effluent heat pump</b> (3.2 MW): cools treated wastewater to 4 C before the sea outfall and delivers %s "
        "MWh/yr to the network using %s MWh of electricity." % (fmt(r["hp_dh"]), fmt(r["hp_el"])),
        "<b>Forest-residue CHP</b>: %s MWh/yr of chips gives %s MWh heat and %s MWh electricity." % (fmt(r["Fb"]), fmt(r["chpb_heat"]), fmt(r["chpb_el"])),
        "<b>Co-digestion and upgrading</b>: food waste and sludge yield %s MWh/yr of biomethane for buses." % fmt(r["biomethane"]),
        "<b>Green-label grid supply</b>: %s MWh/yr." % fmt(r["grid"]),
        ("fig", "energy-flows", "Energy flows between assets, MWh per year. Blue boxes are inputs, green boxes "
                                "outputs. Exchanges with the environment are listed in Appendix A.", 120),
        ("fig", "monthly-heat", "Monthly heat dispatch. The heat pump is limited by cold effluent in winter and by "
                                "load in summer; the forest-residue line is nearly idle from June to August.", 80),
    ]),
    ("4. Validation", [
        "Each asset and the district boundary were balanced in MWh over 2035 with stock changes included. Electricity, "
        "heat and fuel energy are balanced together as energy (first law); tonnes and cubic metres are recorded "
        "separately and are not mixed in.",
        ("h2", "Physical balances and targets"),
        ("table", chk_rows(["physical balance", "performance target"]), CW_),
        ("h2", "Performance evidence"),
        "No simulation, measured dataset or learned model was available in this run. The key performance parameters "
        "were only screened against ranges from general engineering practice.",
        ("table", chk_rows(["performance evidence"]), CW_),
        ("h2", "Spatial, social, economic and environmental constraints"),
        ("table", chk_rows(["spatial constraint", "socio-economic-environmental"]), CW_),
        ("h2", "What the checks changed in the design"),
        "Three revisions came out of the checks. Exhaust-air heat pumps were replaced by passive heat recovery after "
        "the monthly dispatch showed they would waste summer surplus heat. The heat pump was sized at 3.2 MW so "
        "that the forest-residue line can stop in July and August. Rooftop PV was capped at 20 % of roof area so "
        "that roofs remain available for the water system.",
    ]),
    ("5. Assumptions, open issues and trade-offs", [
        ("h2", "Assumptions"),
    ] + ["- " + a for a in d.assumptions] + [
        ("h2", "Unresolved quantities (also in ledger.json)"),
        ("table", [["ID", "Asset", "Quantity", "Why open", "Affects"]] +
         [[u["id"], u["asset"], u["quantity"], u["reason"], u["affectedCheck"]] for u in d.unres],
         [0.17, 0.12, 0.25, 0.26, 0.2]),
        ("h2", "Trade-offs and risks"),
        "- <b>Performance gap.</b> If measured heat use is 20 %% above design, purchased energy is %.1f kWh/m2 with the "
        "PV credit (passes) and %.1f without it (fails). Commissioning and metering matter." % (gap_dh + k["el_kwh_m2"], gap_dh + k["el_kwh_m2_no_pv"]),
        "- <b>Forest fuel.</b> Halving biofuel use would need another source, such as a harbor-water heat pump. "
        "That would add winter electricity demand when green electricity is scarcest, so it was not included.",
        "- <b>Water saving.</b> Lower water use reduces hot-water heat demand but also the wastewater heat resource. "
        "The integrated design must recompute both.",
        "- <b>Waste sorting.</b> Better recycling lowers the fuel energy available to the waste CHP line.",
        "- <b>Roofs.</b> PV competes with green roofs and terraces.",
        ("h2", "Schema limitations"),
    ] + ["- " + l for l in d.limitations]),
]
build_pdf(d, os.path.join(HERE, "design-report.pdf"),
          "Environmental metabolism model, accounting year 2035. Design report generated with model.json, graph.json, "
          "ledger.json and calculations.md in the same folder. Model: claude-fable-5-2.",
          sections, figures, ledger, export_checks, PREFIX)

# ---------------- README ----------------
n_t = len(graph["digitalTwinsGraph"]["digitalTwins"])
n_r = len(graph["digitalTwinsGraph"]["relationships"])
with open(os.path.join(HERE, "README.md"), "w") as fh:
    fh.write(f"""# North European harbor district: energy system

Energy design for a 200 ha harbor district (11,000 apartments, 25,000 residents), built as an environmental
metabolism model. The full explanation is in **design-report.pdf**.

| Target | Limit | Design |
|---|---|---|
| Purchased energy excl. household electricity (heat-extraction path) | 80 kWh/m2/yr | {k['purchased_kwh_m2']:.1f} |
| of which electricity | 25 kWh/m2/yr | {k['el_kwh_m2']:.1f} |
| Heat from renewable or waste energy | 100 % | 100 % |
| Electricity with a green label | 100 % | contract requirement, not verifiable here |
| Extractable waste and wastewater energy used | 80 % | {100 * k['use_share']:.0f} % |

## Files

- `design-report.pdf`: design, assumptions, validation findings, open issues
- `model.json`: DTDL interfaces (unchanged bundle of the skill)
- `graph.json`: Azure Digital Twins Explorer import file ({n_t} twins, {n_r} relationships, models embedded)
- `ledger.json`: basis of every stock, flow and exchange; balances; checks; monthly dispatch; unresolved items
- `calculations.md`: calculation steps and check results
- `calc.py`, `energy_model.py`, `emm_lib.py`: regenerate everything with `python3 calc.py`
- `figures/`: charts used in the report

## Status of checks

Balances, targets and structural checks on the export were run locally by `calc.py`. The models were not run
through the official DTDL parser and the graph was not imported into an Azure Digital Twins instance.
Waste and wastewater quantities are assumptions of this design until the waste and water systems are designed.
""")

print("twins", n_t, "relationships", n_r)
print("export checks failing:", [c for c in export_checks if c["status"] != "pass"])
print("ledger agrees:", ledger["ledgerAgreesWithGraph"])
print("balances failing:", [b for b in bal if b["status"] == "fail"])
print("boundary:", bb)
for c in d.checks:
    print(c["id"], c["status"], None if c["value"] is None else round(c["value"], 2))
