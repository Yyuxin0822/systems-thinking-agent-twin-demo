# Campus building site (run 2) — energy system

Single-system design from the environmental-metabolism-modeling skill. The main deliverable is `design-report.pdf`; this README only lists the files.

| File | Content |
|---|---|
| `design-report.pdf` | Goals and KPIs, design, assumptions, validation, unresolved issues, and appendices generated from the export |
| `model.json` | DTDL v2 interface definitions (bundled skill model, unchanged) |
| `graph.json` | Azure Digital Twins Explorer import file: twins, stocks, `flowsTo`, `boundaryExchange`, containment, boundary |
| `ledger.json` | Timing, capacities, evidence class and basis per stock/flow/exchange, unresolved items, balances, local checks |
| `calculations.py`, `emm_tools.py` | Reproducible calculation, export and report script (`python3 calculations.py`) |
| `calculations.json` | Assumptions, annual results, KPIs, monthly series |
| `figures/` | Flow diagram and monthly balance chart |

Import: in Azure Digital Twins Explorer choose *Import Graph*, open `graph.json`, review and save. The file carries the model definitions in `digitalTwinsModels`; if they are already loaded in the instance, the import reuses them. Query this design only with
`SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cbs2e-')`.

Checks were run locally (structure, IDs, units, ledger agreement, balances). The official DTDL parser and an actual Azure import were not run.
