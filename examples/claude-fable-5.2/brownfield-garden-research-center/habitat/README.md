# Habitat system - brownfield garden research center

Habitat design for the 2,260 m2 education, research and office building and its 1.2 ha brownfield site
(botanical garden extension, humid continental climate). The full explanation is in **design-report.pdf**;
this file is only an index.

## Result (first ten years after planting)

| Goal | Result |
|---|---|
| Raise ecological quality | site-wide condition score 0.08 -> 0.54 (design judgement on a 0-1 scale) |
| Raise biomass | live biomass 2.9 -> 21.2 t dry matter; soil organic matter 41 t before soil rebuilding -> 85 t at year 10 |
| Native plant communities | 84% of the site in 9 community types; 150 native species specified |
| Support aquatic life | lagoon with 1.4 m of water under winter ice, 0.25 m level range, 73-day residence time; fishless amphibian pools |
| Support biodiversity | 70 habitat features specified; outcomes need monitoring |
| Reconnect people with nature | all floor area within 7.5 m of a window; 14 biophilic patterns tied to design elements; 420 m accessible path through every community |

Baseline vegetation, growth rates and condition scores are assumptions (no ecological survey was given).
Fauna response, water quality and occupant experience are untested.

## Files

| File | Content |
|---|---|
| `design-report.pdf` | goals and KPIs, communities, aquatic and biophilic design, biomass balance, validation, unresolved items |
| `model.json` | DTDL v2 interfaces |
| `graph.json` | Azure Digital Twins Explorer import file: twins, stocks, flows (`habitat` in t dry matter; `habitat-quality` stocks) |
| `ledger.json` | basis per stock and flow; qualitative criteria; biophilic patterns; species and feature specification; unresolved quantities |
| `design.py`, `sitedata.py`, `twinlib.py` | calculations and export code (`python3 design.py` regenerates everything) |
| `results.json` | community table, soil account, KPI results |
| `checks.txt` | structural checks on the export, biomass balances, design checks |
| `figures/` | flow diagram and charts used in the report |

## Import

In Azure Digital Twins Explorer: Import Graph, open `graph.json` (models are embedded), review, Save.
Query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-ha-')`.

The checks in `checks.txt` were run locally. The graph has not been imported into an Azure Digital Twins
instance or run through the official DTDL parser.
