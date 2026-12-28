# Campus roof energy system

**Prompt (exact):**

> Design an energy system that saves 16,900 kWh/year of building electricity, compared with a conventional dark roof, for a 2,000 m² campus roof with a 20-degree slope in a humid continental climate. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-roof/energy and do not change it later.

**Model:** Claude Fable 5.2 (`claude-fable-5-2`)
**Date:** 2026-12-28
**Skill:** `environmental-metabolism-modeling` (SKILL.md, `references/dtdl-export.md`, `references/model.json`). Unattended benchmark run: no questions could be asked, so every open point below is an assumption.

## Result

| | kWh/year |
|---|---|
| Goal: building electricity saved vs. conventional dark roof | **16,900** |
| Design, year 1 | **21,564** — goal met |
| Design, year 25 (PV degraded 0.5 %/year) | 19,208 — goal met |
| of which cool roof finish and PV shading (demand side) | 773 |
| of which PV electricity used in the building | 20,791 |

The goal is met only when PV electricity used in the building counts as saved building electricity. Under a strict reading that counts demand reduction alone, the design saves 773 kWh/year and **the goal is not met**; no roof finish can reach it in this climate under the assumptions here (see "Why the roof finish alone falls short").

## Goal, KPI and boundary

- **KPI:** reduction in annual grid electricity purchased by the building, relative to the same building with a conventional dark roof (aged albedo 0.10) and no PV. Target ≥ 16,900 kWh/year, in year 1 and still in year 25.
- **Secondary KPI (strict reading):** demand-side saving alone ≥ 16,900 kWh/year. Reported, not met.
- **Boundary:** the 2,000 m² roof, the top-floor zone beneath it and the building's electrical and heat pump plant; one typical meteorological year. The utility grid is off-site.
- **System:** `energy`, kWh/year for flows and kWh for stocks. Electricity, heat and solar radiation are balanced together per asset by conservation of energy; each quantity's name states its form.

## Design

| Asset (twin) | Role | What it is |
|---|---|---|
| `cr-en-roof-south` | process | South plane, 1,000 m², white cool-coated standing-seam metal, aged albedo 0.60, U 0.25 W/m²K |
| `cr-en-roof-north` | process | North plane, 1,000 m², same finish |
| `cr-en-pv-array` | input | 38 × 430 Wp modules = 16.34 kWp, 74 m², roof-parallel on the south plane (20° tilt, due south), two strings |
| `cr-en-inverter` | process | 15 kW AC string inverter |
| `cr-en-switchboard` | process | Building main switchboard and utility meter |
| `cr-en-heat-pump` | process | Air-source heat pump plant (seasonal COP 3.5 cooling, 2.5 heating); roof-attributable duty |
| `cr-en-top-floor-zone` | output | Conditioned zone under the roof |
| `cr-en-building-loads` | output | All other building electrical end uses |
| `cr-en-grid` | input, off-site | Utility service connection |
| `cr-en-site` | container | Site twin, linked to `cr-en-boundary` |

How it was generated:

1. **Roof finish.** Four combinations of dark/cool finish on the two planes were modelled hourly. Cooling the north plane saves 548 kWh/year net and cooling the south plane 169 kWh/year net, so both planes are cool-coated (717 kWh/year; 773 with the shading of the PV array). The north plane gains more because the low winter sun barely reaches it, so it pays almost no heating penalty.
2. **PV.** The remaining gap is closed by PV on the south plane, sized as the smallest even module count that still meets the goal in year 25 with a 10 % yield shortfall: 38 modules. Modelled yield 1,272 kWh/kWp, performance ratio 0.81.
3. **Not chosen.** A green roof (20° needs shear restraint, adds structural load, similar electricity effect to the cool finish); extra insulation (kept equal to the baseline so the saving is caused by the roof energy system, not by a different envelope); a battery (all PV output is used directly). The array uses 8.5 % of the usable south plane, so there is room to expand, but more was not needed for the goal.

### Why the roof finish alone falls short

With heat-pump heating, a reflective roof in a humid continental climate saves 2,785 kWh/year of cooling electricity but costs 2,067 kWh/year of extra heating electricity. The goal equals 8.45 kWh/m²/year; the modelled cooling saving is 1.39 kWh/m²/year before the penalty. If the building were heated by gas or district heat the electricity-only demand saving would be 2,777 kWh/year, still far short, with the heating penalty moved to another fuel.

## Annual balance (kWh/year, from `graph.json`)

- Grid import: 563,816 (dark roof baseline) → 542,251 (design).
- PV: 116,528 solar on modules → 21,651 DC → 20,791 AC to the switchboard; 860 inverter and feeder loss.
- Heat pump electricity caused by the roof: cooling 3,964 → 1,187; heating 16,119 → 18,123.
- Roof heat: south plane gains 3,788 to the zone and takes 25,510 from it; north plane 3,051 and 27,120. The heat pump removes 4,154 in cooling hours and delivers 45,308 in heating hours.
- Stocks: sensible heat in each roof assembly (0 °C datum), 18.2 kWh south and 17.6 kWh north, opening = closing over the periodic year.

