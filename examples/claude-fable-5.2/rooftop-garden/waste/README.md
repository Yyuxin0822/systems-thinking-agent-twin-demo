> **Prompt (exact):** Design a waste system that diverts 4.7 t/year of food waste from landfill for a 560 m² rooftop garden that receives food waste from three local cafes, in a humid subtropical climate. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/rooftop-garden/waste and do not change it later.
>
> **Model:** Claude Fable 5.2 (`claude-fable-5-2`) · **Date:** 2026-12-28 · **Skill:** environmental-metabolism-modeling (SKILL.md, `references/dtdl-export.md`, `references/model.json`)

# Rooftop garden waste system: on-roof composting of cafe food waste

**Result: goal met in the model.** 4.726 t/year of food waste is diverted from landfill (goal 4.7; margin +0.026 t). The independent check script reports 67 passed, 0 failed, 3 provisional (structural, on an assumed roof capacity) and 8 untested items. Nobody was available to answer questions, so every gap in the brief was filled with a stated assumption (below).

## Goal and KPIs

| KPI | Definition | Target | Modelled | Status |
|---|---|---|---|---|
| KPI-1 (the goal) | Food waste delivered by the three cafes minus food lost to landfill with rejected contaminants, wet mass, over the 52-week accounting period, measured at the roof boundary | ≥ 4.7 t/year | 4.7258 t/year | pass |
| KPI-2 | Nothing from the process goes to landfill except sorting rejects | only rejects | 0.121 t/year rejects (0.097 contaminants + 0.024 adhering food) | pass |
| KPI-3 | All finished compost is used on the roof | 100 % | 1.627 t applied + 0.086 t in store (year 1) | pass |
| KPI-4 | Compost dose on beds | ≤ 10 kg/m²/year | 5.4 (year 1), 7.5 (steady state) | pass |
| KPI-5 | Compost yard footprint | ≤ 5 % of roof (28 m²) | 21.6 m² (3.9 %) | pass |

"Diverted" is read as: food waste that enters the on-roof process instead of the cafes' general-waste bins. Food still inside the composter at year end counts as diverted; food stuck to rejected packaging does not.

## Design

Source-separated cafe organics are composted on the roof in an enclosed, powered vessel, cured under cover, screened, and used on the garden's own beds. Enclosed equipment was chosen over open bins because of the climate: hot humid summers and heavy rain mean odour, flies, rodents and waterlogging are the main risks.

| Twin (`rgw-` prefix) | Role | What it is |
|---|---|---|
| `cafe-a`, `cafe-b`, `cafe-c` | input, off-site | Cafe kitchens. Staff fill sealed 60 L caddies, bring them up by hand cart, and wash the caddies in their own sinks (no wash water on the roof) |
| `chip-depot` | input, off-site | Arborist wood chips, delivered every 4 weeks |
| `building-panel` | input, off-boundary | Power for drum drive and exhaust fan |
| `receiving` | process | Scale, sorting table, 4 × 60 L caddies, ≤ 2-day hold |
| `bulking-store` | process | 1.2 m³ covered bin: fresh chips plus recycled screen overs |
| `composter` | process | Insulated rotary drum, 1.6 m³ gross, 4 weeks retention |
| `biofilter` | process | 0.3 m³ media box on the drum exhaust |
| `curing-bays` | process | 3 × 0.8 m³ covered, mesh-lined bays, 8 weeks |
| `screen` | process | 10 mm hand trommel; overs go back as bulking agent |
| `compost-store` | process | 0.75 m³ lidded bin |
| `beds` | output | 300 m² growing beds; also send trimmings back to the composter |
| `landfill` | output, off-site | Receives sorting rejects only |
| `site`, `boundary` | — | The 560 m² roof and its 52-week accounting boundary |

### Year-1 flows (wet mass, t/year; all in `graph.json`)

| Flow | t/year |
|---|---|
| Food waste delivered (3 × 1.5833) | 4.7500 |
| Contaminants delivered → rejected to landfill | 0.0969 |
| Food lost with rejects → landfill | 0.0242 |
| Sorted food waste → composter | 4.6998 |
| Garden residues → composter | 0.3000 |
| Fresh wood chips delivered / dosed | 1.4528 / 1.3508 |
| Recycled overs dosed | 0.5744 |
| O₂ taken up (vessel + curing) | 0.8704 + 0.2578 |
| CO₂ released (vessel + curing) | 1.1971 + 0.3546 |
| Water vapour released (vessel + curing) | 2.3578 + 0.9505 |
| Vessel → curing | 3.9183 |
| Curing → screen | 2.3029 |
| Screen → overs / → finished compost | 0.5895 / 1.7135 |
| Compost applied to beds | 1.6270 |
| Electricity | 484 kWh/year |

Year 1 starts from empty vessels, so 1.12 t is still in process at year end (receiving 0.026, bulking bin 0.117, composter 0.322, curing 0.568, compost store 0.086). In steady state (year 2, in `ledger.json` → `projections`) the system yields 2.25 t/year of compost and needs 1.27 t/year of fresh chips. Nitrogen is exported as its own supporting system (kg/year): 35.6 kg N arrives in food waste, 11.6 kg is lost as gas, 20.4 kg reaches the beds in year 1.

