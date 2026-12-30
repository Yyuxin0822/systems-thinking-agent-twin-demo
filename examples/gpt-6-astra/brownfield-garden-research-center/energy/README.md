# Brownfield garden research center — energy

Frozen conceptual design for the requested 2,260 m² building and its 1.2 ha site. The final concept uses **250 kWp PV (100 roof + 150 canopy), 200 kW AC inverter capacity, an all-electric heat-pump building, and grid import/export**. No battery or outage autonomy is claimed.

**Nominal annual result:** 262.500 MWh on-site net AC generation / 164.032 MWh building and site electricity = **160.03% coverage**, with 98.468 MWh surplus. Generation uses an assumed 1,050 kWh/kWp-year yield; load budgets are explicit engineering assumptions, not measured or simulated site evidence. Actual project compliance remains unverified.

The combined 850 kWh/kWp-year and +25% demand sensitivity gives 103.64%. Retained misses are year 20 with low solar and +25% load (94.22%, 11.84 MWh deficit) and low solar with +50% load (86.37%, 33.55 MWh deficit). A 240 kWp trial missed the combined first-year stress and was increased to 250 kWp before this snapshot was finalized.

## Files

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Six-page finished design, assumptions, assets, site constraints, balances, validation and unknowns. |
| `model.json` | Byte-for-byte copy of the agreed bundled DTDL v2 model. |
| `graph.json` | Explorer envelope with five model definitions, 22 twins and 63 relationships: 30 flows, 13 exchanges, 19 containment links and one boundary link. One populated thermal stock. |
| `ledger.json` | Asset capacities, timing, carriers, assumptions, provenance, eleven unresolved records and schema limits. |
| `inputs.json` | Numerical planning inputs. |
| `calculations.py` | Standard-library Python reproducer and local export checker. |
| `calculation-results.json` | Full precision annual demand, production, stock and sensitivity results. |
| `annual-load-budget.csv` | Human-reviewable electricity allowances by end use. |
| `validation.json` | Detailed 385-check local validation and numerical closure. |
| `pdf-review.json` | Reopened PDF text and rendered-page review record. |
| `sha256-manifest.json` | File integrity hashes for the finished snapshot, excluding the manifest itself. |

## Reproduce without modifying the snapshot

```bash
python calculations.py --check
```

The default mode is read only. `--write` was used only during artifact preparation to emit calculation and validation records. Preserve this completed snapshot; do not rerun a writing mode against the committed files.

The annual electricity calculation counts all building/site electricity, including heat-pump input, research and exterior loads, distribution-loss allowances and PV controls. Useful thermal energy is not added a second time. Ambient heat is not credited as electrical generation. Gross utility exchange is an **illustrative annual dispatch scenario** assuming 100 MWh direct PV use; the graph's 64.032 MWh imports and 162.500 MWh exports are not hourly-model results. No export curtailment is assumed.

The tank's 0.046511 MWh usable thermal capacity is distinct from its assumed 0.023256 MWh opening and closing stock. Asset and aggregate annual energy arithmetic closes, but the 160.025 MWh building net thermal exchange is a residual after passive gains. Gross envelope/air/solar exchanges and independently validated thermal performance remain unresolved. Algebraic closure is not a building simulation.

## Azure Digital Twins Explorer

The export follows the agreed bundled DTDL v2 definitions and Explorer JSON envelope, not Import Jobs NDJSON. `graph.json` includes `digitalTwinsModels`; `model.json` is also supplied for separate batch upload. Use an authorized instance, inspect existing model IDs for conflicts, then use **Twin Graph → Import Graph → graph.json → review → Save**. Import does not remove unrelated twins. Query only this design with:

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'bgrc-energy-')
```

Local checks cover finite numeric values, labels, declared properties, IDs, references, maps, periods, containment, selected boundary quantities, ledger agreement and annual arithmetic. **An official Microsoft DTDL parser and an actual Azure import were not run.** Current [Microsoft Learn Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked only for the JSON import/export workflow; the exact envelope comes from the bundled skill.

## Inputs and outstanding decisions

Only the frozen human request and original `environmental-metabolism-modeling` skill, including `references/dtdl-export.md` and `references/model.json`, informed the design. No memory, other chats, external projects/cases or other model runs were used. Numerical engineering assumptions beyond the user request are labeled, not presented as sourced performance facts.

Before relying on the target, establish location/weather, shading/snow, occupancy and research equipment, safe laboratory ventilation, heat-pump cold-weather capacity, utility export rights/curtailment, actual peak loads, surveyed roof/canopy fit, contaminated-ground controls, access grades and cost. A nominal two-storey footprint and canopy can fit arithmetically within 1.2 ha; this is not a surveyed layout. Ecological benefit, embodied energy and carbon are unquantified.

The energy boundary is the new building and site operations, not the existing conservatory campus. No EV charging, heated outdoor paving, high-intensity growth chambers or continuous fume-hood laboratory program is assumed. Adding such uses requires revisiting the compliance assessment in a separate future design; this frozen snapshot must remain unchanged.
