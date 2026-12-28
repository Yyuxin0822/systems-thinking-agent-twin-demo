# Campus building: food system

**Prompt (exact):** Design a food system that reserves land on site for growing food for this campus building and its grounds. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/food and do not change it later.

**Model:** Claude Fable 5.2 (claude-fable-5-2)  
**Date:** 2026-12-28  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

**630 m² (12.6% of the site) is reserved for growing food**, of which 600 m² is planted. In a mature year it yields about 1,504 kg, which covers 30% of the café's fruit and vegetables.
The brief sets no numeric goal, so the targets below are my own. **One check fails:** in the first year the produce share is 16%, below my 25 % target. The mature-year targets are met. The supporting balances (water, energy, nitrogen) are declared incomplete.

## What success means

The prompt asks only that land be reserved. I defined success as follows.

| # | Criterion | Target | Result |
|---|---|---|---|
| F1 | Land reserved for food growing, share of site | ≥ 10 % (own target) | 12.6% |
| F2 | Café fruit and vegetables grown on site, mature year | ≥ 25 % (own target) | 30% |
| F3, F7 | Garden, café and landscape organics composted on site | 100 %, none leaves the site | 100 % |
| F4 | Finished compost made ÷ compost spread | ≥ 1 | 1.08 |
| F5 | Compost nitrogen ÷ nitrogen removed in vegetables | ≥ 2.5 (40 % available) | 2.91 |
| F9 | Same as F2 in the first year | ≥ 25 % | 16% (fails) |
| — | Reservation is durable (covenant or land-use designation) | qualitative | owner action, not verifiable here |
| — | Teaching and access | qualitative | wheelchair-height beds on the main path |

Boundary: the 0.5 ha parcel; food suppliers are outside. Period: 2027-01-01/2027-12-31 (one representative operating year on climate normals), taken as a mature year.

## Design

| Asset | Size | Role |
|---|---|---|
| Market garden beds | 380 m² plot, 266 m² of beds | Input, stock (soil amendment) |
| Orchard and food forest | 180 m², about 12 trees over berries and herbs | Input, stocks (soil, wood) |
| Hoophouse | 40 m², 28 m² of beds | Input, stock |
| Wash-pack station and cool store | 18 m² | Process |
| Compost yard | 12 m², in-vessel composter and three bays | Process, stock |
| Café and teaching kitchen | in the building | Output |
| Native landscape and trees | 1,020 m², supplies leaves and wood chips | Input |
| Regional food suppliers, seed supplier | off site | Input |
| Reclaimed-water tank, main switchboard | from the water and energy designs | Supporting inputs |

Annual flows (kg fresh mass): harvest 1,064 beds + 224 hoophouse + 216 orchard = 1,504; to café 1,354; food bought in 11,403; food served 12,756; scraps to compost 2,296; total compost feedstock 4,777; finished compost 1,911; spread 1,768; compost stock 800 → 943 kg.
Supporting flows: irrigation 189 m³/yr from reclaimed water; electricity 4.5 MWh/yr.

The site grows about 11% of all food served by mass. The land reserved is for fresh produce, teaching and closing the organics loop. It does not make the building self-sufficient in food and is not meant to.

## Sensitivity

| Case | Harvest kg | Share of café produce | Compost made ÷ spread |
|---|---|---|---|
| mature year | 1,504 | 30% | 1.08 |
| yields 40 % lower | 902 | 18% | 1.00 |
| yields 40 % higher | 2,106 | 42% | 1.16 |
| first year: beds at 60 %, orchard at 10 % | 794 | 16% | 1.00 |

The first-year shortfall is expected: trees take about five years to bear. I did not lower the target or enlarge the plot to hide it. Enlarging the plot by about 40 % would pass the first-year case but would take land from the wetland, rain garden or planting.

## Assumptions

- 'This campus building' is the 3,400 m2 building on a 0.5 ha site in a humid subtropical climate from prompt 1. Site, climate, land budget and occupancy are the same as in ../energy and ../water (campus.py).
- The brief sets no number. 'Reserves land' is read as: at least 10 % of the site is set aside for food growing in the site plan and kept for that use by a recorded covenant or campus land-use designation.
- Reserved land: market garden 380 m2, orchard 180 m2, hoophouse 40 m2, compost yard 12 m2, wash pack 18 m2 = 630 m2.
- All food quantities are kilograms of fresh mass. The accounting year is a mature year (year 5 onward); a first-year case is in the sensitivity table.
- Yields: 4.0 kg/m2 of outdoor bed, 8.0 kg/m2 of hoophouse bed, 1.2 kg/m2 of orchard. These are mid-range values from general horticultural knowledge, not measured or looked up.
- Cafe: 30 % of person-days buy a 0.55 kg meal; 35 % of food mass is fruit and vegetables; 18 % of food served becomes scraps.
- Composting loses 60 % of feedstock fresh mass; 70 % of each year's compost dressing decays in the soil within the year.
- Plant growth appears as a boundary inflow ('net assimilation') found by closure, because carbon, water and nutrients taken up by plants are not tracked separately.
- Irrigation comes from the reclaimed-water tank of ../water; electricity from the switchboard of ../energy. Both are recorded here as supporting flows only.

## Validation

- **Balances:** every on-site asset and the boundary close for food mass to within 0.001 kg (`checks.txt`, section C). Plant growth and landscape litter close through closure terms, which are labelled as such in `ledger.json`.
- **Incomplete balances:** water (rain and evapotranspiration are in ../water), energy (generation is in ../energy) and nitrogen (losses, fixation and soil stock not modelled). They are recorded and flagged, not hidden.
- **Evidence:** yields and compost rates are mid-range general values, not looked up.
- **Spatial:** the 630 m² is in the shared land budget of 5,000 m².
- **Social, economic, environmental:** about 795 labour hours a year; no organics leave the site; no bought fertiliser in a mature year. Costs were not estimated.
- **Not tested:** Sunlight: no shading study. Beds should sit outside the building's winter-noon shadow (about 15 m north of a 9 m high building). Soil: no soil test; contamination screening is needed before growing food in ground. Yields are assumptions; no crop model or local trial data was used. Food-safety practice for campus-grown produce and on-site composting of cooked food (rodent control, pathogen kill temperatures). Costs were not estimated. No official DTDL parser validation and no import into Azure Digital Twins was performed.

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file with populated stocks and flows |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; unresolved items; KPI definitions |
| `results.json` | Calculated results, sensitivity, qualitative criteria |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `food_model.py`, `water_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py; python3 check.py` (`check.py` exits 1 because of the failed first-year check) |

Import: `graph.json` carries the model definitions. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-fd-`; scoped query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-fd-')`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.
