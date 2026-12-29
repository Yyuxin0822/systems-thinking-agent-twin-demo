# Floating city - net-positive materials system

Net-positive materials design for the 6.3 ha, 12,000-person floating city in an operating year. Inputs 6,601 t/yr; 9.7% virgin non-renewable (638 t); 54% of construction replacement comes from on-platform reuse and remanufacture; residual 5.7%. Mineral-accretion arrays create about 700 t/yr of new material from seawater, 1.10 x the virgin input - the net-positive claim, which rests on an assumed accretion rate. Initial construction is outside the balance. See `design-report.pdf`.

## Files

- `design-report.pdf` - design, assumptions, validation findings, unresolved issues (the primary document).
- `model.json` - DTDL v2 interface definitions (bundled skill model, unchanged).
- `graph.json` - Azure Digital Twins Explorer import file: 16 asset twins + 1 boundary, 31 flow records, 7 stocks, 1 boundary exchanges (model definitions embedded).
- `ledger.json` - assumptions, evidence type and basis per stock/flow/exchange, capacities, balances, KPIs, unresolved items, schema limitations.
- `calculations.py`, `emm_lib.py`, `emm_report.py` - reproducible calculation and export code; `calculations.md` - calculation record and balance tables.
- `figures/` - diagrams used in the report.

## Import into Azure Digital Twins Explorer

1. Upload `model.json` in the Models panel (skip if `dtmi:com:example:*;2` is already loaded).
2. Twin Graph > Import Graph > open `graph.json`, review, Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'fc2m-')`.

Status: checked locally only (structure, IDs, units, balances). Not validated with the official DTDL parser and not imported into a live Azure Digital Twins instance.

## KPI summary

| KPI | Value | Target | Unit | Status |
|---|---:|---|---|---|
| M1 Virgin non-renewable share of material inputs | 9.70 | <= 10 | % | PASS |
| M2 Material created from seawater / virgin non-renewable material consumed | 1.10 | >= 1.0 | - | PASS |
| M3 Residual sent to thermal treatment as share of inputs | 5.70 | <= 6 | % | PASS |
| M4 Construction inputs met by reuse + remanufacture on the platform | 54.1 | >= 50 | % | PASS |
| M5 Inputs met by on-platform loops (reuse, remanufacture, repair) | 38.8 | report | % | REPORTED |
| M6 Net change in material stock on the platform | 600 | >= 0 | t/yr | PASS |
| M7 Stock covered by material passports | 100 | = 100 | % of mass | PASS |
| M8 Material inputs per person | 550 | report | kg/person/yr | REPORTED |
| M9 Electricity dependency | 1,662 | report | MWh/yr | REPORTED |
