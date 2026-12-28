# Campus building: energy system

**Prompt (exact):** Design an energy system that generates at least 105% of annual energy use on site for a 3,400 m² campus building and its grounds, occupying 0.5 hectares in a humid subtropical climate. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/energy and do not change it later.

**Model:** Claude Fable 5.2 (claude-fable-5-2)  
**Date:** 2026-12-28  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

**Goal met in the model: on-site generation is 145.0% of annual site energy use** (363.1 MWh generated, 250.4 MWh used; target 105 %).
All checks in `checks.txt` pass. The loads are design targets, not simulated, so the result depends on the building reaching 66 kWh/m²·yr.

## What success means

| Item | Definition used |
|---|---|
| Resource | Electricity (the building is all-electric, no combustion on site) |
| Boundary | The 0.5 ha parcel: building, parking, grounds. The utility grid is outside. |
| Period | 2027-01-01/2027-12-31 (one representative operating year on climate normals) |
| Energy use | All electricity used on site: building, heat pumps, hot water, EV charging, site lighting, water plant, battery losses |
| Generation | PV AC output at the inverter terminals |
| Target | Generation ÷ use ≥ 1.05 over the year; the grid takes surplus and covers shortfall hour by hour |
| Own added criterion | The ratio should still be ≥ 1.05 in year 25 (0.5 %/yr degradation) of a poor solar year (−7 %) |

## Design

| Asset | Size | Role |
|---|---|---|
| Rooftop PV array | 233.6 kWp, 531 modules, 1,180 m² field (69% of roof) | Input |
| Parking canopy PV | 31.7 kWp, 72 modules, 160 m² over 12–13 stalls | Input |
| PV inverters | 221 kW AC (DC/AC 1.2) | Process |
| Main switchboard and microgrid controller | — | Process |
| Battery (LFP) | 200 kWh / 100 kW, 20 % reserve for critical loads | Process, stock |
| Heat pump plant, heat pump water heater | COP 4.0 cooling, 3.2 heating, 3.0 hot water | Process |
| Campus building, EV chargers, site lighting, water plant | see loads | Output |
| Utility grid | off site | Output (net) |

Annual loads (MWh): lighting 30.6, plug 68.0, fans and pumps 30.6, cooling 47.6, heating 20.4, hot water 10.2, lift/IT/misc 17.0, EV charging 12.0, site lighting and tools 5.1, water plant allowance 4.0, battery losses 4.9. Total 250.4 MWh (73.7 kWh/m²·yr of floor area).

Annual balance (MWh): PV 363.1; grid import 45.4; grid export 158.2; battery charge 50.4, discharge 45.5; stored energy 100 → 40 kWh.
Self-sufficiency 82%; self-consumption 56%; specific yield 1369 kWh/kWp; peak export 196 kW.

| Month | Generation MWh | Load MWh |
|---|---|---|
| Jan | 20.0 | 21.5 |
| Feb | 22.9 | 20.1 |
| Mar | 32.2 | 19.5 |
| Apr | 36.9 | 19.4 |
| May | 39.8 | 18.9 |
| Jun | 39.4 | 18.9 |
| Jul | 39.1 | 20.5 |
| Aug | 36.4 | 25.4 |
| Sep | 30.9 | 25.5 |
| Oct | 27.4 | 19.7 |
| Nov | 20.4 | 18.8 |
| Dec | 17.7 | 17.4 |

Generation falls below load in Jan, so the grid (or a far larger store) is needed for seasonal balance. The goal is annual, and the design does not claim hourly or seasonal autonomy.

## Why this size

The array was sized in three passes against the goal and two stress cases of my own. Passes A and B failed a stress case, so modules were added.

| Pass | kWp | Design year | Year 25, poor solar year | Same, loads +10 % |
|---|---|---|---|---|
| A: roof array of 495 modules | 218 | 119.2% | 97.9% | 89.2% |
| B: A plus 72-module parking canopy | 249 | 136.4% | 112.0% | 102.0% |
| C (final): B plus 36 more roof modules | 265 | 145.0% | 119.1% | 108.5% |

| Case | Generation ÷ use |
|---|---|
| Design year | 145.0% |
| P90 solar year (-7 %) | 134.9% |
| year 25, 0.5 %/yr degradation | 128.0% |
| year 25 and P90 | 119.1% |
| loads +10 % | 132.1% |
| year 25, P90 and loads +10 % | 108.5% |

