# Industrial riverfront: water system

**Prompt (exact):**

> Design a water system that treats up to 2,400 m³/day of polluted river water from Grade V to Grade II (China's surface water quality standard) for a 14-hectare former industrial riverfront in a humid subtropical climate. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/industrial-riverfront/water and do not change it later.

**Model:** Claude Fable 5.2 (`claude-fable-5-2`)
**Date:** 2026-12-28
**Skill:** environmental-metabolism-modeling (SKILL.md, `references/dtdl-export.md`, `references/model.json`)

Unattended benchmark run. Nobody was available for questions, so every interpretation below is an assumption made by the model. Only the prompt and the skill were used: no memory, past chats, project files, other cases in this repo, or web lookups. Standard limits and rate constants are recalled textbook values and were not re-verified against their sources in this run.

## Result

| | |
|---|---|
| Goal | Outlet water meets GB 3838-2002 Grade II in every month, at the full 2,400 m³/day, with influent at the Grade V limit |
| Central case | **Met** for all seven modelled parameters (table below) |
| Tightest margin | Permanganate index 3.35 vs 4 mg/L (16 %) |
| Robustness | **Not met.** With all rate constants ×0.6, background concentrations ×1.5 and fixed removals ×0.7 together, five parameters exceed Grade II. One-at-a-time, permanganate index fails in all three cases and TP in one |
| Total nitrogen | 1.81 mg/L. Above the 0.5 mg/L Grade II limit, which GB 3838 applies to lakes and reservoirs only. Outside the goal, reported as a failed informational check |
| Local checks | 40 pass, 5 fail, 8 items untested (`results/check_report.json`) |

Worst-month outlet quality at 2,400 m³/day:

| Parameter | Influent (Grade V limit) | Outlet, worst month | Grade II limit | Result |
|---|---|---|---|---|
| CODCr, mg/L | 40 | 8.93 | 15 | pass |
| BOD5, mg/L | 10 | 1.65 | 3 | pass |
| NH3-N, mg/L | 2.0 | 0.26 (January, 5 °C) | 0.5 | pass |
| TP, mg/L | 0.4 | 0.050 | 0.1 | pass |
| Fecal coliform, CFU/L | 40,000 | 3.2 | 2,000 | pass |
| Permanganate index, mg/L | 15 | 3.35 | 4 | pass (derived from CODCr) |
| Dissolved oxygen, mg/L | 2 | 6.82 (July) | ≥ 6 | pass |
| TN, mg/L (informational) | 2.0 | 1.81 | 0.5 (lakes only) | fail |

## Goals and how they were defined

- **Water quality (the stated goal).** "Grade V to Grade II" is read as: river water arriving at the Grade V upper limit of each modelled GB 3838-2002 Table 1 item leaves at or below the Grade II limit, in the worst month, not only on annual average. River limits are used for TP. Modelled items: CODCr, BOD5, NH3-N, TP, fecal coliform, dissolved oxygen, and the permanganate index derived from CODCr.
- **Total nitrogen.** The Table 1 TN limit is marked for lakes and reservoirs, and the treated water returns to a river, so TN is tracked and reported but is not part of the goal.
- **Capacity.** "Up to 2,400 m³/day" is read as design capacity. The year is modelled at 2,400 m³/day every day (876,000 m³/year), which is the hardest case.
- **Space.** Treatment assets, with berms and access, take no more than 60 % of the 14 ha, so the site can still work as a public riverfront. The surface wetland doubles as park.
- **Resource use.** Electricity at or below 0.30 kWh per m³ treated.
- **Social and brownfield criteria (qualitative, not modelled).** All cells lined so river water does not reach former industrial soils; treated water visible to the public at the surface wetland and outfall cascade; deep or mechanical assets (forebay, filter house, blower house) fenced; shallow planted edges on public water.

## The design

One lift from the river, gravity through four lined stages, a second lift through a small filter house, then a cascade back to the river.

| # | Asset (twin) | Size | Job |
|---|---|---|---|
| 1 | Intake pump station `irw-intake-pump-station` | 2,400 m³/day, 5.5 m head | Screen and lift river water |
| 2 | Settling forebay `irw-settling-forebay` | 2,400 m² × 2 m, 2.0 days | Settle solids and particle-bound P; receives filter backwash; dredged yearly |
| 3 | Aerated wetland beds `irw-aerated-wetland` | 10 cells, 20,000 m², 1 m gravel, 0.12 m/day | Nitrify ammonia through winter, oxidise BOD and COD; 4 kW blowers |
| 4 | Brick-media wetland beds `irw-brick-wetland` | 8 cells 60 m × 25 m, 12,000 m², 0.6 m | Sorb phosphorus on crushed brick from site demolition; polish BOD |
| 5 | Surface-flow wetland `irw-surface-wetland` | 26,000 m², 0.5 m, 5.4 days | Pathogen die-off, nutrient polishing, habitat and public landscape |
| 6 | Ozone-biofilter house `irw-filter-house` | 100 m³/h; 2 mg/L ozone, 2 mg Fe/L, GAC/sand filters | Final barrier for organics, phosphorus and coliforms; clearwell for reuse |
| 7 | Outfall cascade `irw-outfall-cascade` | 6 steps × 0.3 m | Re-aerate to above 6 mg/L and return water to the river |
| 8 | Park irrigation network `irw-irrigation-network` | 4 ha planting, 4,000 m³/year | Reuse of treated water, July to October |

Off-site twins: river at the intake, river below the outfall, electricity grid, coagulant supplier, sludge disposal facility, composting facility. `irw-site` is the container and `irw-boundary` the spatiotemporal boundary (the 14 ha site, operating year 3, 365 days).

Annual totals from the exported graph:

| Quantity | Value |
|---|---|
| River water abstracted | 876,000 m³ |
| Treated water returned to the river | 877,975 m³ (rain on the cells slightly exceeds evapotranspiration and seepage) |
| Treated water reused for irrigation | 4,000 m³ |
| Total hydraulic residence time | 12.1 days |
| Treatment footprint with berms | 76,190 m² = 54 % of the site |
| Electricity | 102 MWh/year = 0.116 kWh/m³ (about 58 t CO₂/year at 0.57 kg/kWh) |
| Dredged sediment | 33.7 t dry solids/year, plus 1.8 t iron |
| Harvested plants | 44.5 t dry matter/year |
| Brick media phosphorus life | 17.7 years (2,160 kg capacity, 122 kg/year) |

## How it was calculated

`scripts/design.py` runs a monthly steady-state model and sums it to one year.

- Wetland cells: first-order areal P-k-C* model (tanks in series), `C_out = C* + (C_in − C*)(1 + k/(P·q))^−P`, with `k` corrected for monthly water temperature.
- Forebay and filter house: fixed removal fractions. Brick-bed phosphorus: fixed 50 % sorption, checked against media capacity.
- Each cell has a water balance (inflow + rain − evapotranspiration − liner seepage) and receives atmospheric N and P deposition.
- The filter backwash (2 % of flow) returns to the forebay; the loop is solved by iteration each month.
- Dissolved oxygen at the outfall uses the Gameson weir formula, starting from an assumed 3 mg/L leaving the biofilters.
- Removed mass is assigned to a destination: dredged sediment, harvested plants, media or sediment retention (stocks that grow each year), or an in-asset sink such as oxidation, nitrification, denitrification or die-off.

`scripts/check.py` reads only the exported files and re-derives every balance from `graph.json`.

## Design revisions made during the run

| Iteration | Change | Worst-month finding that drove it |
|---|---|---|
| 1 | Passive vertical-flow beds, UV and plain biofilter | NH3-N 0.82 mg/L in January (limit 0.5); permanganate index 4.71 (limit 4); TP 0.095 |
| 2 | Forced aeration of the gravel beds | NH3-N 0.33; TP still 0.095 with a 5 % margin |
| 3 | Ferric contact filtration ahead of the filters | TP 0.051; permanganate index still 4.71 |
| 4 | Ozone ahead of the biofilters, replacing UV | Permanganate index 3.53; NH3-N 0.58 when rate constants are cut to 60 % |
| 5 (final) | Aerated beds enlarged from 16,000 to 20,000 m² | NH3-N 0.26 central, 0.49 with rate constants at 60 %; footprint 51 % → 54 % |

Also widened the brick cells from 50 m to 60 m after the first Darcy check gave no margin (capacity 2,400 → 2,880 m³/day).

## Validation findings

**Pass (local checks):** graph structure and model references; unit consistency across 11 systems; ledger agrees with graph on all 179 records; all 72 asset-by-system balances and all 11 boundary balances close (worst relative residual 1e-12); outlet concentrations recomputed from exported flows match the calculation; hydraulic loading, residence time, Darcy capacity of the brick beds, oxygen supply, media life, clogging rate, footprint and energy intensity.

**Fail:**

1. Robustness, combined pessimistic case: CODCr 16.1, BOD5 3.10, NH3-N 0.52, TP 0.122, permanganate index 6.02. No reduced flow down to 100 m³/day restores compliance, because background concentrations, not loading, set the floor.
2. Robustness, rate constants ×0.6: permanganate index 4.18.
3. Robustness, background concentrations ×1.5: permanganate index 4.22.
4. Robustness, fixed removals ×0.7: TP 0.101, permanganate index 4.12.
5. Total nitrogen against the lake limit: 1.81 vs 0.5 mg/L (informational).

The design meets Grade II on central assumptions but is not robust to them. The permanganate index is the weak point: it rests on an assumed constant CODMn/CODCr ratio and an assumed 40 % removal in the ozone-biofilter step. A pilot or river sampling campaign should settle those two numbers before the design is relied on.

**Untested:** official DTDL parser validation; import into Azure Digital Twins; calibration against measured data; the GB 3838 items not modelled (pH, metals, oils, phenols and others); flood level and river stage; soil and groundwater contamination and liner integrity; cost; wetland methane and nitrous oxide; storm shock loads and day-to-night oxygen swings.

## Assumptions

- **Standard limits (recalled, GB 3838-2002 Table 1):** Grade V / Grade II in mg/L: CODCr 40 / 15, BOD5 10 / 3, NH3-N 2.0 / 0.5, TP 0.4 / 0.1 (rivers), TN 2.0 / 0.5 (lakes), permanganate index 15 / 4, DO ≥ 2 / ≥ 6; fecal coliform 40,000 / 2,000 per litre.
- **Influent:** every modelled item at its Grade V limit all year; suspended solids 60 mg/L (not a GB 3838 item). Other Table 1 items are assumed already within Grade II.
- **Climate:** a generic monsoon-influenced humid subtropical year, not a specific city: monthly mean air temperature 4.5 to 28.5 °C, rainfall 1,170 mm, reference evapotranspiration 990 mm. Water temperature equals air temperature with a 5 °C floor.
- **Rate constants:** central values of the Kadlec and Wallace type for surface-flow and subsurface wetlands; aerated-bed ammonia k₂₀ = 150 m/year with θ = 1.03 is the least certain. Full list in `scripts/design.py` (`UNITS`).
- **Filter house:** removals of COD 40 %, BOD5 30 %, NH3-N 20 %, TP 60 %, solids 70 %, coliforms 99.5 %.
- **Permanganate index:** 0.375 × CODCr throughout (the ratio of the two Grade V limits).
- **Other:** liner seepage 0.1 mm/day; deposition 25 kg N and 0.5 kg P per hectare per year; plant harvest capped at 60 % of modelled N and P removal; crushed brick sorbs 0.5 g P/kg and is 40 % of the bed; pump efficiency 0.65; ozone 15 kWh/kg; blower air for three times peak oxygen demand at 4 % transfer.
- **Accounting period:** operating year 3. Growing stocks open at two years' accumulation and close at three. The forebay is dredged at the end of November, so it holds December's deposit at both ends of the year.

## Unresolved and schema limitations

Recorded in `ledger.json` under `unresolved` and `schemaLimitations`:

- Not quantified: flood overtopping, untreated Table 1 items, contaminant release from site soils, wetland greenhouse gases, site runoff into the cells, cost.
- BOD5, COD, NH3-N and coliforms are consumed or produced inside assets. The schema has no transformation record, so each sink or source is a `boundaryExchange` on the asset, named for what it is.
- Capacities, concentrations and monthly values have no schema field and are kept in the ledger and `results/calc_results.json`.
- NH3-N is part of TN and BOD5 part of COD; they are balanced separately and never added.
- Blower air is spread thinly over 20,000 m² (about 0.02 m³/m²·h); even distribution is assumed, not checked.

## Files

| File | Content |
|---|---|
| `model.json` | Bundled DTDL v2 interfaces, unchanged from the skill |
| `graph.json` | Azure Digital Twins Explorer import file: 16 twins, 164 relationships (99 flows, 56 boundary exchanges, 8 containment, 1 boundedBy), 24 stocks; models included |
| `ledger.json` | Units per system, basis and timing of every stock, flow and exchange, capacities, KPIs, unresolved items |
| `scripts/design.py` | Calculation and export |
| `scripts/check.py` | Structure, ledger, balance, goal, engineering and robustness checks |
| `results/calc_results.json` | Monthly outlet and stage concentrations, sizing checks, design history, sensitivity |
| `results/check_report.json` | Every check with its status, plus all asset and boundary balances |

Reproduce with `python3 scripts/design.py && python3 scripts/check.py` (Python 3, standard library only).

**Import:** in Azure Digital Twins Explorer choose Import Graph, open `graph.json`, review and save. The file carries the model definitions, so nothing needs uploading first. To see only this design: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'irw-')`. This import was not performed in this run.
