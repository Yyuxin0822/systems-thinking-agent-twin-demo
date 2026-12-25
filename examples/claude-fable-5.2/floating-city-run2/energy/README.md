# Floating city run 2: energy (Claude Fable 5.2)

Brief: *Design a net-positive energy system for a floating city occupying 6.3 hectares and supporting 12,000 people.*

Generated on 2026-12-25 with the `environmental-metabolism-modeling` skill (`AgentTwin/skills_v2`, model `dtmi:com:example:Twin;2` with a spatiotemporal boundary). Setting assumed: Busan North Port, bridged to shore. This is a concept model on stated assumptions, not a construction design.

## Result

The city is net-positive by **+3,856 MWh/yr (+18 % of its demand)** in a typical year and +838 MWh (+4 %) in a poor-weather year. It is **not** net-positive inside the 6.3 ha: roofs and canopies cover 30 % of demand, so the design relies on floating solar and one wind turbine outside the platforms.

| Asset | Size | Year (MWh) |
|---|---|---|
| Rooftop solar | 4.40 MWp on 20,475 m2 | 4,953 |
| Promenade and berth solar canopies | 1.40 MWp on 7,000 m2 | 1,575 |
| Floating solar outposts (off-platform) | 8 MWp on 6.7 ha of water | 8,963 |
| Offshore wind turbine (off-platform) | 4.44 MW | 10,863 |
| Battery | 60 MWh, 15 MW | 4,121 in, 3,525 out |
| Seawater heat pumps | 4.8 MW heat, 8.1 MW cooling | 11,857 heat, 6,665 cooling |
| Hot / chilled water tanks | 70 / 28 MWh | |
| Shore cable | 12 MW two-way | 2,279 import, 6,135 export |

Demand is all-electric: 21,464 MWh/yr (1,789 kWh per person) plus 438 MWh of distribution loss. Buildings take 14,400, heat pumps 5,070, the water plant 1,395 and ferry and shuttle charging 600. The city meets 90 % of its own demand hour by hour.

## How "net-positive" is defined

Electricity exported to the mainland substation minus electricity imported from it, over one year (8,760 simulated hours), with every load electric and every source renewable and dedicated to the city. The analysis boundary is the 6.3 ha of platforms; floating solar, the turbine and the substation sit outside it and appear as off-site twins. Embodied energy is not counted.

## What the checks found

- All balances close (electricity, heat, cooling and solar on each on-site asset, and electricity across the boundary). See `checks.txt`.
- Simulated yields sit at or below published Busan figures (roof solar 1,125 kWh/kWp, wind capacity factor 0.279, heat pump COP 3.3 heating and 6.0 cooling).
- Sizing: 140 options were scanned (floating solar 0 to 15 MWp, 0 to 3 turbines, battery 0 to 72 MWh). The cheapest net-positive option had a 12 MWh battery, but it left the city 26 MWh short of its critical load in a 48-hour typhoon cut-off. The battery was raised to 60 MWh to pass. The original 72-hour target still fails by 8 MWh.
- Fragile points: with 25 % more building electricity the margin shrinks to +0.7 %; without the turbine the balance is -33 %, without floating solar -22 %.
- Not done: DTDL parser validation, Azure import, power-flow, mooring and wave loading, cost, embodied energy, permitting and community acceptance. Hourly weather is synthetic, fitted to monthly climate values; air temperatures are recalled normals. Demand figures are assumptions (see `ledger.json`).

## Files

- `graph.json`: 16 twins and 47 relationships for Azure Digital Twins Explorer, with the model definitions included.
- `model.json`: the agreed model, copied unchanged from the skill.
- `ledger.json`: KPIs, capacities, every stock, flow and boundary exchange with its basis, assumptions and sources, unresolved quantities, schema limitations.
- `results.json`: simulation output, including the full option scan, monthly balance, stress year and sensitivities.
- `simulate.py`, `build.py`, `check.py`: the calculation, the graph and ledger builder, and the checks. `checks.txt` is the check log.

Rebuild: `python3 simulate.py && python3 build.py && python3 check.py` (Python 3 with numpy; fixed random seeds).

Import: in Azure Digital Twins Explorer choose Twin Graph, Import Graph, open `graph.json`, review and Save. Twin IDs start with `FC2E-`: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'FC2E-')`.
