# Campus building: integrated energy, water, food and materials systems

**Prompt (exact):** Integrate these systems for this campus building and its site. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/integrated and do not change it later.

**Model:** Claude Fable 5.2 (claude-fable-5-2)  
**Date:** 2026-12-28  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

The four systems fit on the 0.5 ha site together, and the three numeric goals still hold after their loads on each other are counted.

| System | Goal | Integrated result | Met? |
|---|---|---|---|
| Energy | Generate ≥ 105 % of annual energy use on site | **143.3%** (363.1 MWh generated, 253.4 MWh used) | Yes |
| Water | 100 % of annual demand without municipal supply, except fire | **100%** of 1,169 m³; municipal water only for fire tests (6 m³) | Yes |
| Food | Reserve land on site for growing food | **630 m² (12.6% of site)**; 30% of café produce in a mature year | Yes (own targets, except first year) |
| Materials | Divert ≥ 92 % of construction waste from landfill | **93.6%** of 68 t | Yes, with a thin margin |

**Two checks fail**, both stress cases I set myself, carried over from the single-system designs and not hidden:
- Food, first year: 16% of café produce against my 25 % target (trees not yet bearing).
- Materials: 91.1% diversion if recyclers and the mixed-waste plant perform worse than assumed.

Four nitrogen balances are declared incomplete. All other balances close.

## What integration changed

| Item | Single-system design | Integrated |
|---|---|---|
| Energy use | 250.4 MWh/yr with a 4 MWh water-plant allowance | 253.4 MWh/yr with modelled water loads (2.5 MWh) and food loads (4.5 MWh) |
| Generation ÷ use | 145.0% | 143.3% |
| Same, year 25, poor solar year, loads +10 % | 108.5 % | 107.2% |
| Irrigation | one flow to "food beds" | three flows, to market garden, orchard and hoophouse, with each asset's rain, evapotranspiration and percolation |
| Compost feedstock | 4,777 kg/yr | 5,027 kg/yr with wetland cuttings; compost made ÷ spread 1.14 |
| Waste reused on site | 4.0 t to "grounds works" | 2.5 t timber into raised-bed frames, 1.5 t pavers into rain-garden edging |
| PV array, cistern, wetland, food land | — | unchanged; no resizing was needed |

The integrated graph has 45 asset twins. Shared assets appear once: the building (all four systems), the parking canopy (PV and rain catchment), the heat pump plant (heating, cooling and condensate), the wetland (water, electricity, cuttings) and the food assets (food, water, electricity, reused timber).

## Exchanges between systems

| From → to | What | Amount |
|---|---|---|
| energy → water | electricity to potable skid, reclaimed-water plant and wetland dosing | 2.48 MWh/year |
| energy → food | electricity to composter, cool store and hoophouse | 4.50 MWh/year |
| energy → water | cooling-coil condensate from the heat pump plant to the reclaimed-water tank | 50.00 m3/year |
| water → food | reclaimed water for drip irrigation | 189.29 m3/year |
| water → food | wetland cuttings to the compost yard | 250.00 kg/year |
| materials → food | timber offcuts built into raised-bed frames | 2.50 t/period |
| materials → water | paver and block offcuts built into rain-garden edging | 1.50 t/period |
| energy/water → shared | roof carries the PV field and is the rain catchment; the canopy carries PV and a gutter | 1,860.00 m2 |

Each exchange is recorded once in `graph.json`, in the system whose unit it is measured in. `checks.txt` (I3, I4) confirms electricity and irrigation are not double-counted.

## Competing demands and trade-offs

- **Roof:** PV and rain capture share the roof without conflict. A planted roof was not used because it would cut both PV area and clean run-off.
- **Land:** the 3,300 m² of open ground is split between parking, paths, food (630), wetland (250), rain garden (300) and planting (1,020). Food is the system that would gain most from more land. I kept the budget fixed: passing the first-year food case would need about 215 m² more beds, taken from planting, which also supplies the compost with leaves.
- **Water:** only 27% of collected rain is used, so water does not limit food growing. The wetland costs land and a permit but halves the draw on rain and feeds irrigation in dry spells.
- **Energy:** the surplus (110 MWh/yr net export) absorbs the water and food loads easily. January still needs grid import. The battery's 40 kWh reserve runs the water plant, cool store and 3 kW of emergency loads for about 11 hours.
- **Materials:** the wetland and rain-garden gravel add about 875 t of material, far more than the waste they help avoid. Embodied carbon was not estimated, so this trade-off is open.
- **People:** the design needs a water-system operator, a part-time garden coordinator (about 795 h/yr) and, during construction, a waste steward. Costs were not estimated.

