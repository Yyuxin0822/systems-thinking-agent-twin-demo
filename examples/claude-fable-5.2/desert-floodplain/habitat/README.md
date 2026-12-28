# Desert floodplain habitat system

**Prompt (exact):**

> Design a habitat system that reaches 90% plant survival for a 142-hectare river floodplain with saline soils and invasive salt cedar, in a hot desert climate. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/desert-floodplain/habitat and do not change it later.

**Model:** Claude Fable 5.2 (`claude-fable-5-2`)
**Date:** 2026-12-28
**Skill:** `environmental-metabolism-modeling` (SKILL.md, `references/dtdl-export.md`, `references/model.json`)

## Result

**The 90 % goal is not met on its literal reading.** Modelled survival of the plants installed in the first planting is **87.3 %** at the end of the third growing season (72,375 of 82,950 plants).

If dead plants are replaced one for one in years 2 and 3, as planting contracts usually require, live stocking at the final census is **96.8 %** of the planted number (80,265 live plants). That is a different measure, and I report it as secondary, not as the goal.

The gap is not a salinity or water problem: after leaching and species matching, salinity costs about 1 % of plants or less in every species except cottonwood (2.4 %). The gap is the ordinary loss of transplanted nursery stock (about 6.5 % over three years for deep-pot stock) plus small herbivory, irrigation-failure, flood and competition losses. Those rates are assumptions, not site data.

## How the goal was defined

The brief gives no survey, monitoring period or definition of survival. I fixed these before running the model:

| Item | Definition |
|---|---|
| KPI-1 (primary, the goal) | Plants of the first planting alive at the September 2030 census ÷ plants installed in February–March 2028, whole site. Replacements earn no credit. Target ≥ 0.90. |
| KPI-1a–d (added criterion) | The same, for each block, so a robust block cannot hide a failing one. Target ≥ 0.90. |
| KPI-2 (secondary) | Live plants at the census, originals plus replacements ÷ plants in the first planting. Target ≥ 0.90. |
| KPI-3 (for transparency) | Live plants ÷ every plant ever installed. |
| Accounting period | 1 Oct 2027 – 30 Sep 2030, three water years. All graph flows are totals over this period. |
| Boundary | The 142 ha site: land surface and root zone (0.9 m; 0.4 m in the wet meadow). The river, groundwater below the root zone, the nursery and the compost facility are outside. |
| Requested system | `habitat`, counted in plants. Water, salt, biomass, energy and materials are supporting systems. |

Seeded cover, bird use and cultural value are not counted in the survival KPI. They are listed as qualitative criteria under "Not tested".

## The design

The site is split by depth to groundwater and soil salinity, and each block gets species that tolerate its soil after treatment.

| Block | Area | Opening soil salinity (ECe) | Treatment | Planting | Plants |
|---|---|---|---|---|---|
| A Cottonwood–willow forest | 22 ha | 6 dS/m | Flood-leach 0.41 m of water to 2 dS/m; flood irrigation in bermed cells | Fremont cottonwood, Goodding willow, coyote willow, mule-fat; rooted deep-pot stock set to the capillary fringe; 600/ha | 13,200 |
| B Mesquite bosque | 45 ha | 12 dS/m | Leach planting strips (30 % of area) with 0.32 m to 5 dS/m; dual-emitter drip | Honey and screwbean mesquite, quailbush, wolfberry, arrowweed; 550/ha | 24,750 |
| C Saltbush scrub | 50 ha | 22 dS/m | Spot-leach planting basins (15 % of area) with 0.30 m to 9.9 dS/m; dual-emitter drip | Four-wing saltbush, quailbush, alkali sacaton, iodine bush; 500/ha | 25,000 |
| D Saltgrass wet meadow | 10 ha | 15 dS/m | Flush 0.15 m to 6 dS/m; flood irrigation | Saltgrass, alkali bulrush, Baltic rush plugs; 2,000/ha | 20,000 |
| Retained saltcedar | 9 ha | – | Left as bird refuge until native canopy develops (phase 2) | – | – |
| Tracks, pond, yard, PV, bank setback | 6 ha | – | – | – | – |

Supporting assets:

- **Saltcedar stand:** 86 of 95 ha cleared in October–November 2027 by whole-plant extraction with cut-stump and resprout herbicide follow-up. Of 1,892 t dry matter removed, 1,039 t of stem wood becomes chip mulch around woody plants and 853 t goes to an off-site compost facility.
- **Water:** a solar pump station lifts river water to a 3,000 m³ lined pond, which feeds flood turnouts and drip laterals. Diversion is 492,000 m³ in year 1 (leaching plus irrigation), 328,000 m³ in year 2 and 225,000 m³ in year 3, 1.04 million m³ in total. Irrigation tapers as roots reach groundwater.
- **Energy:** a 52 kWp PV array drives the pumps directly; the pond is the storage. Pumping uses 103 MWh over three years.
- **Protection:** 6.34 km of exclusion fence, steel beaver cages on 10,560 riparian trees, mesh shelters on 52,390 container plants (37 t of materials).
- **Plant supply:** an off-site contract nursery ships 84,643 plants for the first planting and 8,809 for replacements through an on-site hardening yard (2 % culled).

Schedule: clear saltcedar Oct–Nov 2027 (outside nesting season), leach Dec 2027–mid Feb 2028, plant 15 Feb–31 Mar 2028, replace dead plants Feb 2029 and Feb 2030, census Sep 2030.

## Design revisions

| Revision | What changed | Cohort survival | Stocking |
|---|---|---|---|
| Rev 0 | Clear saltcedar and plant; single-emitter drip; no leaching, unrooted poles, no fence | 65.0 % | 92.7 % |
| Rev 1 | Add pre-plant leaching (block A to 3 dS/m), exclusion fence and shelters | 84.0 % | 96.0 % |
| Rev 2 (final) | Leach block A to 2 dS/m, rooted deep-pot trees instead of poles, dual emitters with soil-moisture telemetry | 87.3 % | 96.8 % |

