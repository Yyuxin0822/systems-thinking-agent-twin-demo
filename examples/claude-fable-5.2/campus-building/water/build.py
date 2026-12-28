"""Builds the water design: runs water_model.py, writes graph.json, ledger.json, results.json and README.md."""
import os
import campus as C, water_model as W
from twinlib import Design

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = ("Design a water system that meets 100% of annual water demand without municipal supply, except for fire suppression, for this campus building and its grounds. "
          "Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/water "
          "and do not change it later.")

r = W.compute()
D = Design("cb-wa", C.SPACE, C.PERIOD_OP, W.UNITS, W.SUPPORT)
ids = W.populate(D, r)
D.assumptions = [
    "'This campus building' is the 3,400 m2 building on a 0.5 ha site in a humid subtropical climate from prompt 1. Site, climate, land budget and occupancy assumptions are the same as in ../energy (campus.py).",
    "Climate: Raleigh-Durham, NC normals, 1,172 mm rain and 1,169 mm reference evapotranspiration per year. Daily rain is a synthetic pattern that keeps the monthly totals (7-11 wet days a month); it is not a measured daily record.",
    "Demand per person-day (litres): students 5 potable + 7 flush, staff 11 + 9, visitors 3 + 5, with water-efficient fixtures. Person-days per year: " + ", ".join(f"{k} {v:,.0f}" for k, v in C.PERSON_DAYS.items()) + ".",
    "Air-cooled heat pumps: no cooling-tower make-up. Native landscape needs no irrigation after establishment; establishment watering falls outside the accounting year.",
    "Irrigation serves the 600 m2 of food-growing land reserved in the land budget (560 m2 outdoors, 40 m2 hoophouse).",
    "Rainwater is treated to drinking standard on site; reclaimed water serves toilets and drip irrigation only. Both need approval from the local health authority, which is assumed and not confirmed.",
    "Municipal water is connected to the fire sprinkler system only; 6 m3/yr of test water is the only municipal flow.",
    "Wetland: 250 m2 vertical-flow bed after a settling tank; pore water 70 m3. Treatment performance is taken from loading-rate rules of thumb, not modelled.",
]
D.limitations = [
    "StockRecord has no 'system' field: each stock's system is recorded in ledger.json.",
    "Capacities (m3 of tanks, m2 of beds) have no schema field: they are in the twin names and ledger.json.",
    "Daily minimum levels and unmet demand cannot be stored in a stock record (only opening and closing): they are in results.json.",
    "The 'energy' supporting system appears only as the electricity feed to the water plant; its supply side is in the energy design, so the switchboard balance is declared open.",
]
D.notes = dict(openBalances=[[ids["site"].replace("site", "switchboard"), "energy"]])
cases = (("normal year", dict()), ("dry year, 60 % of normal rain", dict(rain_scale=0.6)),
         ("dry year plus 60 rainless days from 1 August", dict(rain_scale=0.6, dry=(212, 60))))
passes = {}
for cap in (100.0, 150.0):
    passes[f"{cap:.0f} m3 cistern"] = {n: dict(unmet_m3=round(x["unmet"], 2), min_cistern_m3=round(x["min_cistern"], 1))
                                       for n, kw in cases for x in [W.compute(cistern_cap=cap, **kw)]}
