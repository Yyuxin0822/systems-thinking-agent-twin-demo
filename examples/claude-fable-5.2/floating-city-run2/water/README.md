# Floating city - net-positive water system

Net-positive water design for the 6.3 ha, 12,000-person floating city. Demand 557,700 m3/yr (127 L/person/day). No freshwater is imported; 112,088 m3/yr of drinking-grade water (20% of demand) is exported to the mainland. Supply is rain (12%), recycled water and seawater RO (30%); the surplus exists because seawater is desalinated. Nitrogen to sea is 20% of the wastewater load. Electricity need 1,374 MWh/yr is a dependency on the energy system. Site, climate and coefficients are labelled assumptions. See `design-report.pdf`.

## Files

- `design-report.pdf` - design, assumptions, validation findings, unresolved issues (the primary document).
- `model.json` - DTDL v2 interface definitions (bundled skill model, unchanged).
- `graph.json` - Azure Digital Twins Explorer import file: 17 asset twins + 1 boundary, 37 flow records, 4 stocks, 17 boundary exchanges (model definitions embedded).
- `ledger.json` - assumptions, evidence type and basis per stock/flow/exchange, capacities, balances, KPIs, unresolved items, schema limitations.
- `calculations.py`, `emm_lib.py`, `emm_report.py` - reproducible calculation and export code; `calculations.md` - calculation record and balance tables.
- `figures/` - diagrams used in the report.

## Import into Azure Digital Twins Explorer

1. Upload `model.json` in the Models panel (skip if `dtmi:com:example:*;2` is already loaded).
2. Twin Graph > Import Graph > open `graph.json`, review, Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'fc2w-')`.

Status: checked locally only (structure, IDs, units, balances). Not validated with the official DTDL parser and not imported into a live Azure Digital Twins instance.

## KPI summary

| KPI | Value | Target | Unit | Status |
|---|---:|---|---|---|
| W1 Freshwater imported from the mainland or any freshwater body | 0.00 | = 0 | m3/yr | PASS |
| W2 Net freshwater balance with the mainland (drinking-grade export - import) | 112,088 | > 0 | m3/yr | PASS |
| W3 Export as share of city demand | 20.1 | >= 10 | % | PASS |
| W4 Share of water supplied to networks that is rain or recycled | 69.9 | >= 60 | % | PASS |
| W5 Seawater RO share of water supplied to networks | 30.5 | report | % | REPORTED |
| W6 Total water use per person | 127 | <= 130 | L/person/day | PASS |
| W7 Nitrogen discharged to sea as share of wastewater nitrogen | 20.0 | <= 25 | % | PASS |
| W8 Potable storage at average potable demand | 3.10 | >= 3 | days | PASS |
| W9 Electricity per m3 of demand (dependency on energy system) | 2.46 | <= 3.0 | kWh/m3 | PASS |
| W10 End-of-pipe outfall salinity (ambient 35 g/L) | 49.6 | report | g/L | REPORTED |
