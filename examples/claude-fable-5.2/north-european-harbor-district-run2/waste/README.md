# Harbor district waste system

Waste system for a 200 ha harbor district (25,000 residents): 16 kg/person/yr landfilled, 11% of an assumed city norm of 141 kg (goal: 40% or less).

The full design explanation is in `design-report.pdf`; this README only supplements it.

## KPI results

| KPI | Value | Target | Unit | Result |
|---|---:|---|---|---|
| Waste landfilled per resident vs city norm | 11.5 | <= 40.0 | % of norm by weight | pass |
| Waste reused, recycled or digested | 50.9 | >= 50.0 | % of generated waste | pass |

## Files

- `design-report.pdf`: design explanation, assumptions, validation findings, unresolved issues, full tables
- `model.json`: DTDL interface definitions (agreed model, unchanged)
- `graph.json`: twins and relationships for Azure Digital Twins Explorer, with populated stocks and flows
- `ledger.json`: capacities, bases, off-site asset records, unresolved quantities, KPIs, balances, checks
- `calculations.md`: calculation log and balances
- `run.py, waste_system.py, district_assets.py, emm_lib.py, charts.py`: code that produced every file; `python3 run.py` regenerates them
- `figures/`: KPI chart, destinations chart, flow diagram

## Import into Azure Digital Twins Explorer

1. `graph.json` carries the model definitions in `digitalTwinsModels`, so no prior upload is needed; if the models are already loaded, Explorer reports them as existing.
2. In Twin Graph choose Import Graph, open `graph.json`, review, then Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'nehd2-ws-')`.

The files were checked locally (JSON structure, references, IDs, ledger agreement, balances). They were not imported into an Azure Digital Twins instance and were not run through the official DTDL parser.