final = passes["150 m3 cistern"]
main_targets = {v["target"] for v in D.led_flow.values() if v["source"].endswith("fire-main")}
peak_ww = sum(W.PEOPLE[k] * (W.USE_L[k]["potable"] * 0.95 + W.USE_L[k]["flush"]) for k in W.PEOPLE) / 1000.0
hlr = peak_ww / W.WETLAND["area"] * 1000.0
bod = (320 * 18 + 40 * 25) * 0.7 / W.WETLAND["area"]
checks = [
    dict(id="W3", ok=r["unmet"] < 1e-9, text=f"no unmet demand on any day of the normal year (unmet {r['unmet']:.2f} m3; lowest cistern level {r['min_cistern']:.0f} m3)", kind="operation"),
    dict(id="W4", ok=main_targets == {ids["site"].replace("site", "fire-system")}, text="the municipal main feeds only the fire sprinkler system", kind="goal"),
    dict(id="W5", ok=final["dry year, 60 % of normal rain"]["unmet_m3"] < 1e-9, text=f"stress: dry year at 60 % of normal rain, unmet {final['dry year, 60 % of normal rain']['unmet_m3']:.1f} m3", kind="sensitivity"),
    dict(id="W6", ok=final["dry year plus 60 rainless days from 1 August"]["unmet_m3"] < 1e-9, text=f"stress: dry year plus 60 rainless days, unmet {final['dry year plus 60 rainless days from 1 August']['unmet_m3']:.1f} m3 (lowest cistern level {final['dry year plus 60 rainless days from 1 August']['min_cistern_m3']:.0f} m3)", kind="sensitivity"),
    dict(id="W7", ok=r["storm"]["inflow_m3"] <= r["storm"]["capacity_m3"], text=f"rain garden holds the 10-year, 24-hour storm (127 mm) from roof, canopy and itself with the cistern full: {r['storm']['inflow_m3']:.0f} m3 against {r['storm']['capacity_m3']:.0f} m3 of ponding, gravel storage and infiltration", kind="spatial"),
    dict(id="W8", ok=hlr <= 60.0, text=f"wetland hydraulic loading on a full-term day {hlr:.0f} mm/day, within the 60 mm/day rule of thumb for vertical-flow beds", kind="evidence"),
    dict(id="W9", ok=bod <= 25.0, text=f"wetland organic loading about {bod:.0f} g BOD/m2.day after settling, within the 25 g/m2.day rule of thumb (thin margin)", kind="evidence"),
    dict(id="W10", ok=r["food_percolation"] >= 0 and r["gar_infiltration"] >= 0, text="closure terms (deep percolation, infiltration) are non-negative", kind="balance"),
]
results = dict(
    requestedSystems=list(W.UNITS), design="campus-building/water",
    summary={k: r[k] for k in ("demand", "delivered", "unmet", "demand_potable", "demand_flush", "demand_irr", "to_cistern", "cis_overflow", "cis_to_reclaim",
                               "ww", "wet_out", "condensate", "rec_overflow", "gar_infiltration", "food_percolation", "min_cistern", "min_reclaim",
                               "cis_open", "cis_close", "rec_open", "rec_close", "plant_MWh", "cistern_cap")},
    rain_on_catchment_m3=r["rain_roof"] + r["rain_canopy"], months=r["months"], cistern_sizing_passes=passes, storm_check=r["storm"],
    wetland=dict(peak_wastewater_m3_day=peak_ww, hydraulic_loading_mm_day=hlr, organic_loading_gBOD_m2_day=bod),
    modelChecks=[dict(id=c["id"], text=c["text"], kind=c["kind"], **{"pass": bool(c["ok"])}) for c in checks],
    untested=[
        "Water quality: no treatment-process model; drinking-water and reclaimed-water compliance depend on design, monitoring and permits.",
        "Daily rainfall is synthetic; no multi-decade daily record was simulated, so reliability is shown only for the three cases tested.",
        "Health-authority approval for potable rainwater and for reclaimed water in toilets is assumed.",
        "Hydrology of paving and native landscape (2,150 m2) and storms beyond the 10-year, 24-hour event.",
        "Costs were not estimated.",
        "No official DTDL parser validation and no import into Azure Digital Twins was performed.",
    ])
header = dict(design="campus-building/water", prompt=PROMPT, model=C.MODEL_NAME, date=C.RUN_DATE,
              scopedQuery="SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-wa-')")
D.export(HERE, header, results)

