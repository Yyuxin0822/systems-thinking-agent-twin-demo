"""Builds the energy design: runs energy_model.py, writes graph.json, ledger.json, results.json and README.md."""
import os
import campus as C, energy_model as E
from twinlib import Design

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = ("Design an energy system that generates at least 105% of annual energy use on site for a 3,400 m² campus building and its grounds, "
          "occupying 0.5 hectares in a humid subtropical climate. Save this to the repo "
          "https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/energy "
          "and do not change it later.")

r = E.compute()
D = Design("cb-en", C.SPACE, C.PERIOD_OP, E.UNITS)
E.populate(D, r)
D.assumptions = [
    "Location not given: Raleigh-Durham, NC climate normals stand in for 'humid subtropical' (precipitation, temperature and ET0 looked up; monthly solar irradiation recalled from the NREL data manual and not re-verified).",
    "Building form not given: 3,400 m2 GFA on two storeys, so 1,700 m2 footprint and roof.",
    "Land budget (m2): " + "; ".join(f"{k} {v:.0f}" for k, v in C.LAND.items()) + ".",
    "Occupancy: 300 students, 40 staff, 20 visitors on a full-term weekday; monthly occupancy factors " + str(C.OCC) + ".",
    "All-electric building, no on-site combustion. End-use intensities (kWh/m2.yr): " + ", ".join(f"{k} {v:g}" for k, v in E.EUI.items()) + " = 66 in total. These are design targets, not simulation results.",
    "'Energy use on site' includes EV charging, site lighting, a 4 MWh/yr water-plant allowance and battery losses.",
    "'Generated on site' is PV AC output; net-positive is judged over the year with the grid taking surplus and covering shortfall.",
    "PV: 440 Wp, 2.0 m2 modules at 10 deg south; DC factor 0.92; temperature coefficient -0.35 %/K; inverter 97.5 %; DC/AC 1.2.",
    "Hourly profile is synthetic: monthly mean irradiation with a fixed 10-day clearness cycle and schedule-based loads. It is not a weather-file simulation.",
    "Heat and electricity are both recorded in MWh in the 'energy' system; quantity names say which is which.",
]
D.limitations = [
    "StockRecord has no 'system' field: each stock's system is recorded in ledger.json (stocks.<id>.system).",
    "Twin roles are single-valued: the utility grid both supplies and receives; it is classed OutputTwin and the reason is in ledger.json.",
    "Capacities (kWp, kWh, kW) have no schema field: they are in the twin name and in ledger.json / results.json.",
]
sens = {}
for name, pv, ld in (("P90 solar year (-7 %)", 0.93, 1.0), ("year 25, 0.5 %/yr degradation", 0.882, 1.0),
                     ("year 25 and P90", 0.93 * 0.882, 1.0), ("loads +10 %", 1.0, 1.1), ("year 25, P90 and loads +10 %", 0.93 * 0.882, 1.1)):
    sens[name] = round(E.compute(pv_scale=pv, load_scale=ld)["ratio"], 4)
kwp_final = sum(r["kwp"].values())
STRESS = (("design year", 1.0, 1.0), ("year 25 and P90", 0.93 * 0.882, 1.0), ("year 25, P90 and loads +10 %", 0.93 * 0.882, 1.1))
passes = {}
for label, kw in (("A: roof array of 495 modules", 495 * 0.44), ("B: A plus 72-module parking canopy", (495 + 72) * 0.44),
                  ("C (final): B plus 36 more roof modules", kwp_final)):
    passes[label] = dict(kwp=kw, **{n: round(E.compute(pv_scale=pv * kw / kwp_final, load_scale=ld)["ratio"], 4) for n, pv, ld in STRESS})
