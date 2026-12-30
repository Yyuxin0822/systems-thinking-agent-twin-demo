# Campus building site (run 2) — integrated energy, water, food and materials design

Integrated design from the environmental-metabolism-modeling skill. The main deliverable is `design-report.pdf`; this README only lists the files.
The four single-system folders next to this one (`energy`, `water`, `food`, `materials`) are unchanged; revisions made during integration exist only here.

| File | Content |
|---|---|
| `design-report.pdf` | KPIs, integrated design, cross-system exchanges, changes from the single-system designs, validation, trade-offs, unresolved issues, appendices generated from the export |
| `model.json` | DTDL v2 interface definitions (bundled skill model, unchanged) |
| `graph.json` | Azure Digital Twins Explorer import file: 45 twins, 20 stocks, 124 flows, 51 boundary exchanges, one boundary with four system definitions |
| `ledger.json` | Timing, capacities, evidence class and basis per stock/flow/exchange, unresolved items, balances, local checks, cross-system exchange table |
| `calculations.py`, `emm_tools.py` | Reproducible calculation, export and report script (`python3 calculations.py`); reads the sibling `calculations.json` files for the comparison table only |
| `calculations.json` | Assumptions, KPIs per system, integration figures, comparison with the single-system designs |
| `figures/` | Flow diagrams per system and integrated checks |

Import: in Azure Digital Twins Explorer choose *Import Graph*, open `graph.json`, review and save. The file carries the model definitions in `digitalTwinsModels`. Query this design only with
`SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cbs2i-')`.

Checks were run locally (structure, IDs, units, ledger agreement, balances). The official DTDL parser and an actual Azure import were not run.
