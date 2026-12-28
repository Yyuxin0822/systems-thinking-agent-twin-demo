"""Builds the integrated design: runs the four system models with their cross-links, merges shared assets into one graph,
and writes graph.json, ledger.json, results.json and README.md."""
import os
import campus as C, energy_model as E, water_model as W, food_model as F, materials_model as M
from twinlib import Design

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = ("Integrate these systems for this campus building and its site. Save this to the repo "
          "https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/integrated "
          "and do not change it later.")
PERIOD = "2025-07-01/2027-12-31: 18-month construction period (materials, t/period), then one representative operating year 2027 (energy, water, food, per year)"
WETLAND_CUTTINGS = 250.0     # kg/yr fresh reed and sedge cuttings, 1 kg/m2 (assumption)

# ---- 1. run the system models with the cross-links ---------------------------------------------------------------
w = W.compute()
f = F.compute(wetland_cuttings=WETLAND_CUTTINGS)
m = M.compute("B")
ps = w["plant_split_MWh"]
extra = {"water_potable": ps["potable"], "water_reclaim": ps["reclaim"], "water_wetland": ps["wetland"],
         "food_compost": F.ENERGY_MWH["compost"], "food_washpack": F.ENERGY_MWH["wash_pack"], "food_hoophouse": F.ENERGY_MWH["hoophouse"]}
e = E.compute(extra_loads=extra, water_plant=0.0)
e_alone = E.compute()          # the stand-alone energy design, for comparison

# ---- 2. one graph, shared assets created once ---------------------------------------------------------------------
units = {**E.UNITS, **W.UNITS, **F.UNITS, **M.UNITS}
D = Design("cb-in", C.SPACE, PERIOD, units, {"nitrogen": F.SUPPORT["nitrogen"]})
site = D.twin("site", "process", "Campus site, 0.5 ha parcel (container for on-site assets)", "Campus site 0.5 ha", "integrated")
bld = D.twin("building", "output", "Campus building, 3,400 m2 GFA on two storeys: electrical loads, water fixtures, cafe; materials built in during construction",
             "Campus building", "integrated", parent=site, note="Shared by all four systems.")
D.twin("canopy-pv", "input", f"Parking canopy, 160 m2: PV array of {e['kwp']['canopy']:.1f} kWp above, gutter to the rainwater main below",
       "Parking canopy PV & gutter", "integrated", parent=site, note="Shared by energy (generation) and water (catchment).")
D.twin("heat-pumps", "process", "Air-source heat pump plant with outdoor-air unit; its cooling-coil condensate drains to the reclaimed-water tank",
       "Heat pump plant", "integrated", parent=bld, note="Shared by energy (heating and cooling) and water (condensate).")
fi = F.populate(D, f, support=True, energy=False)
wi = W.populate(D, w, energy_supply=False, food_twins={"market_garden": fi["market_garden"], "orchard": fi["orchard"], "hoophouse": fi["hoophouse"]})
calc = "calculated in the water model: pumped volume x 0.22 kWh/m3, UV and controls 110 W"
targets = {
    "water_potable": (wi["skid"], "Potable plant electricity", "electricity for the cistern pump, potable treatment skid and UV", calc),
    "water_reclaim": (wi["reclaim"], "Reclaim plant electricity", "electricity for reclaimed-water pumps, sand filter and UV", calc),
    "water_wetland": (wi["wetland"], "Wetland dosing electricity", "electricity for wetland dosing pumps", "settled wastewater x 0.30 kWh/m3"),
    "food_compost": (fi["compost"], "Composter electricity", "electricity for the in-vessel composter drive and fan", "estimate"),
    "food_washpack": (fi["wash_pack"], "Cool store electricity", "electricity for the cool store and wash-pack station", "estimate"),
    "food_hoophouse": (fi["hoophouse"], "Hoophouse electricity", "electricity for hoophouse fans and propagation mats", "estimate"),
}
ei = E.populate(D, e, extra_targets=targets, water_plant_twin=False)
mi = M.populate(D, m, onsite_targets={"wood": (fi["market_garden"], "timber offcuts as raised-bed frames"),
                                      "concrete": (wi["garden"], "paver and block offcuts as rain-garden edging")})