mrows = "\n".join(f"| {m['month']} | {m['rain_mm']:.0f} | {m['to_cistern']:.0f} | {m['potable']:.0f} | {m['flush']:.0f} | {m['irrigation']:.0f} | {m['backup']:.0f} | {m['cistern_end']:.0f} |" for m in r["months"])
prow = "\n".join(f"| {k} | " + " | ".join(f"{v[n]['unmet_m3']:.0f} m³ unmet, low {v[n]['min_cistern_m3']:.0f} m³" for n, _ in cases) + " |" for k, v in passes.items())
open(os.path.join(HERE, "README.md"), "w").write(f"""# Campus building: water system

**Prompt (exact):** {PROMPT}

**Model:** {C.MODEL_NAME}  
**Date:** {C.RUN_DATE}  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

**Goal met in the model: {r['delivered'] / r['demand']:.0%} of the {r['demand']:,.0f} m³/yr non-fire demand is supplied on site, with no municipal supply.**
The only municipal flow is {W.FIRE['test']:.0f} m³/yr of fire-system test water. All checks in `checks.txt` pass; two balances of supporting items are declared incomplete (see Validation).

## What success means

| Item | Definition used |
|---|---|
| Resource | Water for drinking and washing, toilet flushing and irrigation |
| Boundary | The 0.5 ha parcel. The municipal main and the septage hauler are outside. |
| Period | {C.PERIOD_OP} |
| Demand | {r['demand_potable']:.0f} m³ potable + {r['demand_flush']:.0f} m³ flushing + {r['demand_irr']:.0f} m³ irrigation = {r['demand']:,.0f} m³/yr |
| Target | Delivered ÷ demand = 100 % with zero unmet demand on every day, and no municipal pipe to anything but the fire system |
| Own added criteria | No unmet demand in a dry year (60 % rain) with a 60-day rainless spell; the 10-year storm from roofs is held on site |

## Design

Rain is the only primary source. Water is used twice: rainwater for potable uses, then the treated wastewater for toilets and irrigation.

| Asset | Size | Role |
|---|---|---|
| Building roof and parking canopy | 1,700 + 160 m² catchment (PV modules sit above the roof membrane) | Input |
| First-flush diverters and pre-filter | 0.5 mm per wet day diverted | Process |
| Rainwater cistern | {W.CISTERN['cap']:.0f} m³ below the plaza | Process, stock |
| Potable treatment skid | filters, carbon, UV, chlorine residual | Process |
| Campus building fixtures | potable taps and dual-plumbed toilets | Output |
| Primary settling tank | 15 m³ | Process, stock |
| Treatment wetland | 250 m² vertical-flow bed | Process, stock |
| Reclaimed-water plant | sand filter, UV, 20 m³ tank | Process, stock |
| Cooling-coil condensate drain | about 50 m³/yr | Input |
| Food beds and orchard | 600 m², drip irrigated | Output |
| Rain garden | 300 m², takes overflow and first flush, infiltrates | Output |
| Fire sprinkler system and municipal fire main | municipal water for fire only | Process / off-site input |
| Septage haulage | {r['septage']:.1f} m³/yr off site | Off-site output |

Annual flows (m³): rain on catchment {r['rain_roof'] + r['rain_canopy']:,.0f}; to cistern {r['to_cistern']:,.0f}; potable {r['potable']:.0f}; flushing {r['flush']:.0f}; irrigation {r['irrigation']:.0f}; wastewater {r['ww']:.0f}; wetland effluent {r['wet_out']:.0f}; rainwater backup to the reclaimed tank {r['cis_to_reclaim']:.0f}; cistern overflow {r['cis_overflow']:,.0f}; infiltration from the rain garden {r['gar_infiltration']:,.0f}.
Only {(r['cis_to_skid'] + r['cis_to_reclaim']) / r['to_cistern']:.0%} of the collected rain is used; the rest is returned to the ground on site.

| Month | Rain mm | To cistern m³ | Potable m³ | Flush m³ | Irrigation m³ | Backup m³ | Cistern at month end m³ |
|---|---|---|---|---|---|---|---|
{mrows}

## Why this size

The cistern was sized in two passes. A 100 m³ cistern meets the goal in a normal year and in a dry year, but runs out in the dry year with a 60-day rainless spell. The final 150 m³ cistern does not.

| Pass | Normal year | Dry year (60 % rain) | Dry year + 60 rainless days |
|---|---|---|---|
{prow}

Reusing treated wastewater cuts the draw on rain by more than half and gives irrigation a supply that does not depend on the weather. The cost is a second pipe network, a wetland on 250 m² of land and a permit. The wetland land is the main trade-off with food growing and planting.

## Assumptions

{chr(10).join('- ' + a for a in D.assumptions)}

## Validation

- **Balances:** every on-site asset and the boundary close for water to within 0.001 m³ (`checks.txt`, section C). The energy feed to the water plant ({r['plant_MWh']:.1f} MWh/yr, below the 4 MWh allowance in ../energy) is recorded, and its supply-side balance is declared incomplete because generation is modelled in the energy design.
- **Evidence:** wetland loading is {hlr:.0f} mm/day and about {bod:.0f} g BOD/m²·day against rules of thumb of 60 and 25. The organic loading margin is thin and should be checked by a wetland designer.
- **Spatial:** cistern below the plaza; wetland 250 m² and rain garden 300 m² are in the shared land budget.
- **Social, economic, environmental:** all unused rain and surplus treated water infiltrate on site ({r['gar_infiltration'] + r['food_percolation']:,.0f} m³/yr). Operation needs a licensed operator for a small drinking-water system and routine sampling. Costs were not estimated.
- **Unresolved (in `ledger.json`):** fire-event water, storm overflow beyond the 10-year event, hydrology of paving and landscape.
- **Not tested:** {' '.join(results['untested'])}

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file with populated stocks and flows |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; unresolved items; KPI definitions |
| `results.json` | Calculated results, monthly table, sizing passes, stress tests |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `water_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py && python3 check.py` |

Import: `graph.json` carries the model definitions. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-wa-`; scoped query: `{header['scopedQuery']}`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.

## Sources

- [Raleigh-Durham monthly precipitation and temperature](https://www.weatherandclimate.eu/climate/KRDU)
- [NC State Extension, Water Requirements of North Carolina Turfgrasses (reference evapotranspiration, Raleigh area)](https://content.ces.ncsu.edu/water-requirements-of-north-carolina-turfgrasses)
""")
print("built", r["delivered"] / r["demand"])
