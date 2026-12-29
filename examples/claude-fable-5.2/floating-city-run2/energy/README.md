# Floating city - net-positive energy system

Net-positive energy design for a 6.3 ha, 12,000-person floating city. End-use electricity 35,363 MWh/yr; dedicated renewables deliver 45,182 MWh/yr (1.21 x consumption incl. losses); net export to the mainland 7,876 MWh/yr. On-platform PV alone covers 27 %; the rest comes from a moored floating PV field and two wind turbines that are outside the 6.3 ha boundary and are modelled as off-platform twins. Site, climate and all coefficients are labelled assumptions. See `design-report.pdf`.

## Files

- `design-report.pdf` - design, assumptions, validation findings, unresolved issues (the primary document).
- `model.json` - DTDL v2 interface definitions (bundled skill model, unchanged).
- `graph.json` - Azure Digital Twins Explorer import file: 17 asset twins + 1 boundary, 24 flow records, 2 stocks, 18 boundary exchanges (model definitions embedded).
- `ledger.json` - assumptions, evidence type and basis per stock/flow/exchange, capacities, balances, KPIs, unresolved items, schema limitations.
- `calculations.py`, `emm_lib.py`, `emm_report.py` - reproducible calculation and export code; `calculations.md` - calculation record and balance tables.
- `figures/` - diagrams used in the report.

## Import into Azure Digital Twins Explorer

1. Upload `model.json` in the Models panel (skip if `dtmi:com:example:*;2` is already loaded).
2. Twin Graph > Import Graph > open `graph.json`, review, Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'fc2e-')`.

Status: checked locally only (structure, IDs, units, balances). Not validated with the official DTDL parser and not imported into a live Azure Digital Twins instance.

## KPI summary

| KPI | Value | Target | Unit | Status |
|---|---:|---|---|---|
| E1 Net-positive ratio: dedicated renewable energy delivered / total city consumption incl. losses (city account) | 1.21 | >= 1.10 | - | PASS |
| E2 Net annual electricity export to mainland (export - import) | 7,876 | > 0 | MWh/yr | PASS |
| E3 Platform-only renewable share (on-platform PV / consumption) | 27.4 | report | % | REPORTED |
| E4 Final electricity per person | 2.95 | <= 3.2 | MWh/person/yr | PASS |
| E5 Share of load met without grid import (synthetic hourly dispatch) | 81.2 | >= 80 | % | PASS |
| E6 Battery autonomy for critical loads (25 % of mean load) | 53.5 | >= 24 | h | PASS |
| E7 Peak grid exchange vs 15 MW cable rating | 14.5 | <= 15 | MW | PASS |
