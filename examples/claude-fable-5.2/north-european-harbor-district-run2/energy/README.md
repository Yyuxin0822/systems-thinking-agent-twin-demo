# Harbor district energy system

Energy system for a 200 ha harbor district (11,000 apartments, 25,000 residents). Purchased energy 62 kWh/m²/yr (cap 80), electricity 13 kWh/m²/yr (cap 25), 100% renewable or waste heat, 92% of extractable waste and wastewater energy used.

The full design explanation is in `design-report.pdf`; this README only supplements it.

## KPI results

| KPI | Value | Target | Unit | Result |
|---|---:|---|---|---|
| Purchased energy excl. household electricity | 62.0 | <= 80.0 | kWh/m²/yr | pass |
| Purchased electricity within that total | 13.0 | <= 25.0 | kWh/m²/yr | pass |
| Heating from renewable or waste energy | 100 | >= 100 | % of heat supplied | pass |
| Grid electricity carrying a recognised green label | 100 | >= 100 | % of grid electricity | pass |
| Extractable energy in waste and wastewater that is used | 91.6 | >= 80.0 | % | pass |

## Files

- `design-report.pdf`: design explanation, assumptions, validation findings, unresolved issues, full tables
- `model.json`: DTDL interface definitions (agreed model, unchanged)
- `graph.json`: twins and relationships for Azure Digital Twins Explorer, with populated stocks and flows
- `ledger.json`: capacities, bases, off-site asset records, unresolved quantities, KPIs, balances, checks
- `calculations.md`: calculation log, monthly dispatch, balances
- `run.py, energy_system.py, district_assets.py, emm_lib.py`: code that produced every file; `python3 run.py` regenerates them
- `figures/`: KPI chart, flow diagram, monthly heat dispatch

## Import into Azure Digital Twins Explorer

1. `graph.json` carries the model definitions in `digitalTwinsModels`, so no prior upload is needed; if the models are already loaded, Explorer reports them as existing.
2. In Twin Graph choose Import Graph, open `graph.json`, review, then Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'nehd2-en-')`.

The files were checked locally (JSON structure, references, IDs, ledger agreement, balances). They were not imported into an Azure Digital Twins instance and were not run through the official DTDL parser.
