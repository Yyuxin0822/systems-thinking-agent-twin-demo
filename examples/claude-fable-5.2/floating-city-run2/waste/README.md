# Floating city - net-positive waste system

Net-positive waste design for the 6.3 ha, 12,000-person floating city. 5,506 t/yr handled (municipal waste, sludge cake, green waste, bulky items, marine litter). 76% is reused, recycled, digested or composted; 24% is gasified; 69 t/yr (1.3%) is disposed. The city removes 100 t/yr of marine litter, 31 t more than it disposes - the net-positive claim, which rests on an assumed litter quantity (break-even 69 t/yr). Net electricity 763 MWh/yr. See `design-report.pdf`.

## Files

- `design-report.pdf` - design, assumptions, validation findings, unresolved issues (the primary document).
- `model.json` - DTDL v2 interface definitions (bundled skill model, unchanged).
- `graph.json` - Azure Digital Twins Explorer import file: 18 asset twins + 1 boundary, 41 flow records, 3 stocks, 5 boundary exchanges (model definitions embedded).
- `ledger.json` - assumptions, evidence type and basis per stock/flow/exchange, capacities, balances, KPIs, unresolved items, schema limitations.
- `calculations.py`, `emm_lib.py`, `emm_report.py` - reproducible calculation and export code; `calculations.md` - calculation record and balance tables.
- `figures/` - diagrams used in the report.

## Import into Azure Digital Twins Explorer

1. Upload `model.json` in the Models panel (skip if `dtmi:com:example:*;2` is already loaded).
2. Twin Graph > Import Graph > open `graph.json`, review, Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'fc2s-')`.

Status: checked locally only (structure, IDs, units, balances). Not validated with the official DTDL parser and not imported into a live Azure Digital Twins instance.

## KPI summary

| KPI | Value | Target | Unit | Status |
|---|---:|---|---|---|
| S1 Waste sent to disposal (hazardous landfill) as share of all waste handled | 1.26 | <= 2 | % | PASS |
| S2 Net waste removed from the environment: marine litter recovered - waste disposed | 30.7 | > 0 | t/yr | PASS |
| S3 Material and biological recovery (reuse, recycling, digestion, composting) | 75.6 | >= 70 | % | PASS |
| S4 Thermal treatment share of waste handled | 23.8 | <= 25 | % | PASS |
| S5 Municipal waste generated per person | 0.80 | <= 0.80 | kg/person/day | PASS |
| S6 Net electricity from the waste system | 763 | > 0 | MWh/yr | PASS |
| S7 Compost returned to platform planting vs green waste taken from it | 1.00 | >= 1.0 | t/t | PASS |
| S8 Fossil CO2 from thermal treatment | 435 | report | tCO2/yr | REPORTED |
