# Floating city run 2: waste (Claude Fable 5.2)

Brief: *Design a net-positive waste system for this city* (the floating city of run 2: 6.3 hectares, 12,000 people).

Generated on 2026-12-25 with the `environmental-metabolism-modeling` skill (`AgentTwin/skills_v2`, model `dtmi:com:example:Twin;2` with a spatiotemporal boundary). The setting follows the energy and water designs in `../energy` and `../water`, which were read and not changed. This is a concept model on stated assumptions, not a construction design.

## Result

The city recovers **1,340 t/yr more outside waste than it sends to disposal (+34.5 % of its own waste)** in a typical year and +120 t in a hard year. It does this **only by taking in 3,250 t/yr of food waste from the North Port district**, almost three times its own food waste. That supply is assumed, not confirmed. On its own the city still sends 1,750 t/yr to the incineration plant and is net-negative.

| Asset | Size | Year (wet t) |
|---|---|---|
| City buildings, three-bin collection | 0.887 kg/person/day | 3,885: food 1,113, recyclables 1,000, general 1,772 |
| Anaerobic digester with screening | 700 m3 | 4,858 in: city food, 3,250 outside food, 495 sewage sludge |
| Biogas engine | 140 kW electric | 546 t gas, 1,074 MWh electricity |
| Digestate press and composting hall | 3.3 t cake/day | 718 compost, 2,899 liquor to the water plant |
| Materials recovery hall | 3.5 t/day | 1,080 baled recyclables shipped |
| General waste sorting line and transfer station | 6.0 t/day | 266 recovered, 1,910 residual shipped |
| Busan incineration plant (off-platform) | | 1,910 received |

The engine makes 1,074 MWh/yr; the waste plant uses 462, leaving 612 MWh for the city and 1,063 MWh of spare heat. 60 % of the city's own waste and sludge stays out of disposal. Trucks over the bridge average 2.6 loads a day.

## How "net-positive" is defined

Waste taken in from the mainland and recovered on the platforms, minus residual waste the city sends to mainland disposal, over one year (365 simulated days), in wet tonnes. Above zero, Busan disposes of less waste because the city exists. The two sides are different wastes (food waste in, mixed residual out). The analysis boundary is the 6.3 ha of platforms.

## What the checks found

- All balances close: wet mass on every waste asset and across the system, energy on the engine, heat on the digester, electricity on the switchgear and each hall. See `checks.txt` (66 passes, no unexpected failure).
- Sizing: 34 options were scanned (outside food waste 0 to 4,000 t/yr, with or without a sorting line for general waste). The first pass, 2,250 t/yr, reached +10 % in a typical year but was 640 t net-negative in the hard year, so the intake was raised to 3,250 t/yr.
- Fits the other designs: press liquor peaks at 8 t/day against 288 m3/day spare in the water plant (volume only, not its ammonia load). The energy design set aside no electricity for waste; the plant powers itself.
- Fragile points: the result follows the outside supply (-30 % supply gives +10 %). The hard year drops own-waste diversion to 53 %. General bagged waste is the real limit: it is 46 % of city waste and I assume the sorting line recovers only 15 % of it.
- A weakness in the definition: Korea already recycles most separated food waste, so the district's food waste may come from another recycler rather than from disposal. If so the +1,340 t overstates the benefit.
- Untested: odour, gas safety and separation from homes, law on moving waste onto the platforms, residents' acceptance, compost quality (Korean food waste carries 3-4 % salt), what reprocessors actually recycle, greenhouse gases.
- Not done: DTDL parser validation, Azure import, process model, cost, hull structure. City waste per person is Korea's 2019 tonnage divided by a recalled population of 51.7 million; no waste prevention is credited. Reject rates, sorting recovery, engine efficiencies and electricity use are assumptions (see `ledger.json`).

## Files

- `graph.json`: 15 twins and 43 relationships for Azure Digital Twins Explorer, with the model definitions included.
- `model.json`: the agreed model, copied unchanged from the skill.
- `ledger.json`: KPIs, capacities, every stock, flow and boundary exchange with its basis, assumptions and sources, unresolved quantities, schema limitations, and the links to the energy and water designs.
- `results.json`: simulation output, including the option scan, hard year and sensitivities.
- `simulate.py`, `build.py`, `check.py`: the calculation, the graph and ledger builder, and the checks. `checks.txt` is the check log.

Rebuild: `python3 simulate.py && python3 build.py && python3 check.py` (Python 3 standard library).

Import: in Azure Digital Twins Explorer choose Twin Graph, Import Graph, open `graph.json`, review and Save. Twin IDs start with `FC2S-`: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'FC2S-')`. `FC2S-switchgear`, `FC2S-reclamation-plant` and `FC2S-rain-gardens` repeat assets of the energy and water designs so this graph imports on its own.