The surplus above 105 % is deliberate headroom for ageing, weather and the water and food loads that the later designs add. No ground-mounted PV is used, so no land is taken from food, water or planting. PV modules stay on the roof membrane, so the roof still works as a rain catchment.

## Assumptions

- Location not given: Raleigh-Durham, NC climate normals stand in for 'humid subtropical' (precipitation, temperature and ET0 looked up; monthly solar irradiation recalled from the NREL data manual and not re-verified).
- Building form not given: 3,400 m2 GFA on two storeys, so 1,700 m2 footprint and roof.
- Land budget (m2): building footprint (roof 1,700 m2) 1700; parking and drive, permeable paving (160 m2 under PV canopy) 600; paths, plaza and service yard (cistern below plaza) 500; food-growing land (beds, orchard, hoophouse, compost, wash-pack) 630; treatment wetland 250; bioretention rain garden and infiltration 300; native landscape and trees 1020.
- Occupancy: 300 students, 40 staff, 20 visitors on a full-term weekday; monthly occupancy factors [0.9, 1.0, 0.95, 1.0, 0.7, 0.5, 0.5, 0.8, 1.0, 1.0, 0.95, 0.6].
- All-electric building, no on-site combustion. End-use intensities (kWh/m2.yr): lighting 9, plug 20, fans_pumps 9, cooling 14, heating 6, dhw 3, misc 5 = 66 in total. These are design targets, not simulation results.
- 'Energy use on site' includes EV charging, site lighting, a 4 MWh/yr water-plant allowance and battery losses.
- 'Generated on site' is PV AC output; net-positive is judged over the year with the grid taking surplus and covering shortfall.
- PV: 440 Wp, 2.0 m2 modules at 10 deg south; DC factor 0.92; temperature coefficient -0.35 %/K; inverter 97.5 %; DC/AC 1.2.
- Hourly profile is synthetic: monthly mean irradiation with a fixed 10-day clearness cycle and schedule-based loads. It is not a weather-file simulation.
- Heat and electricity are both recorded in MWh in the 'energy' system; quantity names say which is which.

Land budget used by all five designs:

| Use | m² |
|---|---|
| building footprint (roof 1,700 m2) | 1700 |
| parking and drive, permeable paving (160 m2 under PV canopy) | 600 |
| paths, plaza and service yard (cistern below plaza) | 500 |
| food-growing land (beds, orchard, hoophouse, compost, wash-pack) | 630 |
| treatment wetland | 250 |
| bioretention rain garden and infiltration | 300 |
| native landscape and trees | 1020 |

## Validation

- **Balances:** every on-site asset and the boundary close to within 0.0001 MWh (`checks.txt`, section C). The building heat balance closes only through a net closure term; gross heat gains and losses are recorded as unresolved in `ledger.json`.
- **Evidence:** specific yield and energy intensity sit inside expected bands (bands from general knowledge, not looked up).
- **Spatial:** arrays fit 69% of the roof (limit set at 70 % for access, plant and skylights) and 160 m² of parking.
- **Social, economic, environmental (indicative only):** capital about USD 569k, simple payback about 16 years at USD 0.10/kWh, about 127 t CO₂/yr avoided at 0.35 t/MWh. The battery keeps a 40 kWh reserve for critical loads.
- **Not tested:** Building loads are intensity targets; no building energy simulation (envelope, ventilation, humidity) was run. No weather-file (TMY) PV simulation, shading study or structural check of the roof and canopy. Utility interconnection, export limits and net-metering terms: 196 kW peak export assumed acceptable. Costs and carbon figures are indicative only. No official DTDL parser validation and no import into Azure Digital Twins was performed.

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file: models, twins, relationships with populated stocks and flows |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; unresolved items; KPI definitions |
| `results.json` | Calculated results, sensitivity, indicative cost and carbon |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `energy_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py && python3 check.py` |

Import: `graph.json` carries the model definitions, so no models need to be loaded first. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-en-`; scoped query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-en-')`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.

## Sources

- [Raleigh-Durham monthly precipitation and temperature](https://www.weatherandclimate.eu/climate/KRDU)
- [NC State Extension, Water Requirements of North Carolina Turfgrasses (reference evapotranspiration, Raleigh area)](https://content.ces.ncsu.edu/water-requirements-of-north-carolina-turfgrasses)
