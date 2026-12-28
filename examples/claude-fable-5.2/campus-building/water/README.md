# Campus building: water system

**Prompt (exact):** Design a water system that meets 100% of annual water demand without municipal supply, except for fire suppression, for this campus building and its grounds. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/water and do not change it later.

**Model:** Claude Fable 5.2 (claude-fable-5-2)  
**Date:** 2026-12-28  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

**Goal met in the model: 100% of the 1,169 m³/yr non-fire demand is supplied on site, with no municipal supply.**
The only municipal flow is 6 m³/yr of fire-system test water. All checks in `checks.txt` pass; two balances of supporting items are declared incomplete (see Validation).

## What success means

| Item | Definition used |
|---|---|
| Resource | Water for drinking and washing, toilet flushing and irrigation |
| Boundary | The 0.5 ha parcel. The municipal main and the septage hauler are outside. |
| Period | 2027-01-01/2027-12-31 (one representative operating year on climate normals) |
| Demand | 429 m³ potable + 550 m³ flushing + 189 m³ irrigation = 1,169 m³/yr |
| Target | Delivered ÷ demand = 100 % with zero unmet demand on every day, and no municipal pipe to anything but the fire system |
| Own added criteria | No unmet demand in a dry year (60 % rain) with a 60-day rainless spell; the 10-year storm from roofs is held on site |

## Design

Rain is the only primary source. Water is used twice: rainwater for potable uses, then the treated wastewater for toilets and irrigation.

| Asset | Size | Role |
|---|---|---|
| Building roof and parking canopy | 1,700 + 160 m² catchment (PV modules sit above the roof membrane) | Input |
| First-flush diverters and pre-filter | 0.5 mm per wet day diverted | Process |
| Rainwater cistern | 150 m³ below the plaza | Process, stock |
| Potable treatment skid | filters, carbon, UV, chlorine residual | Process |
| Campus building fixtures | potable taps and dual-plumbed toilets | Output |
| Primary settling tank | 15 m³ | Process, stock |
| Treatment wetland | 250 m² vertical-flow bed | Process, stock |
| Reclaimed-water plant | sand filter, UV, 20 m³ tank | Process, stock |
| Cooling-coil condensate drain | about 50 m³/yr | Input |
| Food beds and orchard | 600 m², drip irrigated | Output |
| Rain garden | 300 m², takes overflow and first flush, infiltrates | Output |
| Fire sprinkler system and municipal fire main | municipal water for fire only | Process / off-site input |
| Septage haulage | 2.1 m³/yr off site | Off-site output |

Annual flows (m³): rain on catchment 2,180; to cistern 1,858; potable 429; flushing 550; irrigation 189; wastewater 958; wetland effluent 940; rainwater backup to the reclaimed tank 59; cistern overflow 1,297; infiltration from the rain garden 1,708.
Only 27% of the collected rain is used; the rest is returned to the ground on site.

| Month | Rain mm | To cistern m³ | Potable m³ | Flush m³ | Irrigation m³ | Backup m³ | Cistern at month end m³ |
|---|---|---|---|---|---|---|---|
| Jan | 87 | 136 | 38 | 48 | 1 | 0 | 150 |
| Feb | 71 | 110 | 40 | 51 | 2 | 0 | 150 |
| Mar | 104 | 165 | 44 | 56 | 3 | 0 | 148 |
| Apr | 90 | 142 | 44 | 56 | 31 | 0 | 148 |
| May | 86 | 135 | 29 | 38 | 42 | 17 | 149 |
| Jun | 99 | 156 | 22 | 28 | 42 | 30 | 149 |
| Jul | 128 | 204 | 22 | 28 | 34 | 12 | 150 |
| Aug | 120 | 192 | 35 | 45 | 25 | 0 | 148 |
| Sep | 131 | 212 | 44 | 56 | 3 | 0 | 148 |
| Oct | 86 | 137 | 42 | 54 | 3 | 0 | 147 |
| Nov | 84 | 133 | 42 | 54 | 2 | 0 | 148 |
| Dec | 86 | 135 | 28 | 35 | 1 | 0 | 149 |

## Why this size