## Assumptions

Full list with IDs in `ledger.json`. The ones that matter most:

- **Geometry:** 2,000 m² is sloped area; dual-pitch gable, ridge east–west, 1,000 m² south and 1,000 m² north at 20°, each plane 50 m × 20 m.
- **Climate:** Chicago, IL as the representative humid continental site. Monthly temperatures and solar radiation are typical values consistent with NOAA 1991–2020 normals and NREL data, recalled rather than downloaded in this run.
- **Baseline:** same building and same roof insulation (U 0.25 W/m²K), dark finish with aged albedo 0.10, no PV.
- **Building:** all-electric, air-source heat pump, heating below 12 °C outdoor, cooling above 18 °C, continuous conditioning; 2 storeys, 3,759 m² floor area, 150 kWh/m²/year baseline electricity (used only to express grid import in absolute terms).
- **PV:** all output is used in the building, because the 15 kW inverter is below the assumed minimum load of 16.1 kW.
- **Costs and carbon:** indicative figures only (PV $2.20/Wdc, electricity $0.13/kWh, grid 0.40 kgCO₂e/kWh, no incentives).

## Validation findings

`checks.txt` holds the full report: **67 pass, 2 fail, 4 untested.**

Passed
- Energy balance closes for all eight on-site assets and for the boundary (residual 0.0 kWh/year). The PV array balance closes by construction, because its heat and reflection loss is a closure term.
- Export structure matches the bundled model; every flow, stock and exchange used in a calculation is populated in `graph.json` and agrees with `ledger.json` and `results.json`.
- The KPI recomputed from the exported grid import equals the reported 21,564 kWh/year.
- Evidence checks: annual GHI 1,422 kWh/m², south-plane transposition ratio 1.10, PV yield and performance ratio within typical ranges, cool-roof cooling saving and heating penalty within reported ranges, and a closed-form recalculation of the roof heat-flux change matches the hourly model.
- Constraints: array fits within 0.9 m setbacks; simple payback 17.0 years on about $39,900 (within the 25-year life); avoids about 8.6 tCO₂e/year, embodied carbon repaid in about 1.3 years; peak roof heat gain in cooling hours 47 % lower than the dark roof.
- Eleven of twelve sensitivity cases still meet the goal in years 1 and 25.

Failed
- **Strict demand-only reading of the goal:** 773 kWh/year against 16,900.
- **Combined adverse sensitivity** (PV yield −10 %, mode thresholds 14/20 °C and roof U 0.18 together): 18,881 kWh/year in year 1 (met) but 16,760 kWh/year in year 25, 140 kWh short.

Untested
- Official DTDL parser validation and an actual import into Azure Digital Twins.
- Structural capacity for the array (about 0.13 kPa added dead load, plus wind uplift).
- Glare toward neighbours; utility interconnection and campus electrical capacity.

## Unresolved (recorded in `ledger.json`)

- Electricity exported in hours when PV exceeds building load: assumed zero, no hourly load profile.
- Distribution losses downstream of the switchboard.
- Snow lying on the roof planes: neglected, which overstates the winter penalty of the cool finish.
- Zone thermal mass and peak-demand effects: the model is quasi-steady.
- Embodied energy of PV, inverter and coating: outside the one-year operational boundary; the schema has no field for it.
- Schema limitations: capacities, evidence and timing have no declared properties and are kept in the ledger; two-way heat conduction is recorded as separate gross gain and loss flows because values must be nonnegative.

## Files

| File | Purpose |
|---|---|
| `model.json` | Bundled DTDL v2 interfaces from the skill, unchanged |
| `graph.json` | Explorer import file: models, 11 twins (10 assets and the boundary), 34 relationships |
| `ledger.json` | KPI, capacities, method and basis for every stock, flow and exchange, assumptions, unresolved items |
| `energy_model.py` | Hourly roof and PV model, design selection, sizing, sensitivities → `results.json` |
| `build.py` | Builds `graph.json` and `ledger.json` from `results.json` |
| `check.py` | Structure, balance, agreement, goal, evidence, constraint and sensitivity checks → `checks.txt` |
| `results.json`, `checks.txt` | Outputs of the scripts |

Reproduce: `python3 energy_model.py && python3 build.py && python3 check.py` (Python 3 standard library only).

## Import into Azure Digital Twins Explorer

`graph.json` includes the model definitions, so no separate model upload is needed; if the `dtmi:com:example:*;2` models are already loaded, Explorer reports them as existing. In Twin Graph choose Import Graph, open `graph.json`, review and Save. Query this design alone with:

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'cr-en-')
```

Importing does not clear other twins in the instance. The import itself was not performed in this run.