## Validation and revision

- **Revision 1 (goal).** With intake set to exactly 4.70 t/year, 0.024 t of food leaves with rejected packaging and only 4.676 t is diverted: goal not met (`iteration1_intake_4.70.txt`). Intake was raised to 4.75 t/year. The goal itself was not changed.
- **Revision 2 (co-optimisation).** Screen overs are recycled as bulking agent, which cuts fresh chip import from about 1.6 to 1.27 t/year in steady state and leaves no woody residue to dispose of.
- **A bug the checks caught.** The first export had nitrogen stocks for the composter and curing bays in tonnes instead of kg; the asset and boundary nitrogen balances failed. The export was fixed and the balances now close.
- **Balances.** Every on-site asset and the boundary close for wet mass (residual ≤ 2 g), nitrogen and electricity. Boundary: 2.7467 t net inflow = 2.7467 t stock increase.
- **Recipe.** Feed moisture 62 %, C:N 30.4–32.2, bulking ratio 0.39 t per t of food and green waste.
- **Physics.** Evaporation needs 45 % (vessel) and 62 % (curing) of the heat released by degradation, so the drying assumed is energetically possible. Evaporation itself is a water-balance closure to moisture setpoints, not a measured value.
- **Capacity.** At steady-state peak × 1.25: composter 75 % of working volume, curing 70 %, bulking bin 88 %, compost bin 40 %, caddies 27 %.
- **Beds.** Estimated plant-available nitrogen 13.7 g/m²/year (cap 20). Total nitrogen applied is high, about 91 g/m²/year; long-term build-up and leaching to roof drainage are not tested.
- **Structure (provisional).** 3.4 kPa under the composter, 2.7 under curing, 2.4 under the bulking bin, against an assumed 4.8 kPa allowance. The real roof capacity is unknown.

**Failed checks:** none in the final design. **Not tested:** pathogen kill temperature, odour and vermin, the cafes' actual supply and contamination rate, labour and cost, storm tie-down, long-term nitrogen build-up, greenhouse-gas benefit (indicative 0.9–3.1 t CO₂e/year from generic factors only), and Azure import.

## Assumptions (full list with values in `ledger.json` → `assumptions`)

- The cafes can supply 4.75 t/year (13 kg/day in total), split equally; their total waste generation is not known.
- Contaminants are 2 % of delivered mass; rejected items carry 25 % of their mass as food.
- Food waste: 75 % moisture, C:N 16. Wood chips: 20 % moisture. Garden residues: 0.30 t/year, added because a garden composter will take them; they are not counted toward the goal.
- Dry-matter loss: 65 % of food and green waste, 15 % of wood; gaseous nitrogen loss 30 %; all carbon loss booked as CO₂ using cellulose stoichiometry.
- 300 m² of the 560 m² is growing bed.
- Accounting period is 52 operating weeks (2027-01-04 to 2028-01-02), constant weekly deliveries; a 1.25 peaking factor covers seasonal swings.
- "Humid subtropical" is used qualitatively (covered and enclosed equipment, short holding times, year-round compost use). No city was given, so no climate dataset was used.

## Unresolved (in `ledger.json` → `unresolved`)

In-bed breakdown of applied compost (UNR-1); nitrogen leaving beds in crops and drainage (UNR-2); cafe waste not captured (UNR-3); methane and nitrous oxide share (UNR-4); roof load capacity (UNR-5); collection transport effort (UNR-6); leachate, returned to the drum by design (UNR-7). Schema limitations SL-1 to SL-3 are recorded in the ledger: one period only, no composition or capacity fields, no system field on stocks.

## Files

| File | Content |
|---|---|
| `model.json` | Bundled DTDL v2 interfaces, unchanged from the skill |
| `graph.json` | Explorer import file: models, 16 twins, 48 relationships, 13 stocks, 36 flows, 10 boundary exchanges |
| `ledger.json` | Assumptions, capacities, timing, ledger copy of graph values, year-2 projections, unresolved items, schema limitations |
| `design_calc.py` | Weekly simulation; writes `graph.json` and `ledger.json` |
| `check_design.py` | Independent checks from the exported files only; writes `check_report.json` |
| `check_report.json` | All 78 check results and balance tables |
| `iteration1_intake_4.70.txt` | Output of the rejected first iteration |

Reproduce: `python3 design_calc.py && python3 check_design.py` (Python 3, standard library only).

## Azure Digital Twins Explorer

`graph.json` includes the model definitions, so no prior model upload is needed: in Twin Graph choose Import Graph, open `graph.json`, review, Save. Query this design only with `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'rgw-')`. Checks here were local only (JSON structure, model references, IDs, endpoints, containment, ledger agreement, balances). The official DTDL parser and an actual import were not run, and the file format could not be re-verified against the live Explorer documentation in this run (the page fetch was not permitted).
