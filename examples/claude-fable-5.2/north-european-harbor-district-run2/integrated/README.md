# Harbor district integrated energy, water and waste systems

Integrated energy, water and waste design for a 200 ha harbor district (11,000 apartments, 25,000 residents). All stated targets are met in the model after reconciling wastewater volume, hot-water demand and waste fuel between the three systems.

The full design explanation is in `design-report.pdf`; this README only supplements it.

## KPI results

| KPI | Value | Target | Unit | Result |
|---|---:|---|---|---|
| Waste landfilled per resident vs city norm | 11.5 | <= 40.0 | % of norm by weight | pass |
| Waste reused, recycled or digested | 50.9 | >= 50.0 | % of generated waste | pass |
| Drinking water bought per resident (incl. network leakage) | 97.9 | <= 100 | l/person/day | pass |
| Nitrogen discharged with wastewater vs city norm | 46.7 | <= 50.0 | % of norm | pass |
| Phosphorus discharged with wastewater vs city norm | 36.7 | <= 50.0 | % of norm | pass |
| Rain on land returned to the natural water cycle | 100 | >= 100 | % of rain on land | pass |
| Rain on land kept on site by evapotranspiration and infiltration | 76.4 | >= 50.0 | % of rain on land | pass |
| Street runoff treated before reaching open water | 100 | >= 100 | % of street runoff | pass |
| Purchased energy excl. household electricity | 57.9 | <= 80.0 | kWh/m²/yr | pass |
| Purchased electricity within that total | 13.0 | <= 25.0 | kWh/m²/yr | pass |
| Heating from renewable or waste energy | 100 | >= 100 | % of heat supplied | pass |
| Grid electricity carrying a recognised green label | 100 | >= 100 | % of grid electricity | pass |
| Extractable energy in waste and wastewater that is used | 91.0 | >= 80.0 | % | pass |

## Files

- `design-report.pdf`: design explanation, what changed on integration, validation findings, trade-offs, unresolved issues, full tables
- `model.json`: DTDL interface definitions (agreed model, unchanged)
- `graph.json`: twins and relationships for Azure Digital Twins Explorer, with populated stocks and flows for all systems
- `ledger.json`: capacities, bases, off-site asset records, unresolved quantities, KPIs, balances, checks
- `calculations.md`: calculation log, comparison with the single-system designs, monthly dispatch, balances
- `run.py, energy_system.py, water_system.py, waste_system.py, district_assets.py, emm_lib.py, charts.py`: code that produced every file; `python3 run.py` regenerates them
- `figures/`: KPI chart, all-systems diagram, per-system diagrams, monthly heat dispatch

## Import into Azure Digital Twins Explorer

1. `graph.json` carries the model definitions in `digitalTwinsModels`, so no prior upload is needed; if the models are already loaded, Explorer reports them as existing.
2. In Twin Graph choose Import Graph, open `graph.json`, review, then Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'nehd2-int-')`.

The files were checked locally (JSON structure, references, IDs, ledger agreement, balances). They were not imported into an Azure Digital Twins instance and were not run through the official DTDL parser.
