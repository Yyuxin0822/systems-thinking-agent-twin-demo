# Water system - brownfield garden research center

Water design for the 2,260 m2 education, research and office building and its 1.2 ha brownfield site
(botanical garden extension, humid continental climate). The full explanation is in **design-report.pdf**;
this file is only an index.

## Result

| Goal | Result |
|---|---|
| Irrigation, toilet flushing and janitorial water without municipal supply | 0 % municipal for 415 m3/yr, in the average year and in a dry-year test |
| Municipal water for potable uses only | 167 m3/yr |
| Treat 100 % of grey and sanitary water on site, up to 1.57 m3/day | peak day 1.56 m3/day, average 1.04; settled sludge is hauled off site about every 4 years |
| Reuse treated water for toilet flushing | all 173 m3/yr of flush water is treated water |
| Manage the 5-year, 24-hour storm on site | 0 m3 leaves the site for a 90 mm storm (assumed depth); holds up to 107 mm |

Design: roof rainwater to a 60 m3 cistern (cleaning and irrigation); all drains to a settling tank, a
150 m2 treatment wetland, sand filter and UV, then a reclaimed-water tank feeding the toilets; slopes drain
to a 400 m2 lagoon that spills to 500 m2 of rain gardens; 900 m2 of permeable paving.

Rainfall, the storm depth, occupancy and soil infiltration are stated assumptions (no city, rainfall
record or soil data was given). Infiltration on the brownfield depends on contamination findings.

## Files

| File | Content |
|---|---|
| `design-report.pdf` | goals and KPIs, design, annual and storm balances, validation, assumptions, unresolved items |
| `model.json` | DTDL v2 interfaces |
| `graph.json` | Azure Digital Twins Explorer import file: twins, stocks, flows, boundary exchanges (annual `water`, 24-hour `storm-event`, supporting `energy`) |
| `ledger.json` | basis, capacities and timing per stock, flow and exchange; unresolved quantities; schema limits |
| `design.py`, `sitedata.py`, `twinlib.py` | calculations and export code (`python3 design.py` regenerates everything) |
| `results.json` | demand, monthly storage traces, storm results |
| `checks.txt` | structural checks on the export, water balances per asset and boundary, design checks |
| `figures/` | flow diagrams and charts used in the report |

## Import

In Azure Digital Twins Explorer: Import Graph, open `graph.json` (models are embedded), review, Save.
Query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-wa-')`.

The checks in `checks.txt` were run locally. The graph has not been imported into an Azure Digital Twins
instance or run through the official DTDL parser.