The cistern was sized in two passes. A 100 m³ cistern meets the goal in a normal year and in a dry year, but runs out in the dry year with a 60-day rainless spell. The final 150 m³ cistern does not.

| Pass | Normal year | Dry year (60 % rain) | Dry year + 60 rainless days |
|---|---|---|---|
| 100 m3 cistern | 0 m³ unmet, low 58 m³ | 0 m³ unmet, low 58 m³ | 64 m³ unmet, low 0 m³ |
| 150 m3 cistern | 0 m³ unmet, low 88 m³ | 0 m³ unmet, low 88 m³ | 0 m³ unmet, low 25 m³ |

Reusing treated wastewater cuts the draw on rain by more than half and gives irrigation a supply that does not depend on the weather. The cost is a second pipe network, a wetland on 250 m² of land and a permit. The wetland land is the main trade-off with food growing and planting.

## Assumptions

- 'This campus building' is the 3,400 m2 building on a 0.5 ha site in a humid subtropical climate from prompt 1. Site, climate, land budget and occupancy assumptions are the same as in ../energy (campus.py).
- Climate: Raleigh-Durham, NC normals, 1,172 mm rain and 1,169 mm reference evapotranspiration per year. Daily rain is a synthetic pattern that keeps the monthly totals (7-11 wet days a month); it is not a measured daily record.
- Demand per person-day (litres): students 5 potable + 7 flush, staff 11 + 9, visitors 3 + 5, with water-efficient fixtures. Person-days per year: students 64,425, staff 8,590, visitors 4,295.
- Air-cooled heat pumps: no cooling-tower make-up. Native landscape needs no irrigation after establishment; establishment watering falls outside the accounting year.
- Irrigation serves the 600 m2 of food-growing land reserved in the land budget (560 m2 outdoors, 40 m2 hoophouse).
- Rainwater is treated to drinking standard on site; reclaimed water serves toilets and drip irrigation only. Both need approval from the local health authority, which is assumed and not confirmed.
- Municipal water is connected to the fire sprinkler system only; 6 m3/yr of test water is the only municipal flow.
- Wetland: 250 m2 vertical-flow bed after a settling tank; pore water 70 m3. Treatment performance is taken from loading-rate rules of thumb, not modelled.

## Validation

- **Balances:** every on-site asset and the boundary close for water to within 0.001 m³ (`checks.txt`, section C). The energy feed to the water plant (2.5 MWh/yr, below the 4 MWh allowance in ../energy) is recorded, and its supply-side balance is declared incomplete because generation is modelled in the energy design.
- **Evidence:** wetland loading is 18 mm/day and about 19 g BOD/m²·day against rules of thumb of 60 and 25. The organic loading margin is thin and should be checked by a wetland designer.
- **Spatial:** cistern below the plaza; wetland 250 m² and rain garden 300 m² are in the shared land budget.
- **Social, economic, environmental:** all unused rain and surplus treated water infiltrate on site (2,027 m³/yr). Operation needs a licensed operator for a small drinking-water system and routine sampling. Costs were not estimated.
- **Unresolved (in `ledger.json`):** fire-event water, storm overflow beyond the 10-year event, hydrology of paving and landscape.
- **Not tested:** Water quality: no treatment-process model; drinking-water and reclaimed-water compliance depend on design, monitoring and permits. Daily rainfall is synthetic; no multi-decade daily record was simulated, so reliability is shown only for the three cases tested. Health-authority approval for potable rainwater and for reclaimed water in toilets is assumed. Hydrology of paving and native landscape (2,150 m2) and storms beyond the 10-year, 24-hour event. Costs were not estimated. No official DTDL parser validation and no import into Azure Digital Twins was performed.

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file with populated stocks and flows |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; unresolved items; KPI definitions |
| `results.json` | Calculated results, monthly table, sizing passes, stress tests |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `water_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py && python3 check.py` |

Import: `graph.json` carries the model definitions. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-wa-`; scoped query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-wa-')`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.

## Sources

- [Raleigh-Durham monthly precipitation and temperature](https://www.weatherandclimate.eu/climate/KRDU)
- [NC State Extension, Water Requirements of North Carolina Turfgrasses (reference evapotranspiration, Raleigh area)](https://content.ces.ncsu.edu/water-requirements-of-north-carolina-turfgrasses)