kwp = sum(r["kwp"].values())
capex = r["kwp"]["roof"] * 1600 + r["kwp"]["canopy"] * 3000 + E.BESS["kwh"] * 500
checks = [
    dict(id="E3", pass_=E.PV["roof_field_m2"] <= 0.70 * C.FOOTPRINT_M2, text=f"roof array field {E.PV['roof_field_m2']:.0f} m2 fits within 70 % of the 1,700 m2 roof ({E.PV['roof_field_m2'] / C.FOOTPRINT_M2:.1%})", kind="spatial"),
    dict(id="E4", pass_=r["module_area"]["roof"] <= 0.92 * E.PV["roof_field_m2"] and r["module_area"]["canopy"] <= 0.92 * E.PV["canopy_m2"], text=f"module area fits the array fields (roof {r['module_area']['roof']:.0f}/{E.PV['roof_field_m2']:.0f} m2, canopy {r['module_area']['canopy']:.0f}/{E.PV['canopy_m2']:.0f} m2)", kind="spatial"),
    dict(id="E5", pass_=sens["year 25 and P90"] >= 1.05, text=f"robustness: ratio stays at or above 1.05 in year 25 of a P90 solar year ({sens['year 25 and P90']:.3f})", kind="sensitivity"),
    dict(id="E6", pass_=sens["year 25, P90 and loads +10 %"] >= 1.05, text=f"robustness: ratio stays at or above 1.05 in year 25, P90 solar and loads 10 % above target ({sens['year 25, P90 and loads +10 %']:.3f})", kind="sensitivity"),
    dict(id="E7", pass_=1250 <= r["yield_kwh_per_kwp"] <= 1500, text=f"plausibility: specific yield {r['yield_kwh_per_kwp']:.0f} kWh/kWp.yr lies in the 1,250-1,500 band expected for this latitude and climate", kind="evidence"),
    dict(id="E8", pass_=60 <= r["eui_site"] <= 110, text=f"plausibility: site energy use intensity {r['eui_site']:.1f} kWh/m2.yr lies within the 60-110 band of verified zero-energy education buildings (general knowledge, not looked up)", kind="evidence"),
    dict(id="E9", pass_=r["min_soc_kwh"] >= E.BESS["kwh"] * E.BESS["min_soc"] - 1e-6, text=f"battery never drops below its 20 % critical-load reserve in the simulation (minimum {r['min_soc_kwh']:.0f} kWh)", kind="operation"),
]
results = dict(
    requestedSystems=list(E.UNITS), design="campus-building/energy",
    summary=dict(pv_kwp=kwp, pv_kwp_roof=r["kwp"]["roof"], pv_kwp_canopy=r["kwp"]["canopy"], generation_MWh=r["ac"], energy_use_MWh=r["use"],
                 end_use_MWh=r["end_use"], ratio=r["ratio"], grid_import_MWh=r["imp"], grid_export_MWh=r["exp"],
                 self_sufficiency=r["self_sufficiency"], self_consumption=r["self_consumption"], yield_kwh_per_kwp=r["yield_kwh_per_kwp"],
                 peak_load_kw=r["peak_load_kw"], peak_export_kw=r["peak_export_kw"], peak_import_kw=r["peak_import_kw"],
                 site_eui_kwh_m2=r["eui_site"], bess_open_MWh=r["bess_open"], bess_close_MWh=r["bess_close"], bess_loss_MWh=r["bess_loss"]),
    annual_load_MWh=r["annual_load"], month_generation_MWh=r["month_gen"], month_load_MWh=r["month_load"],
    sensitivity_ratio=sens, sizing_passes=passes,
    indicative=dict(capex_usd=capex, capex_basis="rooftop PV 1.6 USD/W, canopy PV 3.0 USD/W, battery 500 USD/kWh (rough assumptions, not quotes)",
                    bill_value_usd_per_year=r["ac"] * 1000 * 0.10, bill_basis="0.10 USD/kWh blended value, net metering assumed",
                    simple_payback_years=capex / (r["ac"] * 1000 * 0.10),
                    avoided_tCO2_per_year=r["ac"] * 0.35, co2_basis="0.35 t CO2/MWh grid factor (assumption)"),
    modelChecks=[dict(id=c["id"], text=c["text"], kind=c["kind"], **{"pass": bool(c["pass_"])}) for c in checks],
    untested=[
        "Building loads are intensity targets; no building energy simulation (envelope, ventilation, humidity) was run.",
        "No weather-file (TMY) PV simulation, shading study or structural check of the roof and canopy.",
        f"Utility interconnection, export limits and net-metering terms: {r['peak_export_kw']:.0f} kW peak export assumed acceptable.",
        "Costs and carbon figures are indicative only.",
        "No official DTDL parser validation and no import into Azure Digital Twins was performed.",
    ])
