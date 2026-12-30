# Harbor district water system

Water system for a 200 ha harbor district (25,000 residents): 98 l/person/day drinking water (target 100), nitrogen and phosphorus discharge at 47% and 37% of the city norm, and no rain to the sewer.

The full design explanation is in `design-report.pdf`; this README only supplements it.

## KPI results

| KPI | Value | Target | Unit | Result |
|---|---:|---|---|---|
| Drinking water bought per resident (incl. network leakage) | 97.9 | <= 100 | l/person/day | pass |
| Nitrogen discharged with wastewater vs city norm | 46.7 | <= 50.0 | % of norm | pass |
| Phosphorus discharged with wastewater vs city norm | 36.7 | <= 50.0 | % of norm | pass |
| Rain on land returned to the natural water cycle | 100 | >= 100 | % of rain on land | pass |
| Rain on land kept on site by evapotranspiration and infiltration | 76.4 | >= 50.0 | % of rain on land | pass |
| Street runoff treated before reaching open water | 100 | >= 100 | % of street runoff | pass |

## Files

- `design-report.pdf`: design explanation, assumptions, validation findings, unresolved issues, full tables
- `model.json`: DTDL interface definitions (agreed model, unchanged)
- `graph.json`: twins and relationships for Azure Digital Twins Explorer, with populated stocks and flows
- `ledger.json`: capacities, bases, off-site asset records, unresolved quantities, KPIs, balances, checks
- `calculations.md`: calculation log and balances
- `run.py, water_system.py, district_assets.py, emm_lib.py, charts.py`: code that produced every file; `python3 run.py` regenerates them
- `figures/`: KPI chart, water balance, flow diagrams

## Import into Azure Digital Twins Explorer

1. `graph.json` carries the model definitions in `digitalTwinsModels`, so no prior upload is needed; if the models are already loaded, Explorer reports them as existing.
2. In Twin Graph choose Import Graph, open `graph.json`, review, then Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'nehd2-wa-')`.

The files were checked locally (JSON structure, references, IDs, ledger agreement, balances). They were not imported into an Azure Digital Twins instance and were not run through the official DTDL parser.