# wetland cuttings to compost (food system)
D.flow(wi["wetland"], fi["compost"], "wetland_cuttings", "reed and sedge cuttings from the treatment wetland", "Wetland cuttings", WETLAND_CUTTINGS, F.FU, F.SYS,
       basis="assumption", method="1 kg fresh mass per m2 of wetland per year", timeBasis="total over the operating year")
D.exchange(wi["wetland"], "assim-wetland", "inflow", "wetland: plant mass cut each year (net assimilation)", "Net plant growth", WETLAND_CUTTINGS, F.FU, F.SYS,
           basis="closure", method="equals cuttings removed", timeBasis="total over the operating year")
for k in D.kpis:
    if k["id"] == "F4":
        k["num"].append(f"{D.K}_f_wetland_cuttings")
P = D.P
D.notes = dict(openBalances=[[f"{P}-compost", "nitrogen"], [f"{P}-market-garden", "nitrogen"], [f"{P}-hoophouse", "nitrogen"], [f"{P}-wash-pack", "nitrogen"]],
               sharedAssets={f"{P}-building": "energy, water, food, materials", f"{P}-canopy-pv": "energy, water", f"{P}-heat-pumps": "energy, water",
                             f"{P}-wetland": "water, energy, food", f"{P}-market-garden": "food, water, materials", f"{P}-rain-garden": "water, materials",
                             f"{P}-compost": "food, energy", f"{P}-hoophouse": "food, water, energy", f"{P}-wash-pack": "food, energy",
                             f"{P}-potable-skid": "water, energy", f"{P}-reclaim-plant": "water, energy", f"{P}-orchard": "food, water"},
               periods="Stocks and flows of energy, water and food refer to the operating year 2027. Stocks and flows of materials refer to the construction period 2025-07-01/2026-12-31. Each ledger record states its own time basis.")
D.assumptions = [
    "'These systems' are the energy, water, food and materials designs in the sibling folders; 'this campus building' is the 3,400 m2 building on a 0.5 ha site in a humid subtropical climate from prompt 1.",
    "All assumptions of the four designs carry over unchanged (campus.py and the four model files). The land budget is unchanged: " + "; ".join(f"{k} {v:.0f}" for k, v in C.LAND.items()) + " m2.",
    "One boundary covers two phases: construction (materials) and one operating year (energy, water, food). Materials flows are totals over 18 months; the others are annual.",
    "Integration changes: (1) the 4 MWh water-plant allowance in the energy design is replaced by the modelled loads of the water and food assets; (2) irrigation is delivered to each food asset; (3) wetland cuttings (250 kg/yr, assumption) go to the compost yard; (4) timber and paver offcuts reused on site are built into the market garden and rain garden.",
    "Shared assets appear once: the building, the parking canopy (PV and rain catchment), the heat pump plant (energy and condensate), the wetland, the food assets.",
]
D.limitations = [
    "StockRecord has no 'system' field: each stock's system is recorded in ledger.json. This matters here because several twins hold stocks of more than one system.",
    "A twin has one 'system' string: twins shared by several systems are labelled 'integrated', and ledger.json (notes.sharedAssets) lists the systems each serves.",
    "The boundary has one 'period' string: it names both phases, and each ledger record states which phase its quantity belongs to.",
    "Materials flows are totals over 18 months ('t/period'), not annual rates.",
    "Land area is neither a stock nor a flow in this schema: areas are in twin names, ledger.json and results.json.",
    "Daily minima and unmet demand cannot be stored in a stock record; they are in results.json.",
    "boundaryExchange cannot attach to off-site twins: products leaving off-site recyclers are recorded as unresolved.",
]

# ---- 3. combined checks --------------------------------------------------------------------------------------------
stress_e = {n: round(E.compute(extra_loads=extra, water_plant=0.0, pv_scale=pv, load_scale=ld)["ratio"], 4) for n, pv, ld in
            (("year 25 and P90", 0.93 * 0.882, 1.0), ("year 25, P90 and loads +10 %", 0.93 * 0.882, 1.1))}
