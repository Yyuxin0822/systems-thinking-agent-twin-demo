# Floating city - integrated energy, water, waste, food and materials design

Integrated energy, water, waste, food and materials design for the 6.3 ha, 12,000-person floating city. The five single-system designs in the sibling folders were combined and revised here; their files are unchanged. Results: energy ratio 1.13 with 6,447 MWh/yr net export; 118,630 m3/yr of purified water exported with no freshwater import; disposal 71 t/yr against 100 t/yr of marine litter removed; protein export/import 1.12; new material created 9.2 x virgin input. Not met: food-energy self-supply (28%) and the 6 % materials-residue target (19.2%). The city account depends on about 201 ha of sea outside the platform and two wind turbines. Site, climate and coefficients are labelled assumptions. See `design-report.pdf`.

## Files

- `design-report.pdf` - design, assumptions, validation findings, unresolved issues (the primary document).
- `model.json` - DTDL v2 interface definitions (bundled skill model, unchanged).
- `graph.json` - Azure Digital Twins Explorer import file: 59 asset twins + 1 boundary, 217 flow records, 21 stocks, 72 boundary exchanges (model definitions embedded).
- `ledger.json` - assumptions, evidence type and basis per stock/flow/exchange, capacities, balances, KPIs, unresolved items, schema limitations.
- `calculations.py`, `emm_lib.py`, `emm_report.py` - reproducible calculation and export code; `calculations.md` - calculation record and balance tables.
- `figures/` - diagrams used in the report.

## Import into Azure Digital Twins Explorer

1. Upload `model.json` in the Models panel (skip if `dtmi:com:example:*;2` is already loaded).
2. Twin Graph > Import Graph > open `graph.json`, review, Save.
3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'fc2i-')`.

Status: checked locally only (structure, IDs, units, balances). Not validated with the official DTDL parser and not imported into a live Azure Digital Twins instance.

## KPI summary

| KPI | Value | Target | Unit | Status |
|---|---:|---|---|---|
| E1 Energy: renewable generation / consumption incl. losses (city account) | 1.13 | >= 1.10 | - | PASS |
| E2 Energy: net electricity export to mainland | 6,447 | > 0 | MWh/yr | PASS |
| E3 Energy: load met without grid import (synthetic dispatch) | 81.7 | >= 80 | % | PASS |
| E4 Energy: peak grid exchange vs 20 MW cable | 16.3 | <= 20 | MW | PASS |
| E5 Energy: end-use electricity per person | 3.54 | report | MWh/person/yr | REPORTED |
| W1 Water: drinking-grade export - freshwater import | 118,630 | > 0 | m3/yr | PASS |
| W2 Water: export as share of demand | 19.2 | >= 10 | % | PASS |
| W3 Water: outfall salinity after blending with cooling seawater (ambient 35) | 35.6 | <= 38.5 | g/L | PASS |
| S1 Waste: disposal share of all waste handled | 0.74 | <= 2 | % | PASS |
| S2 Waste: marine litter recovered - waste disposed | 29.4 | > 0 | t/yr | PASS |
| S3 Waste: thermal treatment share of all waste handled | 14.1 | <= 25 | % | PASS |
| F1 Food: protein exported / protein imported | 1.12 | >= 1.10 | - | PASS |
| F2 Food: city protein production / protein supplied | 1.13 | >= 1.0 | - | PASS |
| F3 Food: city food-energy production / food energy supplied | 0.28 | >= 1.0 for full net-positive | - | NOT MET |
| M1 Materials: virgin non-renewable share of inputs | 9.70 | <= 10 | % | PASS |
| M2 Materials: new material created (shell + accreted mineral) / virgin non-renewable input | 9.20 | >= 1.0 | - | PASS |
| M3 Materials: goods, packaging and construction residue to gasifier, share of inputs | 19.2 | <= 6 | % | FAIL |
| X1 Cross-system: nitrogen removed from the bay in harvest - nitrogen discharged by the city | 53.4 | > 0 | t N/yr | PASS |
| X2 Cross-system: sea area used outside the platform (lease, floating PV) | 201 | report | ha | REPORTED |
| X3 Cross-system: electricity recovered from waste (biogas engine + gasifier) | 937 | report | MWh/yr | REPORTED |
