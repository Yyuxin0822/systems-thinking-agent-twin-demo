# Floating city run 2: materials (Claude Fable 5.2)

Brief: *Design a net-positive materials system for this city* (the floating city of run 2: 6.3 hectares, 12,000 people).

Generated on 2026-12-25 with the `environmental-metabolism-modeling` skill (`AgentTwin/skills_v2`, model `dtmi:com:example:Twin;2` with a spatiotemporal boundary). The setting follows the energy, water, waste and food designs in the neighbouring folders, which were read and not changed. This is a concept model on stated assumptions, not a construction design.

## Result

The design is net-positive by **+274 t/yr (+10.9 % of the primary material it draws)** in an ordinary year, and **net-negative by 465 t in a hard year**. It reaches the ordinary-year result only by growing 765 t/yr of limestone from seawater on reef frames, using 1,700 MWh of the other designs' spare electricity. Without that, the city draws 491 t/yr more primary material than it returns.

| Asset | Size | Year (t) |
|---|---|---|
| Hulls, buildings, plant and household goods | 360,065 t built in, 30 t per person | 1,588 replaced like for like |
| Repair and reuse centre | 360 t/yr | 144 reused, 151 recycled, 65 residual |
| Materials bank and maintenance yard | 2,779 t/yr | 397 reused on the platforms, 794 recycled, 397 disposed of |
| Recovery hall (waste design) | | 2,632 packaging in, 1,080 bales to reprocessors |
| Mineral accretion reef frames (off-platform) | 25,500 m2 of mesh, 1,700 MWh | 765 limestone grown |
| Mainland suppliers | | 2,516 primary and 1,523 secondary material bought |

Secondary material returned to mainland reprocessors is 2,025 t/yr. 45 % of everything brought into use is recycled, salvaged or reused.

## How "net-positive" is defined

Secondary material the city sends to mainland reprocessors, plus mineral it grows from seawater, minus primary material it draws from the mainland, over one ordinary operating year, in tonnes. The three terms are different materials compared by mass. Maintenance is taken at long-run average rates, not the quiet first year after building. Building the city in the first place (about 360,000 t) is outside the period. Food and water are in their own designs.

## What the checks found

- All balances close: mass on the hulls, buildings, plant, repair centre and materials bank and for the city as a whole; reef growth against electricity. See `checks.txt` (50 passes, no unexpected failure).
- Two goals fail and are reported as failing: net-positive in a hard year (-465 t, because spare electricity falls to 901 MWh and goods rise 15 %), and net-positive without growing mineral (-491 t).
- Sizing: 93 options were scanned (40, 60 or 80 % secondary content in bought maintenance material; accretion electricity 0 to 3,000 MWh). Only 80 % secondary content with at least 1,700 MWh passes while leaving the energy design above its own +10 % target.
- Cost to the energy design: accretion is the largest claim any design makes on the energy surplus. With all five designs running, the electricity margin falls from 20.1 % to 12.2 % of consumption.
- Fragile points: the result turns negative if reprocessors recycle 85 % of what they receive (-30 t), if goods carry no recycled content (-295 t), or if only 40 % of maintenance material is secondary (-202 t). At the laboratory accretion yield it would be +1,328 t.
- A weakness in the definition: the grown limestone stays on the reef as habitat and wave break. Counting it as material supplied is a judgment. The metric also rewards faster replacement, because more removed material means more sent for recycling.
- Floating check: built stock, stored water and people give a draft of 5.77 m against an assumed limit of 6.0 m. This is a plausibility check on assumed masses.
- Untested: harbour bed use and shipping, ecology, supply of salvaged material, strength of the deposit. Not done: DTDL parser validation, Azure import, structural design, embodied carbon, cost. Hull concrete, fit-out, plant mass, lifetimes, reuse shares and recycled content are assumptions (see `ledger.json`).

## Files

- `graph.json`: 14 twins and 26 relationships for Azure Digital Twins Explorer, with the model definitions included.
- `model.json`: the agreed model, copied unchanged from the skill.
- `ledger.json`: KPIs, capacities, every stock and flow with its basis, off-site records, assumptions and sources, unresolved quantities, schema limitations, and the links to the other four designs.
- `results.json`: calculation output, including the option scan, hard year and sensitivities.
- `simulate.py`, `build.py`, `check.py`: the calculation, the graph and ledger builder, and the checks. `checks.txt` is the check log.

Rebuild: `python3 simulate.py && python3 build.py && python3 check.py` (Python 3 standard library).

Import: in Azure Digital Twins Explorer choose Twin Graph, Import Graph, open `graph.json`, review and Save. Twin IDs start with `FC2M-`: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'FC2M-')`. `FC2M-switchgear`, `FC2M-waste-plant` and `FC2M-city-plant` stand for assets of the other designs so this graph imports on its own.