dry = W.compute(rain_scale=0.6, dry=(212, 60))
fy = F.compute(yield_scale=0.6, orchard_scale=1 / 6, wetland_cuttings=WETLAND_CUTTINGS)
stress_m = M.compute("B", 1.5, 0.65)["diversion"]
en_flows_to = lambda tw: sum(v["value"] for v in D.led_flow.values() if v["system"] == "energy" and v["target"] == tw)
cross_e = sum(extra.values())
irr_sum = sum(v["irr"] for v in w["food_split"].values())
critical_kw = (ps["potable"] + ps["reclaim"] + ps["wetland"] + F.ENERGY_MWH["wash_pack"]) * 1000 / 8760 + 3.0
food_land_key = "food-growing land (beds, orchard, hoophouse, compost, wash-pack)"
checks = [
    dict(id="I1", ok=abs(sum(C.LAND.values()) - C.SITE_M2) < 1e-6 and C.LAND[food_land_key] == f["land_m2"] and C.LAND["treatment wetland"] == W.WETLAND["area"]
         and C.LAND["bioretention rain garden and infiltration"] == W.GARDEN["area"], text="land budget sums to 5,000 m2 and the food land (630), wetland (250) and rain garden (300) match the areas used in the models", kind="spatial"),
    dict(id="I2", ok=E.PV["roof_field_m2"] <= 0.70 * C.FOOTPRINT_M2 and W.CATCH["roof"] == C.FOOTPRINT_M2, text=f"one roof serves two systems: PV field {E.PV['roof_field_m2']:.0f} m2 (within 70 %) on the same 1,700 m2 that is the rain catchment; no ground area is used by PV", kind="spatial"),
    dict(id="I3", ok=abs(sum(en_flows_to(t[0]) for t in targets.values()) - cross_e) < 1e-5 and not any(v["system"] == "energy" and v["source"] != ei["switchboard"] and v["target"] in [t[0] for t in targets.values()] for v in D.led_flow.values()),
         text=f"electricity for water and food assets is counted once, as energy-system flows from the switchboard ({cross_e:.2f} MWh/yr replacing the 4 MWh allowance)", kind="double counting"),
    dict(id="I4", ok=abs(irr_sum - w["irrigation"]) < 1e-6, text=f"irrigation is counted once: the {w['irrigation']:.0f} m3/yr leaving the reclaimed-water tank equals the sum delivered to the three food assets", kind="double counting"),
    dict(id="I5", ok=stress_e["year 25 and P90"] >= 1.05, text=f"energy robustness after integration: year 25 of a poor solar year gives {stress_e['year 25 and P90']:.3f}", kind="sensitivity"),
    dict(id="I6", ok=stress_e["year 25, P90 and loads +10 %"] >= 1.05, text=f"energy robustness after integration: year 25, poor solar year and loads +10 % gives {stress_e['year 25, P90 and loads +10 %']:.3f}", kind="sensitivity"),
    dict(id="I7", ok=w["unmet"] < 1e-9, text=f"water: no unmet demand on any day of the normal year (lowest cistern level {w['min_cistern']:.0f} m3)", kind="operation"),
    dict(id="I8", ok=dry["unmet"] < 1e-9, text=f"water stress: dry year (60 % rain) with 60 rainless days, unmet {dry['unmet']:.1f} m3 (lowest cistern level {dry['min_cistern']:.0f} m3)", kind="sensitivity"),
    dict(id="I9", ok=w["storm"]["inflow_m3"] <= w["storm"]["capacity_m3"], text=f"rain garden holds the 10-year, 24-hour storm from roof and canopy ({w['storm']['inflow_m3']:.0f} of {w['storm']['capacity_m3']:.0f} m3)", kind="spatial"),
    dict(id="I10", ok=f["land_share"] >= 0.10, text=f"food: {f['land_m2']:.0f} m2 = {f['land_share']:.1%} of the site reserved for growing food (own target: at least 10 %)", kind="goal, own target"),
    dict(id="I11", ok=fy["produce_share"] >= 0.25, text=f"food, first-year case: share of cafe produce grown on site is {fy['produce_share']:.1%} against the 25 % own target", kind="sensitivity"),
    dict(id="I12", ok=stress_m >= 0.92, text=f"materials stress: recycler residues 50 % higher and mixed-waste plant at 65 % recovery gives {stress_m:.1%} against 92 %", kind="sensitivity"),
    dict(id="I14", ok={v["target"] for v in D.led_flow.values() if v["source"] == f"{P}-fire-main"} == {f"{P}-fire-system"}, text="water: the municipal main feeds only the fire sprinkler system", kind="goal"),
    dict(id="I13", ok=f["compost_close"] >= 0 and all(v["perc"] >= 0 for v in w["food_split"].values()) and w["gar_infiltration"] >= 0, text="closure terms (percolation, infiltration, plant growth) and the compost stock are non-negative", kind="balance"),
]
results = dict(
    requestedSystems=list(units), design="campus-building/integrated",
    summary=dict(
        energy=dict(pv_kwp=sum(e["kwp"].values()), generation_MWh=e["ac"], use_MWh=e["use"], ratio=e["ratio"], ratio_standalone_design=e_alone["ratio"],
                    grid_import_MWh=e["imp"], grid_export_MWh=e["exp"], self_sufficiency=e["self_sufficiency"], water_and_food_loads_MWh=cross_e,
                    critical_load_kw=critical_kw, hours_on_battery_reserve=E.BESS["kwh"] * E.BESS["min_soc"] * E.BESS["eta_d"] / critical_kw),
        water=dict(demand_m3=w["demand"], delivered_m3=w["delivered"], unmet_m3=w["unmet"], municipal_non_fire_m3=0.0, fire_test_m3=W.FIRE["test"],
                   rain_collected_m3=w["to_cistern"], infiltrated_m3=w["gar_infiltration"] + sum(v["perc"] for v in w["food_split"].values()), plant_MWh=w["plant_MWh"]),
        food=dict(land_m2=f["land_m2"], land_share=f["land_share"], harvest_kg=f["harvest_total"], produce_share=f["produce_share"], first_year_produce_share=fy["produce_share"],
                  compost_made_over_spread=f["finished"] / sum(f["application"].values()), irrigation_m3=w["irrigation"], energy_MWh=f["energy_MWh"]),
        materials=dict(waste_t=m["total"], landfill_t=m["landfill"], diversion=m["diversion"], stress_diversion=stress_m, onsite_reuse_t=m["onsite_reuse"])),
    annual_load_MWh=e["annual_load"], extra_loads_MWh=extra, irrigation_split_m3={k: v["irr"] for k, v in w["food_split"].items()},
    energy_stress=stress_e, land_budget_m2=C.LAND,
    crossSystemExchanges=[
        dict(frm="energy", to="water", what="electricity to potable skid, reclaimed-water plant and wetland dosing", value=round(w["plant_MWh"], 3), unit="MWh/year"),
        dict(frm="energy", to="food", what="electricity to composter, cool store and hoophouse", value=f["energy_MWh"], unit="MWh/year"),
        dict(frm="energy", to="water", what="cooling-coil condensate from the heat pump plant to the reclaimed-water tank", value=w["condensate"], unit="m3/year"),
        dict(frm="water", to="food", what="reclaimed water for drip irrigation", value=round(w["irrigation"], 2), unit="m3/year"),
        dict(frm="water", to="food", what="wetland cuttings to the compost yard", value=WETLAND_CUTTINGS, unit="kg/year"),
        dict(frm="food", to="water", what="potable and flush water used by the cafe is inside the building demand; scraps go to compost, not to drain", value=0.0, unit="no separate flow"),
        dict(frm="materials", to="food", what="timber offcuts built into raised-bed frames", value=m["routes"]["wood"]["onsite"], unit="t/period"),
        dict(frm="materials", to="water", what="paver and block offcuts built into rain-garden edging", value=m["routes"]["concrete"]["onsite"], unit="t/period"),
        dict(frm="energy/water", to="shared", what="roof carries the PV field and is the rain catchment; the canopy carries PV and a gutter", value=1860.0, unit="m2"),
    ],
    modelChecks=[dict(id=c["id"], text=c["text"], kind=c["kind"], **{"pass": bool(c["ok"])}) for c in checks],
    untested=[
        "Everything listed as untested in the four single-system READMEs still applies (no building energy simulation, synthetic weather, assumed yields, plan-stage waste tonnages, permits).",
        "Interactions not modelled: PV yield gain or loss from roof wetting, shading of food beds by the building, nutrient return from the wetland, embodied carbon of the water and energy assets, operating waste of the building.",
        "Combined cost, staffing and governance of the four systems were not estimated.",
        "No official DTDL parser validation and no import into Azure Digital Twins was performed.",
    ])