## Boundary and period

One boundary, the 0.5 ha parcel, with two phases: construction (2025-07-01 to 2026-12-31) for materials, and the operating year 2027 for energy, water and food. `boundarySystemDefinition` has four entries: energy (MWh/year, MWh), water (m³/year, m³), food (kg/year, kg), materials (t/period, t). Nitrogen is a supporting system, listed under `systemUnits` in `ledger.json`.

Land budget:

| Use | m² |
|---|---|
| building footprint (roof 1,700 m2) | 1700 |
| parking and drive, permeable paving (160 m2 under PV canopy) | 600 |
| paths, plaza and service yard (cistern below plaza) | 500 |
| food-growing land (beds, orchard, hoophouse, compost, wash-pack) | 630 |
| treatment wetland | 250 |
| bioretention rain garden and infiltration | 300 |
| native landscape and trees | 1020 |

## Assumptions

- 'These systems' are the energy, water, food and materials designs in the sibling folders; 'this campus building' is the 3,400 m2 building on a 0.5 ha site in a humid subtropical climate from prompt 1.
- All assumptions of the four designs carry over unchanged (campus.py and the four model files). The land budget is unchanged: building footprint (roof 1,700 m2) 1700; parking and drive, permeable paving (160 m2 under PV canopy) 600; paths, plaza and service yard (cistern below plaza) 500; food-growing land (beds, orchard, hoophouse, compost, wash-pack) 630; treatment wetland 250; bioretention rain garden and infiltration 300; native landscape and trees 1020 m2.
- One boundary covers two phases: construction (materials) and one operating year (energy, water, food). Materials flows are totals over 18 months; the others are annual.
- Integration changes: (1) the 4 MWh water-plant allowance in the energy design is replaced by the modelled loads of the water and food assets; (2) irrigation is delivered to each food asset; (3) wetland cuttings (250 kg/yr, assumption) go to the compost yard; (4) timber and paver offcuts reused on site are built into the market garden and rain garden.
- Shared assets appear once: the building, the parking canopy (PV and rain catchment), the heat pump plant (energy and condensate), the wetland, the food assets.

## Validation

- **Balances:** every on-site asset closes in every requested system, and so does the boundary for energy, water, food and materials (`checks.txt`, section C).
- **Incomplete:** nitrogen (losses, fixation and soil stock not modelled). Unresolved quantities are listed in `ledger.json`: gross building heat gains and losses, fire-event water, storm overflow, paving and landscape hydrology, excavated soil, products leaving recyclers, embodied carbon, landscape biomass.
- **Goals:** recomputed by `check.py` from the values in `graph.json`, not from the build script.
- **Not tested:** Everything listed as untested in the four single-system READMEs still applies (no building energy simulation, synthetic weather, assumed yields, plan-stage waste tonnages, permits). Interactions not modelled: PV yield gain or loss from roof wetting, shading of food beds by the building, nutrient return from the wetland, embodied carbon of the water and energy assets, operating waste of the building. Combined cost, staffing and governance of the four systems were not estimated. No official DTDL parser validation and no import into Azure Digital Twins was performed.

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file: one boundary, all assets, populated stocks and flows of four systems |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; shared assets; unresolved items; KPI definitions |
| `results.json` | Combined results, cross-system exchanges, stress cases |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `energy_model.py`, `water_model.py`, `food_model.py`, `materials_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py; python3 check.py` (`check.py` exits 1 because of the two failed stress checks). The four model files are copies of the single-system ones with the integration switches described at the top of each file. |

Import: `graph.json` carries the model definitions. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-in-`, so this graph can sit beside the four single-system graphs; scoped query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-in-')`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.

## Sources

- [Raleigh-Durham monthly precipitation and temperature](https://www.weatherandclimate.eu/climate/KRDU)
- [NC State Extension, Water Requirements of North Carolina Turfgrasses (reference evapotranspiration, Raleigh area)](https://content.ces.ncsu.edu/water-requirements-of-north-carolina-turfgrasses)