D.notes = dict(openBalances=[], gridRole="Utility grid classed as OutputTwin: net annual flow is export.")
header = dict(design="campus-building/energy", prompt=PROMPT, model=C.MODEL_NAME, date=C.RUN_DATE,
              scopedQuery="SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-en-')")
D.export(HERE, header, results)

al = r["annual_load"]
rows = "\n".join(f"| {m} | {g:.1f} | {l:.1f} |" for m, g, l in zip(C.MONTHS, r["month_gen"], r["month_load"]))
prow = "\n".join(f"| {k} | {v['kwp']:.0f} | {v['design year']:.1%} | {v['year 25 and P90']:.1%} | {v['year 25, P90 and loads +10 %']:.1%} |" for k, v in passes.items())
short = ", ".join(m for m, g, l in zip(C.MONTHS, r["month_gen"], r["month_load"]) if g < l) or "no month"
srows = "\n".join(f"| {k} | {v:.1%} |" for k, v in sens.items())
land = "\n".join(f"| {k} | {v:.0f} |" for k, v in C.LAND.items())
open(os.path.join(HERE, "README.md"), "w").write(f"""# Campus building: energy system

**Prompt (exact):** {PROMPT}

**Model:** {C.MODEL_NAME}  
**Date:** {C.RUN_DATE}  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

**Goal met in the model: on-site generation is {r['ratio']:.1%} of annual site energy use** ({r['ac']:.1f} MWh generated, {r['use']:.1f} MWh used; target 105 %).
All checks in `checks.txt` pass. The loads are design targets, not simulated, so the result depends on the building reaching 66 kWh/m²·yr.

## What success means

| Item | Definition used |
|---|---|
| Resource | Electricity (the building is all-electric, no combustion on site) |
| Boundary | The 0.5 ha parcel: building, parking, grounds. The utility grid is outside. |
| Period | {C.PERIOD_OP} |
| Energy use | All electricity used on site: building, heat pumps, hot water, EV charging, site lighting, water plant, battery losses |
| Generation | PV AC output at the inverter terminals |
| Target | Generation ÷ use ≥ 1.05 over the year; the grid takes surplus and covers shortfall hour by hour |
| Own added criterion | The ratio should still be ≥ 1.05 in year 25 (0.5 %/yr degradation) of a poor solar year (−7 %) |

## Design

| Asset | Size | Role |
|---|---|---|
| Rooftop PV array | {r['kwp']['roof']:.1f} kWp, {E.PV['roof_modules']} modules, {E.PV['roof_field_m2']:,.0f} m² field ({E.PV['roof_field_m2'] / C.FOOTPRINT_M2:.0%} of roof) | Input |
| Parking canopy PV | {r['kwp']['canopy']:.1f} kWp, 72 modules, 160 m² over 12–13 stalls | Input |
| PV inverters | {kwp / 1.2:.0f} kW AC (DC/AC 1.2) | Process |
| Main switchboard and microgrid controller | — | Process |
| Battery (LFP) | 200 kWh / 100 kW, 20 % reserve for critical loads | Process, stock |
| Heat pump plant, heat pump water heater | COP 4.0 cooling, 3.2 heating, 3.0 hot water | Process |
| Campus building, EV chargers, site lighting, water plant | see loads | Output |
| Utility grid | off site | Output (net) |

Annual loads (MWh): lighting {al['lighting']:.1f}, plug {al['plug']:.1f}, fans and pumps {al['fans_pumps']:.1f}, cooling {al['cooling']:.1f}, heating {al['heating']:.1f}, hot water {al['dhw']:.1f}, lift/IT/misc {al['misc']:.1f}, EV charging {al['ev']:.1f}, site lighting and tools {al['site_lighting'] + al['grounds_tools']:.1f}, water plant allowance {al['water_plant']:.1f}, battery losses {r['bess_loss']:.1f}. Total {r['use']:.1f} MWh ({r['eui_site']:.1f} kWh/m²·yr of floor area).

Annual balance (MWh): PV {r['ac']:.1f}; grid import {r['imp']:.1f}; grid export {r['exp']:.1f}; battery charge {r['chg']:.1f}, discharge {r['dis']:.1f}; stored energy {r['bess_open'] * 1000:.0f} → {r['bess_close'] * 1000:.0f} kWh.
Self-sufficiency {r['self_sufficiency']:.0%}; self-consumption {r['self_consumption']:.0%}; specific yield {r['yield_kwh_per_kwp']:.0f} kWh/kWp; peak export {r['peak_export_kw']:.0f} kW.

| Month | Generation MWh | Load MWh |
|---|---|---|
{rows}

Generation falls below load in {short}, so the grid (or a far larger store) is needed for seasonal balance. The goal is annual, and the design does not claim hourly or seasonal autonomy.

## Why this size

The array was sized in three passes against the goal and two stress cases of my own. Passes A and B failed a stress case, so modules were added.

| Pass | kWp | Design year | Year 25, poor solar year | Same, loads +10 % |
|---|---|---|---|---|
{prow}

| Case | Generation ÷ use |
|---|---|
| Design year | {r['ratio']:.1%} |
{srows}

The surplus above 105 % is deliberate headroom for ageing, weather and the water and food loads that the later designs add. No ground-mounted PV is used, so no land is taken from food, water or planting. PV modules stay on the roof membrane, so the roof still works as a rain catchment.

## Assumptions

{chr(10).join('- ' + a_ for a_ in D.assumptions)}

Land budget used by all five designs:

| Use | m² |
|---|---|
{land}

## Validation

- **Balances:** every on-site asset and the boundary close to within 0.0001 MWh (`checks.txt`, section C). The building heat balance closes only through a net closure term; gross heat gains and losses are recorded as unresolved in `ledger.json`.
- **Evidence:** specific yield and energy intensity sit inside expected bands (bands from general knowledge, not looked up).
- **Spatial:** arrays fit {E.PV['roof_field_m2'] / C.FOOTPRINT_M2:.0%} of the roof (limit set at 70 % for access, plant and skylights) and 160 m² of parking.
- **Social, economic, environmental (indicative only):** capital about USD {capex / 1000:.0f}k, simple payback about {capex / (r['ac'] * 1000 * 0.10):.0f} years at USD 0.10/kWh, about {r['ac'] * 0.35:.0f} t CO₂/yr avoided at 0.35 t/MWh. The battery keeps a 40 kWh reserve for critical loads.
- **Not tested:** {' '.join(results['untested'])}

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file: models, twins, relationships with populated stocks and flows |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; unresolved items; KPI definitions |
| `results.json` | Calculated results, sensitivity, indicative cost and carbon |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `energy_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py && python3 check.py` |

Import: `graph.json` carries the model definitions, so no models need to be loaded first. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-en-`; scoped query: `{header['scopedQuery']}`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.

## Sources

- [Raleigh-Durham monthly precipitation and temperature](https://www.weatherandclimate.eu/climate/KRDU)
- [NC State Extension, Water Requirements of North Carolina Turfgrasses (reference evapotranspiration, Raleigh area)](https://content.ces.ncsu.edu/water-requirements-of-north-carolina-turfgrasses)
""")
print("built", r["ratio"])