header = dict(design="campus-building/integrated", prompt=PROMPT, model=C.MODEL_NAME, date=C.RUN_DATE,
              scopedQuery="SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-in-')")
D.export(HERE, header, results)

x = results["crossSystemExchanges"]
xrow = "\n".join(f"| {i['frm']} → {i['to']} | {i['what']} | {i['value']:,.2f} {i['unit']} |" for i in x if i["unit"] != "no separate flow")
land = "\n".join(f"| {k} | {v:.0f} |" for k, v in C.LAND.items())
nt = sum(1 for t in D.twins.values())
open(os.path.join(HERE, "README.md"), "w").write(f"""# Campus building: integrated energy, water, food and materials systems

**Prompt (exact):** {PROMPT}

**Model:** {C.MODEL_NAME}  
**Date:** {C.RUN_DATE}  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

The four systems fit on the 0.5 ha site together, and the three numeric goals still hold after their loads on each other are counted.

| System | Goal | Integrated result | Met? |
|---|---|---|---|
| Energy | Generate ≥ 105 % of annual energy use on site | **{e['ratio']:.1%}** ({e['ac']:.1f} MWh generated, {e['use']:.1f} MWh used) | Yes |
| Water | 100 % of annual demand without municipal supply, except fire | **{w['delivered'] / w['demand']:.0%}** of {w['demand']:,.0f} m³; municipal water only for fire tests ({W.FIRE['test']:.0f} m³) | Yes |
| Food | Reserve land on site for growing food | **{f['land_m2']:.0f} m² ({f['land_share']:.1%} of site)**; {f['produce_share']:.0%} of café produce in a mature year | Yes (own targets, except first year) |
| Materials | Divert ≥ 92 % of construction waste from landfill | **{m['diversion']:.1%}** of {m['total']:.0f} t | Yes, with a thin margin |

**Two checks fail**, both stress cases I set myself, carried over from the single-system designs and not hidden:
- Food, first year: {fy['produce_share']:.0%} of café produce against my 25 % target (trees not yet bearing).
- Materials: {stress_m:.1%} diversion if recyclers and the mixed-waste plant perform worse than assumed.

Four nitrogen balances are declared incomplete. All other balances close.

## What integration changed

| Item | Single-system design | Integrated |
|---|---|---|
| Energy use | {e_alone['use']:.1f} MWh/yr with a 4 MWh water-plant allowance | {e['use']:.1f} MWh/yr with modelled water loads ({w['plant_MWh']:.1f} MWh) and food loads ({f['energy_MWh']:.1f} MWh) |
| Generation ÷ use | {e_alone['ratio']:.1%} | {e['ratio']:.1%} |
| Same, year 25, poor solar year, loads +10 % | 108.5 % | {stress_e['year 25, P90 and loads +10 %']:.1%} |
| Irrigation | one flow to "food beds" | three flows, to market garden, orchard and hoophouse, with each asset's rain, evapotranspiration and percolation |
| Compost feedstock | {F.compute()['compost_in']:,.0f} kg/yr | {f['compost_in']:,.0f} kg/yr with wetland cuttings; compost made ÷ spread {f['finished'] / sum(f['application'].values()):.2f} |
| Waste reused on site | 4.0 t to "grounds works" | 2.5 t timber into raised-bed frames, 1.5 t pavers into rain-garden edging |
| PV array, cistern, wetland, food land | — | unchanged; no resizing was needed |

The integrated graph has {nt} asset twins. Shared assets appear once: the building (all four systems), the parking canopy (PV and rain catchment), the heat pump plant (heating, cooling and condensate), the wetland (water, electricity, cuttings) and the food assets (food, water, electricity, reused timber).

## Exchanges between systems

| From → to | What | Amount |
|---|---|---|
{xrow}

Each exchange is recorded once in `graph.json`, in the system whose unit it is measured in. `checks.txt` (I3, I4) confirms electricity and irrigation are not double-counted.

## Competing demands and trade-offs

- **Roof:** PV and rain capture share the roof without conflict. A planted roof was not used because it would cut both PV area and clean run-off.
- **Land:** the 3,300 m² of open ground is split between parking, paths, food (630), wetland (250), rain garden (300) and planting (1,020). Food is the system that would gain most from more land. I kept the budget fixed: passing the first-year food case would need about 215 m² more beds, taken from planting, which also supplies the compost with leaves.
- **Water:** only {(w['cis_to_skid'] + w['cis_to_reclaim']) / w['to_cistern']:.0%} of collected rain is used, so water does not limit food growing. The wetland costs land and a permit but halves the draw on rain and feeds irrigation in dry spells.
- **Energy:** the surplus ({e['exp'] - e['imp']:.0f} MWh/yr net export) absorbs the water and food loads easily. January still needs grid import. The battery's 40 kWh reserve runs the water plant, cool store and 3 kW of emergency loads for about {E.BESS['kwh'] * E.BESS['min_soc'] * E.BESS['eta_d'] / critical_kw:.0f} hours.
- **Materials:** the wetland and rain-garden gravel add about 875 t of material, far more than the waste they help avoid. Embodied carbon was not estimated, so this trade-off is open.
- **People:** the design needs a water-system operator, a part-time garden coordinator (about {f['labour_h']:.0f} h/yr) and, during construction, a waste steward. Costs were not estimated.

## Boundary and period

One boundary, the 0.5 ha parcel, with two phases: construction (2025-07-01 to 2026-12-31) for materials, and the operating year 2027 for energy, water and food. `boundarySystemDefinition` has four entries: energy (MWh/year, MWh), water (m³/year, m³), food (kg/year, kg), materials (t/period, t). Nitrogen is a supporting system, listed under `systemUnits` in `ledger.json`.

Land budget:

| Use | m² |
|---|---|
{land}

## Assumptions

{chr(10).join('- ' + a for a in D.assumptions)}

## Validation

- **Balances:** every on-site asset closes in every requested system, and so does the boundary for energy, water, food and materials (`checks.txt`, section C).
- **Incomplete:** nitrogen (losses, fixation and soil stock not modelled). Unresolved quantities are listed in `ledger.json`: gross building heat gains and losses, fire-event water, storm overflow, paving and landscape hydrology, excavated soil, products leaving recyclers, embodied carbon, landscape biomass.
- **Goals:** recomputed by `check.py` from the values in `graph.json`, not from the build script.
- **Not tested:** {' '.join(results['untested'])}

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file: one boundary, all assets, populated stocks and flows of four systems |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; shared assets; unresolved items; KPI definitions |
| `results.json` | Combined results, cross-system exchanges, stress cases |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `energy_model.py`, `water_model.py`, `food_model.py`, `materials_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py; python3 check.py` (`check.py` exits 1 because of the two failed stress checks). The four model files are copies of the single-system ones with the integration switches described at the top of each file. |

Import: `graph.json` carries the model definitions. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-in-`, so this graph can sit beside the four single-system graphs; scoped query: `{header['scopedQuery']}`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.

## Sources

- [Raleigh-Durham monthly precipitation and temperature](https://www.weatherandclimate.eu/climate/KRDU)
- [NC State Extension, Water Requirements of North Carolina Turfgrasses (reference evapotranspiration, Raleigh area)](https://content.ces.ncsu.edu/water-requirements-of-north-carolina-turfgrasses)
""")
print("built", e["ratio"], w["delivered"] / w["demand"], f["land_share"], m["diversion"])
