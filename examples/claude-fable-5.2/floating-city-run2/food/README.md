# Floating city - net-positive food system

Net-positive food design for the 6.3 ha, 12,000-person floating city. Net-positive is defined and met in protein: the city exports 357 t/yr of protein and imports 319 t (ratio 1.12); it produces 1.13 x the protein its residents are supplied. This depends on a 185 ha shellfish lease with 6 ha of seaweed outside the 6.3 ha boundary. In food energy the city produces only 28% of supply - not net-positive, and reported as such. Farms on the platform (greenhouses, vertical farm, mushrooms, insects, fish) supply 46% of vegetables. Dependencies: 6,118 MWh/yr electricity, 61,071 m3/yr water. See `design-report.pdf`.

## Files

- `design-report.pdf` - design, assumptions, validation findings, unresolved issues (the primary document).
- `model.json` - DTDL v2 interface definitions (bundled skill model, unchanged).
- `graph.json` - Azure Digital Twins Explorer import file: 20 asset twins + 1 boundary, 83 flow records, 4 stocks, 23 boundary exchanges (model definitions embedded).
- `ledger.json` - assumptions, evidence type and basis per stock/flow/exchange, capacities, balances, KPIs, unresolved items, schema limitations.
- `calculations.py`, `emm_lib.py`, `emm_report.py` - reproducible calculation and export code; `calculations.md` - calculation record and balance tables.
- `figures/` - diagrams used in the report.

## Import into Azure Digital Twins Explorer

1. Upload `model.json` in the Models panel (skip if `dtmi:com:example:*;2` is already loaded).
2. Twin Graph > Import Graph > open `graph.json`, review, Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'fc2f-')`.

Status: checked locally only (structure, IDs, units, balances). Not validated with the official DTDL parser and not imported into a live Azure Digital Twins instance.

## KPI summary

| KPI | Value | Target | Unit | Status |
|---|---:|---|---|---|
| F1 Protein trade balance: protein exported / protein imported (city account incl. sea lease) | 1.12 | >= 1.10 | - | PASS |
| F2 City protein production / protein supplied to residents | 1.13 | >= 1.0 | - | PASS |
| F3 City food-energy production / food energy supplied to residents | 0.28 | >= 1.0 for full net-positive | - | NOT MET |
| F4 Platform-only protein production / protein supplied | 0.05 | report | - | REPORTED |
| F5 City-grown share of perishables (vegetables, mushrooms, seafood, seaweed) by mass | 53.5 | >= 50 | % | PASS |
| F6 Food lost or wasted, as share of food entering the hub | 13.8 | <= 15 | % | PASS |
| F7 Imported animal feed | 0.00 | = 0 | t/yr | PASS |
| F8 Dry-food reserve at the hub | 30.0 | >= 30 | days | PASS |
| F9 Sea lease required (shellfish + seaweed) | 191 | report | ha | REPORTED |
| F10 Electricity and water dependency | 6,118 MWh; 61,071 m3 | report | per year | REPORTED |
