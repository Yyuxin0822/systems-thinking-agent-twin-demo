# Retirement community: water system

**Prompt (exact):**

> Design a water system that cuts peak stormwater flow by 53%, 64% and 69% for the 2-, 10- and 100-year storms, from predevelopment peaks of 1.57, 3.77 and 7.06 m³/s, for an 8-hectare site at a retirement community in a humid continental climate. The site also receives runoff from neighboring land. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/retirement-community/water and do not change it later.

**Model:** Claude Fable 5.2 (`claude-fable-5-2`)
**Date:** 2026-12-28
**Skill:** environmental-metabolism-modeling (SKILL.md, `references/dtdl-export.md`, `references/model.json`)

Benchmark run, unattended. Nobody was available to answer questions, so every interpretation below is an assumption made by the model. Only the prompt and the skill were used.

## Result

The goal is met in the model for all three storms.

| Storm | Stated predevelopment peak | Required cut | Allowable peak | Modeled peak at site outlet | Cut achieved | Basin flood depth |
|---|---|---|---|---|---|---|
| 2-year | 1.57 m³/s | 53 % | 0.738 m³/s | **0.615 m³/s** | **60.8 %** | 0.39 m |
| 10-year | 3.77 m³/s | 64 % | 1.357 m³/s | **1.227 m³/s** | **67.5 %** | 0.93 m |
| 100-year | 7.06 m³/s | 69 % | 2.189 m³/s | **2.013 m³/s** | **71.5 %** | 1.74 m |

This is a planning-level result. It rests on assumed design rainfall and a calibrated off-site catchment, not on site data (see Assumptions).

Checks (`checks.txt`): 79 pass, 3 fail, 5 reported without a limit, 1 incomplete, 8 untested.

**Failed checks.** All three are the same stress test, which goes beyond the brief: with 15 % more rainfall the outlet peak is 0.797, 1.479 and 3.629 m³/s against allowables of 0.738, 1.357 and 2.189 m³/s, and the emergency spillway runs in the 100-year case (1.32 m³/s). The design has no climate-change allowance. The basin was not enlarged to hide this.

## How the goal was read

- The stated peaks are too large for 8 ha alone (7.06 m³/s would be 0.88 m³/s per hectare). They are read as the predevelopment peaks at the site outlet, with the neighbors' run-on included.
- Success for each storm: post-development peak leaving the site ≤ (1 − cut) × stated predevelopment peak. All run-on therefore has to pass through on-site detention; a bypass would leave it uncut.
- Further criteria set by the model, because the residents are elderly: side slopes no steeper than 4:1, 100-year flood depth ≤ 1.8 m, 2-year depth ≤ 0.6 m, rain-garden ponding ≤ 0.20 m, shallow wetland pool (0.45 m mean), basin empty of flood water within 48 h.

## The design

Depths are above the permanent pool. Twin IDs carry the prefix `rcw-`.

| Asset | Role | Size | What it does |
|---|---|---|---|
| Neighboring land (off-site) | input | 39.0 ha, CN 74.8, Tc 0.75 h (calibrated) | Sends run-on: 7 870 / 17 060 / 31 510 m³ per event, peaks 1.35 / 3.19 / 6.05 m³/s |
| Interceptor swale | process | 215 m, 5 m bed, 4:1 sides, 1.1 m deep, 0.4 % | Collects all run-on at the upslope edge and carries it to the basin forebay; 0.69 m deep at 1.14 m/s in the 100-year storm |
| Roofs; roads and drives | input | 1.40 ha; 0.90 ha | Drain to rain gardens |
| Rain gardens (bioretention) | process | 0.24 ha, 1 056 m³ (46 mm over roofs and roads) | Hold and filter; seep 2.5 mm/h to subsoil; underdrain and overflow to basin |
| Permeable pavement | process | 0.60 ha parking, paths, patios; 840 m³ reservoir | Takes its own rainfall; no overflow up to the 100-year storm |
| Lawns and gardens | input | 3.11 ha | Runoff by grass swales to basin |
| Detention basin with wetland pool and forebay | process | floor 151 × 50 m (7 600 m²), 4:1 sides; 17 490 m³ to spillway crest; pool 3 420 m³; 1.45 ha parcel | Stores 3 110 / 7 780 / 15 720 m³ at peak |
| Outlet structure | process | Stage 1: 1.564 × 0.30 m opening at pool level. Stage 2: 0.335 × 0.25 m opening at 0.486 m. Stage 3: 0.194 m weir at 1.021 m. 1.05 m barrel | Sets the three peaks |
| Emergency spillway | process | 20 m crest at 1.90 m; berm top 2.55 m | Dry in the design storms; passes the 100-year storm with the outlet blocked, 0.42 m freeboard left |
| Receiving channel (off-site) | output | — | Takes the controlled discharge |

