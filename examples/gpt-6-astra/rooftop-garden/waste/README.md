# Rooftop garden food-waste system

**First-result status: conditional design target met; buildability and operating performance remain unproven.** This is an independent conceptual design, not a verified installation. It models 4.7 t/year of source-separated cafe food entering composting with no food sent to landfill, under the explicit assumptions below. It does not claim measured diversion, greenhouse-gas savings, hygienisation, or a validated nutrient balance.

The brief is a 560 m² rooftop garden receiving food waste from three local cafes in a humid subtropical climate. Reserve 58 m² within that roof for a roofed, washable, screened service enclosure containing sealed receiving bins, a dry bulking store, three nominal 2 m³ aerated compost vessels with curing capability, a contained drainage/recirculation tray, and finished-compost bins. The remaining 502 m² is garden area. This allocation assumes the stated garden area may include a waste facility; if all 560 m² must remain cultivated, the spatial proposal fails.

Receive about 12.9 kg food/day in daily sealed collections, inspect and weigh each cafe's contribution, then blend with about 6.4 kg/day dry chipped woody/leaf material. The 0.5:1 bulking-to-food wet mass ratio is a moisture calculation, not proof of appropriate porosity or C:N. Use a rolling batch schedule with a nominal 28-day active stage and 28-day curing stage across the vessel assembly. Final maturity and sanitisation must be confirmed before release; 56 days is a sizing assumption, not a guaranteed treatment time. Use screened exhaust/biofilter provision, pest-resistant lids, rain exclusion, drainage containment, and weather-protected access. Humid air can restrict drying; the modeled evaporation is not a proven ventilation duty.

Export the modeled 3.055 t/year mature compost to a proposed nursery recipient. No nursery contract exists. Compost is not automatically added to the rooftop beds because soil nutrient demand, substrate depth, salinity and loading capacity are unknown. Both imported bulking and offsite compost acceptance are necessary dependencies; cafe collection and building electricity are also outside the roof boundary. Internal leachate is retained and returned to a suitable batch; any surplus requires a measured, approved disposal route.

Operate with a named trained caretaker and backup, daily temperature/odor checks and weighing, regular moisture checks, and batch records. Stop acceptance and use an approved alternative organics processor if pests, drainage, overheating, immature product accumulation or equipment failure cannot be controlled. That contingency is not sized, contracted, or credited in this first-result graph. Each kilogram ultimately landfilled reduces the 4.7 t/year result by one kilogram. There is no measured margin against the annual target.

## Results and limits

| Check | First result |
|---|---|
| Food diversion | 4,700 kg/year conditional; all accepted food assumed to avoid landfill |
| Gross incoming food plus bulking | 7,050 kg/year |
| Initial modeled moisture | 56.67% wet basis; within general 50–60% guidance |
| Finished compost | 3,055 kg/year, assumed 40% moisture |
| Peak volume requirement | 5.273 m³ including 1.5 peak factor and 30% allowance; 6 m³ provided |
| Waste-process mass closure | Residual below 1e-8 kg/year in idealized reaction model |
| Area | 58 m² facility, 502 m² remaining garden |
| Structural feasibility | Unresolved; up to 3,400 kg stored material plus vessels, enclosure, workers and existing garden loads |
| Energy, water and heat | 240 kWh/year electricity allowance; complete energy and water balances unresolved |
| Product quality and pathogens | Untested; test maturity, contamination, salinity and applicable microbiological criteria |
| Cost and social feasibility | No budget, quotes or labor availability; odor, handling, neighbors and cafe participation unverified |

The material-only maximum of 3,400 kg is not a permissible roof load. An engineer must check concentrated reactions, supporting members, wet substrate loads, wind restraint, access, waterproofing and drainage. Local approval and hygiene rules cannot be determined without a jurisdiction. No blanket regulatory compliance is asserted.

## Files and validation

- `model.json`: unchanged agreed five-interface DTDL model, formatting normalized.
- `graph.json`: populated Explorer envelope including model definitions, physical asset twins, actual numeric stock/flow maps, and atmospheric boundary exchanges.
- `ledger.json`: timing, assumptions, capacities, evidence, offsite dependencies and unresolved quantities.
- `calculations.md`: reproducible arithmetic and interpretation.
- `build.py`: generates graph and ledger from the design assumptions.
- `validate.py` and `checks.json`: local structure, quantity-agreement, conservation and capacity checks.

Run `python validate.py` in this folder to reopen and check the deliverables. These checks passed locally. Official DTDL-parser validation and a real Azure import were not performed. The checks establish schema-shaped consistency and arithmetic closure, not biological validity. Unresolved actual gas, leachate, wash-water and thermal flows mean real process balances remain incomplete.

The [Microsoft Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer) was consulted for JSON graph import/export. Load the models if needed, import `graph.json` in Twin Graph, review and save. The graph also embeds the definitions for an instance that does not yet have them. Model IDs are shared generic definitions: check for an incompatible existing model before importing. Query this design using `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'rgw_')`. Import does not remove other twins.

[US EPA, Decision-Maker's Guide, chapter 7](https://archive.epa.gov/epawaste/nonhaz/municipal/web/pdf/chapter7.pdf) supports aerobic treatment, moisture control and C:N screening. It does not establish the numerical yields, residence time or local feasibility assumed here. All such values are explicitly scenario assumptions rather than measured project evidence.