The first sizing pass also failed one engineering check (drip booster 100 m³/h against a peak day needing 105 m³/h over 8 h). The booster was raised to 120 m³/h and the PV array from 48 to 52 kWp. Rev 2 uses 13 % more river water than Rev 0.

## Validation

`check.py` reads only the exported files. All 67 export, ledger and balance checks pass, including 32 balances (every on-site asset and the site boundary, for each of the six systems). Design checks from `design.py`: 26 pass, 8 fail, 6 untested.

**Failed checks**

| Check | Value | Limit |
|---|---|---|
| KPI-1 cohort survival, whole site | 0.8725 | ≥ 0.90 |
| KPI-1a block A | 0.8596 | ≥ 0.90 |
| KPI-1b block B | 0.8793 | ≥ 0.90 |
| KPI-1c block C | 0.8798 | ≥ 0.90 |
| KPI-1d block D | 0.8635 | ≥ 0.90 |
| KPI-3 survival of all plants ever installed | 0.8764 | ≥ 0.90 |
| MC-1 probability that cohort survival ≥ 0.90 | 0.029 | ≥ 0.5 |
| ST-1 cohort survival if one flood kills 25 % of blocks A and D | 0.7863 | ≥ 0.90 |

The Monte Carlo run (4,000 draws on assumed ranges, not data) puts cohort survival at 76–90 % (5th–95th percentile, median 85 %) and stocking at 95–97 %. Under the flood stress test stocking falls to 87 %, so one damaging flood breaks the secondary measure too.

**Passed:** KPI-2 stocking (0.9676); root-zone salinity below the least tolerant species' threshold in every block and year; leaching drainage positive; evapotranspiration below reference ET; areas sum to 142 ha; infrastructure fits in 6 ha; pump, pond and PV sizing for the peak summer day and the leaching season; mulch demand below removed biomass; clearing scheduled outside nesting season.

**Not tested** (recorded as `untested` in `ledger.json`)

- Whether the river diversion fits a water right. No river flow or permit is given.
- Whether groundwater stays within root reach once irrigation stops (582,000 m³ of uptake assumed in year 3).
- Where the leached salt goes. About 1,930 t is moved below the root zone, not out of the floodplain.
- Cost. No budget or unit costs.
- Tribal and community consultation, and herbicide practice near water.
- Habitat value itself (bird use, canopy structure). The model counts plants only.

**Not done:** validation with the official DTDL parser, and import into Azure Digital Twins. The checks here are local.

## Assumptions

Nobody was available to answer questions, so every site value is an assumption, labelled in `ledger.json` under `assumptions`. None is measured and none was checked against a dataset in this run.

- **Climate:** reference ET 1.9 m/yr, rain 0.09 m/yr, pond evaporation 2.2 m/yr.
- **River:** regulated, salinity 1.1 dS/m, diversion allowed.
- **Site:** zoning by depth to groundwater (0.3 m to more than 3.5 m) and opening salinity (6–22 dS/m); saltcedar covers 95 ha at 22 t dry matter/ha; loam soils.
- **Leaching:** Hoffman relation with k = 0.15 for intermittent ponding; 10 % of leaching water evaporates.
- **Salinity response:** each species survives fully up to a threshold and dies off linearly to a lethal value; soil salinity varies within a block (lognormal, coefficient of variation 0.4). Thresholds are my reading of commonly reported tolerance ranges.
- **Mortality rates:** deep-pot stock 4 %, 1.5 %, 1 % in years 1–3; plugs 5 %, 1 %, 0.5 %; herbivory 0.5 %/yr behind fence and shelters; drip failure 1 %, 0.5 %, 1 % with dual emitters; flood 1 %/yr in blocks A and D; competition 0.5 %/yr.
- **Replacement rule:** dead plants are replaced one for one; where salt killed the plant, the block's most tolerant species is used.
- Plant counts in the model are expected values, so stocks are not whole numbers.

## Unresolved quantities and schema limits

Seven quantities could not be estimated and are listed under `unresolved` in `ledger.json`: permitted diversion, salt build-up at the capillary fringe, machinery fuel, irrigation and PV material mass, lateral salt movement into planting strips, natural recruitment and saltcedar reinvasion, and cost.

Schema limits, also in `ledger.json`:

- A stock record has no `system` field, though one twin holds plants, water, salt and mulch. The mapping is in the ledger.
- Mortality and yard culls are losses inside an asset. The schema has no record for that, so they are exported as `boundaryExchange` outflows.
- Stock and flow records carry no dates or capacities. Those are in the ledger, with each flow split by water year.

## Files

| File | Contents |
|---|---|
| `model.json` | DTDL interfaces, copied unchanged from the skill |
| `graph.json` | Azure Digital Twins Explorer import file: 16 twins (1 boundary, 15 assets), 79 relationships, 24 stocks, 33 flows, 43 boundary exchanges; models included |
| `ledger.json` | Assumptions, timing, capacities, results, design checks, unresolved items, schema limits |
| `design.py` | Calculation, survival model, Monte Carlo, and export of `graph.json` and `ledger.json` |
| `check.py` | Independent checks on the exported files; writes `check_report.json` |
| `check_report.json` | Check results and all balances |

To reproduce: `python3 design.py && python3 check.py` (Python 3, standard library only).

To import: in Azure Digital Twins Explorer, open Twin Graph, choose Import Graph, select `graph.json`, review and Save. The file carries the models, so none need uploading first. All IDs start with `dfh-`; to see only this design, run `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'dfh-')`.