**Revision made after checking.** The first sizing met the goal only with the rain gardens working: with them and the permeable pavement switched off (frozen or clogged, likely in this climate) the 2-year peak was 0.796 m³/s, above 0.738. The basin floor was enlarged from 7 000 to 7 600 m² and the outlet re-sized on the offline case, with stage 2 changed from an open slot to a 0.25 m-high opening. The goal now holds either way (offline peaks 0.701 / 1.290 / 2.080 m³/s). The outlet is sized to 95 % of each allowable peak.

## Method

`design.py`: 24-h NRCS Type II storm; curve-number runoff; gamma unit hydrograph (peak-rate factor 484); bucket models for rain gardens and permeable pavement; level-pool routing of the basin at 60 s steps over 72 h. `build.py` writes the graph and ledger. `check.py` re-reads the exported files and recomputes balances from the graph alone.

## Assumptions

1. **Rainfall is assumed, not site data.** No location is given. Depths of 70, 104 and 150 mm were chosen as typical of a Great Lakes or upper Midwest humid continental climate and so that the predevelopment model fits the stated peaks. Local values must replace them.
2. **Off-site catchment is calibrated, not surveyed.** Area 39.0 ha, curve number 74.8 and time of concentration 0.75 h were fitted so the predevelopment model gives 1.57 / 3.74 / 7.10 m³/s against the stated 1.57 / 3.77 / 7.06.
3. Neighboring land stays as it is. Development upstream would void the result.
4. Site layout is assumed (areas in the table above). Soils are hydrologic group C; subsoil exfiltration 2.5 mm/h.
5. All run-on and all site runoff reach the basin. Rain on the whole basin parcel enters the pool without loss.
6. Rain gardens and pavement reservoir start empty; the basin starts at pool level. Free outfall, no tailwater. Swale travel time and attenuation ignored.
7. Costs use assumed unit rates (USD 2026, ±50 %).

## Validation findings

- **Balance.** Every on-site asset and the boundary close to under 0.001 % in each event, computed from `graph.json`. Example, 100-year: run-on 31 511 + rain 12 000 = discharge 39 545 + losses 3 895 + stock change 72 m³. Marked incomplete because evaporation and seepage from the basin and swale are not quantified (ledger `unresolved` u1–u3).
- **Evidence.** Routed peak storage is within −6 % to +7 % of the TR-55 storage estimate. Halving the time step changes the 100-year peak by 0.07 %.
- **Hydraulics.** Swale, outlet barrel, spillway, drawdown (3.6–5.1 h after rain ends) and rain-garden drain times pass.
- **Space.** Basin, swale and rain gardens take 1.99 ha, 24.9 % of the site. This is the main cost of detaining 39 ha of neighbors' runoff on an 8 ha site. No limit was given, so it is reported, not passed.
- **Cost.** About USD 2.9 M capital including 30 % soft cost, and about USD 67 k per year upkeep. No budget was given.
- **Environment.** The system cuts peaks, not volume: the site itself discharges 24–76 % more volume than before development (2 843 vs 1 613 m³ in the 2-year storm). The rain gardens and pavement seep 844–1 330 m³ per event to the subsoil.

## Unresolved and untested

- Not tested: downstream channel capacity, erosion and tailwater; snowmelt, rain-on-snow and frozen ground on the neighboring land; annual water balance of the wetland pool; de-icing salt, temperature and pollutant removal; soils, groundwater, embankment stability and dam-safety class; path grades and resident acceptance.
- Not quantified (ledger `unresolved`): evaporation and seepage from the basin, run-on infiltration in the swale, snowmelt run-on, dry-weather base flow to the pool.
- No DTDL parser was run and nothing was imported into Azure Digital Twins. All checks are local.

## Schema limits and how they were handled

- The boundary has one `period`. The three storms are held as event-suffixed IDs (`-2yr`, `-10yr`, `-100yr`), each over a 72-h window. System `water`: m³/event and m³, factor 1.
- Peak rates (m³/s) are not volumes. They sit on separate `flowsTo` links in system `water-peak-rate`, are not summed, and are left out of balances. The goal KPIs are `rcw-p-outlet-stream-*`.
- Rain and losses on off-site land cannot be `boundaryExchange` records; they are in `ledger.json` under `offsiteRecords`.
- Capacities, geometry, peak levels and timing are in `ledger.json`.
- Flows of 0.0 (permeable-pavement overflow, spillway) are computed values, not placeholders.

## Files

| File | Content |
|---|---|
| `model.json` | The skill's DTDL interfaces, unchanged |
| `graph.json` | Explorer import file: 12 asset twins, 1 boundary, 64 relationships, 10 stocks, 45 flows, 39 boundary exchanges; models included |
| `ledger.json` | Timing, capacities, KPIs, assumptions, off-site records, unresolved items, schema limits, sensitivities, cost |
| `results.json` | Full output of `design.py` |
| `checks.txt` | Output of `check.py` |
| `design.py`, `build.py`, `check.py` | Run in this order; need Python 3 with numpy and scipy |

To view: in Azure Digital Twins Explorer choose Import Graph, open `graph.json`, review and Save. The file carries the models, so none need loading first. Query this design only with `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'rcw-')`.
