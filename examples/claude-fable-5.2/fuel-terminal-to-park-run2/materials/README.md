# Fuel terminal to park (run 2): materials system

Materials system for a new public park on a 2.6 ha former fuel storage terminal (rocky waterfront, humid subtropical, ground cut into flat steps), using recycled or reused material instead of new material for fill and construction. Produced with the environmental-metabolism-modeling skill from the prompt alone. **`design-report.pdf` is the main document**; this file is only an index.

| File | Content |
|---|---|
| `design-report.pdf` | Design, KPIs, flow map, validation, trade-offs, unresolved items |
| `model.json` | DTDL v2 interfaces (unchanged from the skill) |
| `graph.json` | Azure Digital Twins Explorer import: 24 twins, 42 relationships, 25 stocks, 33 flows, models embedded |
| `ledger.json` | Inputs, bases, capacities, KPIs, checks, unresolved items, schema limitations |
| `calculations.py`, `calculations.md` | Calculation script and its output (`python3 calculations.py`) |
| `report.py`, `figures/` | Builds the figures and the PDF (`python3 report.py`) |

Headline results (tonnes over an assumed 18-month construction period):

- 16,050 t placed; 98.6% recycled or reused; 218 t new material (cement and sand in recycled-aggregate products, 10% of steel, geotextile).
- Of the 1,450 t demolition rubble, 1,327 t (91.5%) is reused on site as gabion stone, sub-base and gravel paths. That is only 8.3% of what the park needs; the rest comes from off-site recycling and reuse streams, mainly 9,246 t of clean surplus soil whose supply is not evidenced.
- Contaminated original soil: none reused. Its quantity is not given, so the stock and removal flow are recorded as unresolved (ledger `U01`), not as zero.

Checks were run locally only (52 numerical, 16 export integrity). The graph was not validated with the official DTDL parser or imported into an Azure Digital Twins instance. Twin IDs use the prefix `ftp2-mat-`.
